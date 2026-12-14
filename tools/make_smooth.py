"""부드러운 지도 자료(모든 장소). 2026-12-14 선생님: 성사고 시험판이 마음에 들어 다른 장소도 바꾸기.

칸 지도(data/zone_*.json, data/real_wetland.json)와 실제 지도(real/*.osm)를 읽어 data/smooth_<key>.json을 만든다.
- 길·찻길·바깥 동네 건물·운동장·주차장: OSM 선·다각형 그대로
- 물가·갈대·숲·꽃밭·광장·공원 경계: 칸 지도의 경계를 매끈한 곡선으로
- 다리·데크: 칸에서 가운데 선을 뽑아 널빤지 길로
- 나무: 빽빽한 숲은 그루 수를 솎음. 숲 바닥(못 들어감)은 칸 글자 'f'
성사고등학교는 tools/make_smooth_school.py가 따로 만든다.
사용법: python -X utf8 tools/make_smooth.py [key ...]   (칸 지도를 다시 만들었으면 이것도 다시 돌릴 것)
"""
import heapq
import json
import math
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict, deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parent.parent
SRC = {"wetland": ("real_wetland.json", "map"), "plaza": ("zone_plaza.json", "map"), "flower": ("zone_flower.json", "map"), "forest": ("zone_forest.json", "map"),
       "seongsa": ("zone_seongsa.json", "seongsa"), "masang": ("zone_masang.json", "masang"), "seongsacheon": ("zone_seongsacheon.json", "seongsacheon"),
       "seongra": ("zone_seongra.json", "seongra"), "jeongbal": ("zone_jeongbal.json", "jeongbal"), "sikgol": ("zone_sikgol.json", "sikgol"),
       "seongjeo": ("zone_seongjeo.json", "seongjeo"), "goyangpark": ("zone_goyangpark.json", "goyangpark"), "angok": ("zone_angok.json", "angok"),
       "sesol": ("zone_sesol.json", "sesol"), "daehwa": ("zone_daehwa.json", "daehwa"), "doraeul": ("zone_doraeul.json", "doraeul")}
WALK, WATER = set("gpkbl"), set("DWs")
S, PAD = 4, 3  # 한 칸을 4x4로 잘게, 바깥 여유 3칸
U = 32         # 좌표 단위(1/32칸)


def hsh(x, y, s=0):
    v = math.sin(x * 127.1 + y * 311.7 + s * 74.7) * 43758.5453
    return v - math.floor(v)


# ── 선·다각형 도구 ──
def rdp(p, eps):
    if len(p) < 3:
        return p
    keep = [False] * len(p); keep[0] = keep[-1] = True; st = [(0, len(p) - 1)]
    P = np.array(p, float)
    while st:
        a, b = st.pop()
        if b - a < 2:
            continue
        v = P[b] - P[a]; w = P[a + 1:b] - P[a]; L = math.hypot(*v)
        d = np.abs(v[0] * w[:, 1] - v[1] * w[:, 0]) / L if L > 1e-9 else np.hypot(w[:, 0], w[:, 1])
        i = int(d.argmax())
        if d[i] > eps:
            keep[a + 1 + i] = True; st += [(a, a + 1 + i), (a + 1 + i, b)]
    return [q for q, k in zip(p, keep) if k]


def ring_rdp(p, eps):
    i = max(range(len(p)), key=lambda k: (p[k][0] - p[0][0]) ** 2 + (p[k][1] - p[0][1]) ** 2)
    return rdp(p[:i + 1], eps)[:-1] + rdp(p[i:] + p[:1], eps)[:-1]


def area(p):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2


def pack(p):  # [x0,y0,dx,dy,...] (1/32칸)
    o, px, py = [], 0, 0
    for x, y in p:
        a, b = round(x * U), round(y * U); o += [a - px, b - py]; px, py = a, b
    return o


def inpoly(x, y, p):
    r = False
    for a, b in zip(p, p[1:] + p[:1]):
        if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
            r = not r
    return r


def densify(p, step):
    o = []
    for a, b in zip(p, p[1:]):
        n = max(1, math.ceil(math.dist(a, b) / step)); o += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    return o + [p[-1]]


