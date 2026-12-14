"""부드러운 지도 시험판(성사고등학교) 자료 만들기. 2026-12-14 선생님: 네모 칸 지도가 이질감이 있어 부드러운 지도로, 학교 모양도 학교답게.

칸(rows)은 생물 자리 고르기에만 쓰고, 화면과 걷기 판정은 vec(실제 OSM 선·다각형, 칸 좌표)로 한다.
- 본관·교문 앞 도로·아파트·중학교·학교 안 찻길: OSM(real/seongsa.osm) 그대로
- OSM에 없는 것(운동장 위쪽 파란 지붕 건물, 줄무늬 지붕 통로, 작은 코트, 주차 자리)은 게임용으로 대략 놓음(위성 사진을 따라 그리지 않음)
사용법: python -X utf8 tools/make_smooth_school.py  →  data/smooth_seongsago.json
시험판 만들기: python -X utf8 tools/build_smooth.py  →  smooth.html (index.html은 그대로)
"""
import json
import math
import xml.etree.ElementTree as ET
from collections import Counter, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
base = json.loads((ROOT / "data/zone_seongsago.json").read_text(encoding="utf-8"))
W, H, G = base["w"], base["h"], base["geo"]
root = ET.parse(ROOT / "real/seongsa.osm").getroot()
N = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in root.findall("node")}
WAYS = {}
for w in root.findall("way"):
    pts = [((N[r][1] - G["w"]) * G["mx"] / G["cell"], (G["n"] - N[r][0]) * G["my"] / G["cell"]) for r in (n.get("ref") for n in w.findall("nd")) if r in N]
    if any(-12 < x < W + 12 and -12 < y < H + 12 for x, y in pts):
        WAYS[w.get("id")] = ({t.get("k"): t.get("v") for t in w.findall("tag")}, [(round(x, 2), round(y, 2)) for x, y in pts])

ring = lambda i: WAYS[i][1][:-1]
SCHOOL, MAIN = "607690478", "612050319"
bound = ring(SCHOOL)

# 본관: 남서쪽 낮은 부분(옥상 정원)과 4층 본관으로 나눔
cut, corner = (19.8, 29.1), (22.5, 31.7)
low = [cut, (16.1, 32.9), (18.4, 34.9), (20.7, 33.6), corner]
drop = {(16.1, 32.9), (18.4, 34.9), (20.7, 33.6)}
main = []
for p in ring(MAIN):
    if any(math.dist(p, d) < .1 for d in drop):
        continue
    main.append(p)
    if (round(p[0], 1), round(p[1], 1)) == (25.0, 29.0):
        pass
i = next(k for k, p in enumerate(main) if (round(p[0], 1), round(p[1], 1)) == cut)
# cut과 (25,29) 사이에 corner를 넣음(다각형은 시작점이 맞물림)
j = next(k for k, p in enumerate(main) if (round(p[0], 1), round(p[1], 1)) == (25.0, 29.0))
main = main[j:] + main[:j]
if main[-1] != corner:
    main.append(corner)
# 북쪽 동(wing)·가운데 동(main)·북쪽 동 뒤 낮은 부분(low2)으로 한 번 더 나눔: X = 두 동이 만나는 안쪽 모서리
X = (29.55, 19.25)
ia, ib, ic = (min(range(len(main)), key=lambda k: math.dist(main[k], q)) for q in ((30.9, 20.6), (23.2, 12.9), (27.3, 21.6)))
wing = main[ia:ib + 1] + [X]
low2 = main[ib:ic + 1] + [X]
main = main[:ia + 1] + [X] + main[ic:]

# 운동장 좌표: a = 본관 쪽(0) → 교문 쪽(1), c = 본관 옆(0) → 도로 쪽(1)
A, B, C, D4 = (32.4, 24.3), (39.7, 31.0), (25.7, 46.1), (18.4, 39.4)


def P(a, c):
    x = (1 - a) * ((1 - c) * A[0] + c * B[0]) + a * ((1 - c) * D4[0] + c * C[0])
    y = (1 - a) * ((1 - c) * A[1] + c * B[1]) + a * ((1 - c) * D4[1] + c * C[1])
    return (round(x, 2), round(y, 2))


quad = lambda a0, a1, c0, c1: [P(a0, c0), P(a0, c1), P(a1, c1), P(a1, c0)]
hall = quad(.03, .43, .50, 1.0)
court = quad(.06, .38, .05, .42)
field = quad(.47, .985, .02, .98)
walkway = quad(.02, .86, -.16, -.055)
hoop = [(18.1, 35.6), (20.0, 37.4), (18.0, 39.1), (16.3, 37.2)]
plaza = [[(24.6, 28.7), (28.4, 23.6), (31.0, 20.7), (33.1, 20.6), (38.6, 25.6), (40.6, 24.0), (42.6, 26.6), (40.6, 31.4), P(.45, 1.03), P(.45, -.02), P(1, -.02), (17.6, 41.0), (16.6, 37.6), (18.6, 35.0), (20.9, 33.7)],
         [(15.4, 24.9), (19.8, 29.1), (16.1, 32.9), (14.2, 33.6), (9.6, 29.0), (9.4, 26.4), (11.4, 23.6)]]
drives = [{"pts": WAYS["612050315"][1][1:], "w": 1.7}, {"pts": WAYS["612050316"][1], "w": 1.4}]
garden = [[(18.9, 18.3), (21.2, 20.6), (23.6, 23.2)]]  # 건물 사이 안마당 산책길
cars = [[10.9, 27.3, .72, "#e8e8e6"], [12.0, 28.4, .72, "#55606c"], [14.4, 30.7, .72, "#b9c2ca"], [10.0, 25.9, .72, "#a8483c"]]

inpoly = lambda x, y, p: sum((a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0] for a, b in zip(p, p[1:] + p[:1])) % 2 == 1


def dline(x, y, pts, close=False):
    d = 1e9
    for a, b in zip(pts, pts[1:] + (pts[:1] if close else [])):
        vx, vy = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((x - a[0]) * vx + (y - a[1]) * vy) / (vx * vx + vy * vy or 1)))
        d = min(d, math.hypot(x - a[0] - t * vx, y - a[1] - t * vy))
    return d


def h(x, y, s):
    v = math.sin(x * 127.1 + y * 311.7 + s * 74.7) * 43758.5453
    return v - math.floor(v)


R = [["X"] * W for _ in range(H)]
solid = [wing, low2, main, low, hall]
for y in range(H):
    for x in range(W):
        cx, cy = x + .5, y + .5
        db = dline(cx, cy, bound, True)
        if not inpoly(cx, cy, bound) or db < .55:
            continue
        S = [(cx + a, cy + b) for a in (-.4, 0, .4) for b in (-.4, 0, .4)]
        if any(inpoly(a, b, s) for a, b in S for s in solid):
            R[y][x] = "B"; continue
        dr = min(dline(cx, cy, d["pts"]) - d["w"] / 2 for d in drives)
        if inpoly(cx, cy, field) or dr < 0:
            R[y][x] = "p"
        elif inpoly(cx, cy, court) or inpoly(cx, cy, hoop) or any(inpoly(cx, cy, p) for p in plaza) or inpoly(cx, cy, walkway):
            R[y][x] = "k"
        elif min(dline(cx, cy, p) for p in garden) < .5:
            R[y][x] = "p"
        else:
            R[y][x] = "g"
# 나무: 울타리 안쪽 줄, 안마당, 운동장 끝(사진 자리)
for y in range(H):
    for x in range(W):
        if R[y][x] != "g":
            continue
        cx, cy = x + .5, y + .5
        near = any(R[y + b][x + a] == "t" for a, b in ((-1, 0), (0, -1), (-1, -1), (1, -1)))
        edge = dline(cx, cy, bound, True) < 1.7
        hidden = any(inpoly(cx, cy + k, s) for s in solid for k in (.8, 1.6, 2.4))
        pr = .85 if edge else .16
        edgefield = dline(cx, cy, field, True) < 1.3 and dline(cx, cy, bound, True) > 3
        if not near and not hidden and not edgefield and h(x, y, 1) < pr and all(R[y + b][x + a] != "B" for a in (-1, 0, 1) for b in (-1, 0)):
            R[y][x] = "t"
# 화단: 본관 앞 벽 따라, 교문 안쪽
for a, b in [(34, 23), (35, 24), (36, 25), (37, 26), (21, 35), (22, 34)]:
    if R[b][a] in "kg":
        R[b][a] = "l"