def contours(f, thr=.5):
    """등고선(마칭 스퀘어, 보간) → 닫힌 고리들. f[i][j]는 잘게 나눈 점의 값(바깥 테두리는 0)."""
    f = np.pad(f, 1); hi = f > thr
    code = hi[:-1, :-1] * 1 + hi[:-1, 1:] * 2 + hi[1:, 1:] * 4 + hi[1:, :-1] * 8
    nxt = defaultdict(list)
    T = {1: ["LT"], 2: ["TR"], 3: ["LR"], 4: ["RB"], 5: ["LT", "RB"], 6: ["TB"], 7: ["LB"], 8: ["BL"], 9: ["BT"], 10: ["TR", "BL"], 11: ["BR"], 12: ["RL"], 13: ["RT"], 14: ["TL"]}
    for y, x in zip(*np.nonzero((code > 0) & (code < 15))):
        e = {"T": (0, y, x), "B": (0, y + 1, x), "L": (1, y, x), "R": (1, y, x + 1)}
        for s in T[int(code[y, x])]:
            nxt[e[s[0]]].append(e[s[1]]); nxt[e[s[1]]].append(e[s[0]])

    def pos(k):
        o, y, x = k
        a, b = f[y, x], f[y, x + 1] if o == 0 else f[y + 1, x]
        t = (thr - a) / (b - a)
        return (x + t, y) if o == 0 else (x, y + t)
    seen, out = set(), []
    for k0 in list(nxt):
        if k0 in seen:
            continue
        ring, k, prev = [], k0, None
        while k not in seen:
            seen.add(k); ring.append(pos(k))
            c = [q for q in nxt[k] if q != prev and q not in seen]
            if not c:
                break
            prev, k = k, c[0]
        if len(ring) > 5:
            out.append([((x - 1 + .5) / S - PAD, (y - 1 + .5) / S - PAD) for x, y in ring])
    return out


def up(mask):  # 칸 마스크 → 잘게 나눈 점(바깥은 가장자리 값으로 이어짐)
    return np.kron(np.pad(mask.astype(float), PAD, mode="edge"), np.ones((S, S)))


def smooth(mask, sig=.75, thr=.5, eps=.06, small=1.2, clip=None):
    f = ndi.gaussian_filter(up(mask), sig * S)
    if clip is not None:
        f = np.minimum(f, clip)
    return [ring_rdp(r, eps) for r in contours(f, thr) if abs(area(r)) > small]


def smooth_line(p, sig):
    if len(p) < 4:
        return p
    a = np.array(p, float); n = min(len(a) - 1, int(sig * 4))
    q = np.vstack([2 * a[0] - a[n:0:-1], a, 2 * a[-1] - a[-2:-n - 2:-1]])
    r = ndi.gaussian_filter1d(q, sig, axis=0)[n:n + len(a)]; r[0], r[-1] = a[0], a[-1]
    return [tuple(v) for v in r]


def centerlines(cells):
    """가는 칸 무리(다리·좁은 길) → 가운데 선들 [{p, w}]"""
    if not cells.any():
        return []
    lab, n = ndi.label(cells, np.ones((3, 3))); ed = ndi.distance_transform_edt(np.pad(cells, 1))[1:-1, 1:-1]; out = []
    for k in range(1, n + 1):
        C = {(int(x), int(y)) for y, x in zip(*np.nonzero(lab == k))}; left = set(C); first = True
        while left and (first or len(left) >= 4):
            def far(s0, goal):
                D, P, h = {s0: 0}, {}, [(0, s0)]
                while h:
                    d, (x, y) = heapq.heappop(h)
                    if d > D[(x, y)]:
                        continue
                    for a in (-1, 0, 1):
                        for b in (-1, 0, 1):
                            q = (x + a, y + b)
                            if q in C and q != (x, y):
                                e = d + math.hypot(a, b) * (1 + 1.5 / ed[q[1], q[0]])
                                if e < D.get(q, 1e9):
                                    D[q] = e; P[q] = (x, y); heapq.heappush(h, (e, q))
                g = max((q for q in D if q in goal), key=lambda q: D[q], default=s0)
                path = [g]
                while path[-1] in P:
                    path.append(P[path[-1]])
                return g, path
            a, _ = far(next(iter(left)), left); _, path = far(a, left if first else C)
            if not first:  # 가지: 본줄기까지 가장 가까운 길
                _, path = far(a, left)
                i = next((i for i, q in enumerate(path[::-1]) if q not in left), None)
                if i:
                    path = path[::-1][:i + 1]
            w = max(1, 2 * float(np.mean([ed[y, x] for x, y in path])) - 1); r = w / 2 + .75
            pts = [(x + .5, y + .5) for x, y in path]
            if len(pts) == 1:
                x, y = pts[0]; pts = [(x - .4, y), (x + .4, y)]
            D2 = densify(pts, .5); new = {q for q in left if min(math.dist((q[0] + .5, q[1] + .5), z) for z in D2) < r}
            if first or len(new) >= 3:
                out.append({"p": rdp(smooth_line(D2, 3), .05), "w": round(w, 2), "n": len(new)})
            left -= new or left; first = False
    return out


# ── OSM ──
CACHE = {}


def osm(name):
    if name in CACHE:
        return CACHE[name]
    root = ET.parse(ROOT / f"real/{name}.osm").getroot()
    N = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in root.findall("node")}
    tg = lambda e: {t.get("k"): t.get("v") for t in e.findall("tag")}
    W = {w.get("id"): (tg(w), [n.get("ref") for n in w.findall("nd") if n.get("ref") in N]) for w in root.findall("way")}
    extra = []
    for r in root.findall("relation"):  # 여러 조각으로 된 면(숲·건물·물)의 바깥 고리 잇기
        t = tg(r)
        if t.get("type") != "multipolygon":
            continue
        segs = [W[m.get("ref")][1][:] for m in r.findall("member") if m.get("type") == "way" and m.get("role") != "inner" and m.get("ref") in W]
        segs = [s for s in segs if len(s) > 1]
        while segs:
            c = segs.pop()
            while c[0] != c[-1]:
                i = next((i for i, s in enumerate(segs) if c[-1] in (s[0], s[-1])), None)
                if i is None:
                    break
                s = segs.pop(i); c += s[1:] if s[0] == c[-1] else s[::-1][1:]
            if c[0] == c[-1] and len(c) > 3:
                extra.append((t, c))
    CACHE[name] = [(t, [N[r] for r in p]) for t, p in list(W.values()) + extra if t and len(p) > 1]
    return CACHE[name]


ROAD_W = {"motorway": 4, "trunk": 3.6, "primary": 3.2, "secondary": 2.8, "tertiary": 2.2, "residential": 1.5, "unclassified": 1.5, "living_street": 1.4, "service": 1, "pedestrian": 1.2}
FOOT = {"footway", "path", "cycleway", "steps", "track", "pedestrian", "bridleway", "corridor"}


def rect_of(cells):  # 건물 칸 → 가장 작은 네모
    P = np.array([(x + a, y + b) for x, y in cells for a in (.06, .94) for b in (.06, .94)]); best = None
    for d in range(0, 90, 3):
        c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); R = np.array([[c, s], [-s, c]]); q = P @ R.T
        lo, hi = q.min(0), q.max(0); A = np.prod(hi - lo)
        if best is None or A < best[0] - .05:
            best = (A, [tuple(np.array(v) @ R) for v in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))])
    return best