start = (22, 45)
seen = {start}; q = deque([start]); WALK = "gpkbl"
assert R[start[1]][start[0]] in WALK, R[start[1]][start[0]]
while q:
    x, y = q.popleft()
    for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
        if 0 <= a < W and 0 <= b < H and (a, b) not in seen and R[b][a] in WALK:
            seen.add((a, b)); q.append((a, b))
lost = [(x, y) for y in range(H) for x in range(W) if R[y][x] in WALK and (x, y) not in seen]
for x, y in lost:
    R[y][x] = "t" if R[y][x] == "g" else "X"

out = {"area": [], "road": [], "cross": [], "bld": [], "rail": []}
for wid, (t, pts) in WAYS.items():
    if wid in (SCHOOL, MAIN, "612050317"):
        continue
    if t.get("building"):
        out["bld"].append({"p": pts[:-1], "k": t["building"]})
    elif t.get("footway") == "crossing":
        out["cross"].append(pts)
    elif t.get("highway"):
        if wid in ("612050315", "612050316"):
            continue
        out["road"].append({"p": pts, "w": 2.2 if t["highway"] == "primary" else .6 if t["highway"] == "footway" else 1.4, "k": t["highway"]})
    elif t.get("railway"):
        out["rail"].append(pts)
    elif t.get("leisure") in ("pitch", "park") or t.get("amenity") in ("parking", "school") or t.get("landuse") in ("residential", "railway"):
        out["area"].append({"p": pts[:-1], "k": t.get("sport") or t.get("leisure") or t.get("amenity") or t.get("landuse")})
order = {"residential": 0, "railway": 0, "school": 1, "park": 1, "parking": 2}
out["area"].sort(key=lambda a: order.get(a["k"], 3))
deco = []
for y in range(0, H):
    for x in range(0, W):
        cx, cy = x + .5, y + .5
        if inpoly(cx, cy, bound) or dline(cx, cy, bound, True) < .8 or h(x, y, 5) > .13:
            continue
        if any(inpoly(cx, cy + k, b["p"]) for b in out["bld"] for k in (-.6, 0, 1, 2)) or any(dline(cx, cy, r["p"]) < r["w"] / 2 + .6 for r in out["road"]):
            continue
        if any(inpoly(cx, cy, a["p"]) and a["k"] not in ("residential", "railway", "school", "park") for a in out["area"]) or any(dline(cx, cy, r) < 1 for r in out["rail"]):
            continue
        deco.append([round(cx + h(x, y, 6) * .6 - .3, 2), round(cy, 2)])

m = dict(base)
m.pop("chalk", None)
m["rows"] = ["".join(r) for r in R]
m["start"] = {"x": start[0], "y": start[1]}
m["labels"] = [{"x": 19, "y": 41, "text": "운동장"}]
m["vec"] = {"bound": bound, "gate": [25.0, 48.5], "out": out, "deco": deco, "plaza": plaza, "drives": drives, "garden": garden,
            "field": field, "court": court, "hoop": hoop, "cars": cars,
            "blds": [{"p": wing, "h": 46, "fl": 4, "roof": "green", "stairs": [[27.4, 13.2], [33.2, 18.2]], "ac": [[30, 15.2], [30.7, 15.9], [36, 21], [36.8, 21.7]]},
                     {"p": low2, "h": 14, "fl": 1, "roof": "garden", "bushes": [[22.2, 17.4, 6], [23.4, 18.2, 7]]},
                     {"p": main, "h": 46, "fl": 4, "roof": "green", "sign": "성사고등학교", "door": [[24.2, 28.3], [28.8, 23.5]],
                      "stairs": [[17.6, 22.6], [23.6, 28.4], [28.2, 22.3]],
                      "ac": [[20, 24.6], [20.7, 25.3], [25.8, 25.4]]},
                     {"p": low, "h": 15, "fl": 1, "roof": "garden", "bushes": [[18.2, 32.2, 7], [19.3, 31.2, 6], [20.5, 31.8, 7], [18.9, 33.4, 5]]},
                     {"p": hall, "h": 30, "fl": 1, "roof": "blue"}],
            "canopy": walkway}
(ROOT / "data/smooth_seongsago.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
print("\n".join(m["rows"])); print(Counter("".join(m["rows"])), "끊긴 칸", len(lost), "바깥 나무", len(deco))