def make(key):
    mapf, of = SRC[key]; m = json.loads((ROOT / "data" / mapf).read_text(encoding="utf-8")); G = m["geo"]; W, H = m["w"], m["h"]
    R = np.array([list(r) for r in m["rows"]]); isin = lambda s: np.isin(R, list(s))
    ways = []
    for t, p in osm(of):
        q = [((lo - G["w"]) * G["mx"] / G["cell"], (G["n"] - la) * G["my"] / G["cell"]) for la, lo in p]
        xs, ys = [a for a, _ in q], [b for _, b in q]
        if max(xs) > -3 and min(xs) < W + 3 and max(ys) > -3 and min(ys) < H + 3:
            ways.append((t, q))
    inside = ~isin("X")
    at = lambda x, y: R[min(H - 1, max(0, int(y))), min(W - 1, max(0, int(x)))]

    # 1) 실제 길이 숲 칸에 묻혀 끊긴 곳: 길 칸으로 열어 줌
    lines = []
    for t, q in ways:
        hw = t.get("highway")
        if (hw in FOOT or hw in ROAD_W) and t.get("area") != "yes" and t.get("tunnel") != "yes":
            lines.append((hw, rdp(q, .04), t))
    opened = 0
    for hw, q, t in lines:
        for x, y in densify(q, .2):
            for a, b in ((0, 0), (.45, 0), (0, .45)):
                X, Y = int(x + a), int(y + b)
                if 0 <= X < W and 0 <= Y < H and R[Y, X] == "t":
                    R[Y, X] = "p"; opened += 1

    # 2) 나무 솎기
    t = isin("t"); F = ndi.binary_opening(np.pad(t, 2, mode="edge"), np.ones((3, 3)))[2:-2, 2:-2] & t
    wn = ndi.binary_dilation(isin(WALK), np.ones((3, 3)))
    score = np.array([[hsh(x, y, 11) + (.35 if wn[y, x] else 0) for x in range(W)] for y in range(H)])
    order = sorted(zip(*np.nonzero(t)), key=lambda c: -score[c]); kept = np.zeros_like(t)
    for y, x in order:
        r = 1 if F[y, x] or hsh(x, y, 12) < .5 else 2
        if not kept[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].any():
            kept[y, x] = True
    R[t & F & ~kept] = "f"; R[t & ~F & ~kept] = "g"
    sx, sy = m["start"]["x"], m["start"]["y"]

    def reach():
        seen = np.zeros((H, W), bool); seen[sy, sx] = True; q = deque([(sx, sy)]); w = isin2(R)
        while q:
            x, y = q.popleft()
            for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= a < W and 0 <= b < H and not seen[b, a] and w[b, a]:
                    seen[b, a] = True; q.append((a, b))
        return seen
    isin2 = lambda r: np.isin(r, list(WALK))
    old = np.array([list(r) for r in m["rows"]]); sn = reach()
    R[isin2(R) & ~sn & (old == "t")] = "f"
    isin = lambda s: np.isin(R, list(s))
    walk = isin(WALK); wet = isin(WATER)

    # 3) 물: 다리 밑도 물로 이어지게
    near = ndi.binary_dilation(wet, np.ones((3, 3)))
    b = isin("b"); water = wet | (b & near)
    for _ in range(3):
        water |= b & ndi.binary_dilation(water) & ~ndi.binary_dilation(isin("gpklt"))
    marsh = isin("r"); water_m = water | (marsh & ndi.binary_dilation(wet))
    V = {}
    V["inside"] = smooth(inside, .8, small=3)
    V["water"] = smooth(water_m, .7, .47, small=1)
    V["deep"] = smooth(isin("D"), 1.2, small=4)
    V["marsh"] = smooth(marsh | (b & ndi.binary_dilation(marsh)), .7, .42, small=.8)
    fr = isin("f") | (t & F & kept)
    V["forest"] = smooth(fr, .7, .5, small=2)
    V["flower"] = smooth(isin("l"), .5, .4, small=.5)

    # 4) 길: 실제 선 + 남은 칸
    paved, strokes = isin("pk"), []
    cover = np.zeros((H, W), bool)
    inn = ndi.binary_dilation(inside)
    for hw, q, tg in lines:
        D = densify(q, .25); ok = [0 <= x < W and 0 <= y < H and at(x, y) in WALK for x, y in D]
        for i in range(1, len(ok) - 1):  # 한두 점 끊긴 것은 이음
            if not ok[i] and any(ok[max(0, i - 5):i]) and any(ok[i + 1:i + 6]):
                ok[i] = True
        i = 0
        while i < len(D):
            if not ok[i]:
                i += 1; continue
            j = i
            while j + 1 < len(D) and ok[j + 1]:
                j += 1
            run = D[i:j + 1]; i = j + 1
            if len(run) < 6 or sum(at(x, y) in "pk" for x, y in run) < len(run) * .25:
                continue
            ws = []  # 칸 지도에서 잰 길 폭
            for a, c in zip(run[2:-2:3], run[4::3]):
                dx, dy = c[0] - a[0], c[1] - a[1]; L = math.hypot(dx, dy) or 1; n = 0
                for sg in (1, -1):
                    for s in range(0 if sg > 0 else 1, 14):
                        if at(a[0] - dy / L * s * .25 * sg, a[1] + dx / L * s * .25 * sg) not in "pk":
                            break
                        n += 1
                ws.append(n * .25)
            foot = hw in FOOT; w = float(np.median(ws)) if ws else 1
            w = min(max(w * .6, .85), 1.7) if foot else max(ROAD_W[hw], min(w * .7, 2))
            if tg.get("footway") in ("crossing", "sidewalk"):
                w = min(w, 1.1)
            if not foot and len(run) < 24:
                continue
            strokes.append({"p": rdp(run, .05), "w": round(w, 2), "k": "foot" if foot else "car", "br": tg.get("bridge") in ("yes", "boardwalk") or tg.get("surface") == "wood"})
    im = Image.new("L", (W * S, H * S)); dr = ImageDraw.Draw(im)
    for s in strokes:
        P = [(x * S, y * S) for x, y in s["p"]]; dr.line(P, fill=255, width=max(1, round((s["w"] + 2) * S)), joint="curve")
    cov = np.array(im).reshape(H, S, W, S).mean((1, 3)) > 120
    rest = isin("p") & ~cov
    blob = ndi.binary_opening(rest, np.ones((4, 4)))  # 실제 길과 떨어진 넓은 마당만 면으로
    lab, n = ndi.label(blob); sz = ndi.sum(blob, lab, range(1, n + 1)) if n else []
    for k, v in enumerate(sz):
        if v < 20:
            blob[lab == k + 1] = False
    blob = ndi.binary_dilation(blob) & rest
    V["path"] = smooth(blob, .8, .45, small=3)
    trail = [c for c in centerlines(rest & ~ndi.binary_dilation(blob)) if c["n"] >= 5 and len(c["p"]) > 1]
    by = ndi.binary_dilation(cov, np.ones((3, 3)), iterations=2)  # 실제 길 바로 옆에 남은 토막은 버림
    side = lambda c: np.mean([by[min(H - 1, max(0, int(y))), min(W - 1, max(0, int(x)))] for x, y in densify(c["p"], .4)])
    trail = [c for c in trail if side(c) < .6 or c["n"] >= 18 and side(c) < .85]
    # 숲속에 끊긴 산책로는 걸을 수 있는 칸을 따라 가까운 길까지 오솔길로 잇는다
    net = ndi.binary_dilation(cov & isin("pk")) & walk | blob | isin("k")
    if not net.any() and trail:
        for x, y in densify(trail[0]["p"], .4):
            net[min(H - 1, int(y)), min(W - 1, int(x))] = True
    todo = trail[:]
    while todo:
        D, P, h = {}, {}, []
        for y, x in zip(*np.nonzero(net)):
            D[(int(x), int(y))] = 0; h.append((0, (int(x), int(y))))
        heapq.heapify(h); own = {}
        for k, c in enumerate(todo):
            for x, y in densify(c["p"], .4):
                own.setdefault((int(x), int(y)), k)
        hit = None
        while h:
            d, (x, y) = heapq.heappop(h)
            if d > D[(x, y)] or d > 40:
                continue
            if (x, y) in own:
                hit = (x, y); break
            for a in (-1, 0, 1):
                for b2 in (-1, 0, 1):
                    q = (x + a, y + b2)
                    if 0 <= q[0] < W and 0 <= q[1] < H and walk[q[1], q[0]] and walk[y, q[0]] and walk[q[1], x]:
                        e = d + math.hypot(a, b2) * (1 if R[q[1], q[0]] in "pk" else 1.3 + .5 * hsh(*q, 9))
                        if e < D.get(q, 1e9):
                            D[q] = e; P[q] = (x, y); heapq.heappush(h, (e, q))
        if not hit:
            break
        path = [hit]
        while path[-1] in P:
            path.append(P[path[-1]])
        c = todo.pop(own[hit])
        if len(path) > 2:
            strokes.append({"p": rdp(smooth_line(densify([(x + .5, y + .5) for x, y in path], .5), 2.5), .05), "w": .8, "k": "foot"})
            for x, y in path:
                net[y, x] = True
        for x, y in densify(c["p"], .4):
            net[min(H - 1, int(y)), min(W - 1, int(x))] = True
    for c in trail:
        strokes.append({"p": c["p"], "w": round(min(1.5, max(.9, c["w"] * .6)), 2), "k": "foot"})
    V["plaz"] = smooth(isin("k"), .6, .45, small=2)
    V["stroke"] = strokes
    V["deck"] = []; land = np.zeros((H, W), bool)
    im = Image.new("L", (W * S, H * S)); dr = ImageDraw.Draw(im)
    for s in strokes:
        if not s.pop("br", False):
            dr.line([(x * S, y * S) for x, y in s["p"]], fill=255, width=round((s["w"] + .8) * S), joint="curve")
    on = np.array(im).reshape(H, S, W, S).mean((1, 3)) > 120
    lab, n = ndi.label(b, np.ones((3, 3)))
    for k in range(1, n + 1):
        c = lab == k; z = c.sum(); rim = ndi.binary_dilation(c, np.ones((3, 3))) & ~c
        if (on & c).sum() > z * .55 and z < 60 or z <= 2 and (rim & wet).sum() < 4:
            land |= c
    if land.any():
        V["water"] = smooth(water_m & ~ndi.binary_dilation(land), .7, .47, small=1)
        for c in centerlines(land):
            strokes.append({"p": c["p"], "w": max(1, min(c["w"], 1.7)), "k": "foot"})
    for c in centerlines(b & ~land):
        p = c["p"]
        if len(p) > 1 and math.dist(p[0], p[-1]) > 1:  # 양 끝을 땅 쪽으로 조금 더
            for e, i in ((0, 1), (-1, -2)):
                d = math.dist(p[e], p[i]) or 1; p[e] = (p[e][0] + (p[e][0] - p[i][0]) / d * .6, p[e][1] + (p[e][1] - p[i][1]) / d * .6)
        V["deck"].append({"p": p, "w": max(1.05, min(c["w"], 4))})

    # 5) 안쪽 건물·운동장·놀이터·주차장
    blds, used = [], np.zeros((H, W), bool); Bm = isin("B"); lab, n = ndi.label(Bm, np.ones((3, 3)))
    polys = [(tg, q[:-1]) for tg, q in ways if (tg.get("building") or tg.get("building:part")) and len(q) > 3 and math.dist(q[0], q[-1]) < .01]
    cells_in = lambda p: [(x, y) for y in range(max(0, int(min(b for _, b in p))), min(H, int(max(b for _, b in p)) + 1)) for x in range(max(0, int(min(a for a, _ in p))), min(W, int(max(a for a, _ in p)) + 1)) if inpoly(x + .5, y + .5, p)]
    outb, taken = [], np.zeros((H, W), bool)
    for tg, p in polys:
        c = cells_in(p) or [(min(W - 1, max(0, int(p[0][0]))), min(H - 1, max(0, int(p[0][1]))))]; A = abs(area(p))
        nb = sum(Bm[y, x] for x, y in c); ni = sum(inside[y, x] for x, y in c)
        if nb >= len(c) * .5 and A > .4:
            lv = float(tg.get("building:levels", 0) or 0) if str(tg.get("building:levels", "0")).replace(".", "").isdigit() else 0
            blds.append((A, [tuple(v) for v in rdp(p + p[:1], .03)[:-1]], lv))
            for x, y in c:
                taken[y, x] = True
        elif ni == 0 and A > .5:
            outb.append((tg, p, A))
    taken = ndi.binary_dilation(taken, np.ones((3, 3)))
    for k in range(1, n + 1):
        cs = [(int(x), int(y)) for y, x in zip(*np.nonzero((lab == k) & ~taken))]
        if not cs or (taken & (lab == k)).any() and len(cs) < 5:
            continue
        A, r = rect_of(cs)
        if A > len(cs) * 1.9 and len(cs) > 4:  # 네모가 아니면 칸 모양 그대로(모서리만 다듬음)
            mk = np.zeros((H, W), bool)
            for x, y in cs:
                mk[y, x] = True
            for r in smooth(mk, .35, .5, .25, 1):
                blds.append((abs(area(r)), r, 0))
        else:
            blds.append((A, r, 0))
    V["blds"] = []
    for i, (A, p, lv) in enumerate(sorted(blds, key=lambda v: max(b for _, b in v[1]))):
        small = A < 14; fl = int(min(4, lv or (1 if A < 30 else 2)))
        V["blds"].append({"p": [[round(a, 2), round(b, 2)] for a, b in p], "h": 12 if small else 8 + fl * 9, "fl": 1 if small else fl, "roof": "tile" if small and len(p) <= 6 else "grey" if small else ["blue", "grey", "green"][i % 3]})
    V["pitch"], V["lot"] = [], []
    for tg, q in ways:
        if len(q) < 4 or math.dist(q[0], q[-1]) > .01:
            continue
        p = q[:-1]; c = cells_in(p)
        if not c or sum(inside[y, x] for x, y in c) < len(c) * .6 or sum(R[y, x] in WALK for x, y in c) < len(c) * .5:
            continue
        if tg.get("leisure") in ("pitch", "playground", "track", "fitness_station") and abs(area(p)) > 1:
            V["pitch"].append({"p": rdp(q, .06)[:-1], "k": "play" if tg["leisure"] in ("playground", "fitness_station") else tg.get("sport") or tg["leisure"]})
        elif tg.get("amenity") == "parking":
            V["lot"].append(rdp(q, .06)[:-1])

    # 6) 바깥 동네
    out = {"area": [], "road": [], "cross": [], "bld": [], "rail": [], "water": []}
    for tg, q in ways:
        closed = math.dist(q[0], q[-1]) < .01 and len(q) > 3; hw = tg.get("highway")
        if hw and tg.get("tunnel") != "yes" and not closed or hw in ROAD_W:
            if tg.get("footway") == "crossing":
                out["cross"].append(rdp(q, .05)); continue
            if hw in ROAD_W or hw in FOOT:
                w = .55 if hw in FOOT else ROAD_W[hw] * (.75 if tg.get("oneway") == "yes" and ROAD_W[hw] > 2 else 1)
                if any(0 <= x < W and 0 <= y < H and not inside[int(y), int(x)] for x, y in densify(q, .7)):
                    out["road"].append({"p": rdp(q, .06), "w": round(w, 2), "k": "foot" if hw in FOOT else "big" if w > 1.9 else "car"})
        elif tg.get("railway") in ("rail", "subway", "light_rail") and tg.get("tunnel") != "yes":
            out["rail"].append(rdp(q, .06))
        elif tg.get("waterway") in ("river", "stream", "canal") and not closed and tg.get("tunnel") != "yes":
            out["water"].append({"p": rdp(q, .06), "w": 2.4 if tg["waterway"] == "river" else 1})
        elif closed and not tg.get("building"):
            k = tg.get("leisure") if tg.get("leisure") in ("park", "garden", "golf_course", "pitch") else "wood" if tg.get("natural") in ("wood", "scrub") or tg.get("landuse") == "forest" else "water" if tg.get("natural") == "water" or tg.get("landuse") == "reservoir" \
                else "field" if tg.get("landuse") in ("farmland", "orchard", "greenhouse_horticulture", "allotments", "farmyard", "plant_nursery") else "grass" if tg.get("landuse") in ("grass", "meadow", "recreation_ground", "village_green") or tg.get("natural") == "grassland" \
                else tg.get("amenity") if tg.get("amenity") in ("parking", "school") else tg.get("landuse") if tg.get("landuse") in ("residential", "commercial", "retail", "railway", "construction", "industrial") else None
            if k and abs(area(q[:-1])) > 2:
                out["area"].append({"p": rdp(q, .1)[:-1], "k": tg.get("sport", "pitch") if k == "pitch" else k})
    out["area"].sort(key=lambda a: -abs(area(a["p"])))
    up_in = ndi.binary_erosion(inside)
    for tg, p, A in outb:
        kd = tg.get("building"); apt = kd in ("apartments", "residential", "dormitory") and A > 12
        lv = str(tg.get("building:levels", "")); lv = float(lv) if lv.replace(".", "").isdigit() else 0
        h = 44 if apt or lv > 8 else 34 if kd == "school" else min(34, 10 + lv * 5) if lv else 26 if A > 25 else 16
        pts = densify(p + p[:1], .5); k = 0
        while k * 4 < h and not any(0 <= x < W and 0 <= y - k / 4 < H and inside[int(y - k / 4), int(x)] for x, y in pts):  # 공원 위로 건물이 솟아 가리지 않게
            k += 1
        h = min(h, max(3, k * 4 - 3))
        out["bld"].append({"p": rdp(p + p[:1], .05)[:-1], "h": h, "fl": max(1, round(h / 9)) if h > 16 else 1})
    out["bld"].sort(key=lambda b: max(y for _, y in b["p"]))

    # 바깥 나무 자리
    im = Image.new("L", (W, H)); dr = ImageDraw.Draw(im)  # 나무 확률
    dens = {"wood": 90, "park": 45, "golf_course": 22, "garden": 45, "grass": 24, "residential": 22, "school": 18, "field": 4, "railway": 3, "commercial": 12, "retail": 12, "industrial": 10}
    dr.rectangle((0, 0, W, H), fill=26)
    for a in out["area"]:
        dr.polygon([(x, y) for x, y in a["p"]], fill=dens.get(a["k"], 0))
    im4 = Image.new("L", (W * S, H * S)); dr = ImageDraw.Draw(im4); sc = lambda p, o=0: [(x * S, (y + o) * S) for x, y in p]
    for r in out["road"] + out["water"]:
        dr.line(sc(r["p"]), fill=255, width=int((r["w"] + 1.3) * S), joint="curve")
    for r in out["rail"]:
        dr.line(sc(r), fill=255, width=2 * S)
    for b_ in out["bld"]:
        for o in (0, -b_["h"] / 16, 1.2, 2.2, -b_["h"] / 32):
            dr.polygon(sc(b_["p"], o), fill=255)
    no = np.array(im4).reshape(H, S, W, S).max((1, 3)) > 0
    di = ndi.distance_transform_edt(~inside); pr = np.array(im) / 255 * np.where(di < 13, 1, .45); pr = np.where((di <= 3) & (pr > .05), np.maximum(pr, .2), pr)
    put = np.zeros((H, W), bool); deco = []
    for y in range(H):
        for x in range(W):
            if not inside[y, x] and di[y, x] > 1 and not no[y, x] and hsh(x, y, 5) < pr[y, x] and not put[max(0, y - 1):y + 1, max(0, x - 1):x + 2].any():
                put[y, x] = True; deco.append(y * W + x)

    # 7) 울타리: 공원 경계(물가·길이 나가는 곳·지도 끝은 비움)
    im = Image.new("L", (W * S, H * S)); dr = ImageDraw.Draw(im)
    for s in strokes + [r for r in out["road"]]:
        dr.line(sc(s["p"]), fill=255, width=int((s["w"] + 1.2) * S), joint="curve")
    for s in V["deck"]:
        dr.line(sc(s["p"]), fill=255, width=int((s["w"] + 1.6) * S), joint="curve")
    for a in out["area"]:
        if a["k"] == "water":
            dr.polygon(sc(a["p"]), fill=255)
    gap = np.array(im) > 0; gap |= np.kron(ndi.binary_dilation(wet | marsh | isin("b"), np.ones((3, 3))), np.ones((S, S), bool)) > 0
    fence = []
    for r in V["inside"]:
        run = []
        for x, y in densify(r + r[:1], .55) + [None, None][:0]:
            good = 1.2 < x < W - 1.2 and 1.2 < y < H - 1.2 and not gap[int(y * S), int(x * S)]
            if good:
                run.append((x, y))
            elif run:
                fence.append(run); run = []
        if run:
            fence.append(run)
    V["fence"] = [rdp(f, .05) for f in fence if len(f) > 4]
    # 건물 모양과 칸 맞추기: 건물에 덮인 칸은 B, 건물 밖으로 남은 B는 풀밭, 그래서 끊긴 칸은 막음
    cen = lambda x, y: any(inpoly(x + .5, y + .5, b_["p"]) for b_ in V["blds"])
    for y in range(H):
        for x in range(W):
            c = R[y, x]
            if c == "B" and not cen(x, y):
                R[y, x] = "g"
            elif c in WALK and V["blds"] and cen(x, y):
                R[y, x] = "B"
    before = isin(WALK) & sn; now_ = reach()
    for y, x in zip(*np.nonzero(isin(WALK) & ~now_ & (before | Bm))):
        R[y, x] = "f"
    walk = isin(WALK)
    V["walk"] = smooth(walk | (t & ~F & isin("t")), .55, .5, .06, .3)

    # 묶기
    ring = lambda L: [pack(p) for p in L]
    vec = {k: ring(V[k]) for k in ("inside", "water", "deep", "marsh", "forest", "flower", "path", "plaz", "walk", "fence", "lot")}
    vec["blds"] = V["blds"]
    for k in ("stroke", "deck"):
        vec[k] = [{**{a: v for a, v in s.items() if a != "n"}, "p": pack(s["p"])} for s in V[k]]
    vec["pitch"] = [{"p": pack(s["p"]), "k": s["k"]} for s in V["pitch"]]
    vec["out"] = {"area": [{"p": pack(a["p"]), "k": a["k"]} for a in out["area"]], "road": [{**r, "p": pack(r["p"])} for r in out["road"]], "water": [{**r, "p": pack(r["p"])} for r in out["water"]],
                  "cross": ring(out["cross"]), "rail": ring(out["rail"]), "bld": [{**b_, "p": pack(b_["p"])} for b_ in out["bld"]]}
    vec["deco"] = [a - b for a, b in zip(deco, [0] + deco)]
    vec["park"] = 1
    m = dict(m); m["rows"] = ["".join(r) for r in R]; m["vec"] = vec
    s = json.dumps(m, ensure_ascii=False, separators=(",", ":"))
    (ROOT / f"data/smooth_{key}.json").write_text(s, encoding="utf-8")
    print(f"{key:13}{W}x{H} {len(s) // 1024:4}KB 길 {len(strokes)} 데크 {len(V['deck'])} 건물 {len(V['blds'])} 바깥건물 {len(out['bld'])} 운동장 {len(V['pitch'])} 주차장 {len(V['lot'])} 나무 {int(isin('t').sum())} 바깥나무 {len(deco)} 열린 길칸 {opened}", flush=True)


for k in sys.argv[1:] or SRC:
    make(k)
