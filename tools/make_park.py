"""생태 사이트(places-data) 장소를 공원 구역 지도로 만든다(2026-12-07 선생님: 생태 교육 앱 보고 장소 더 추가).

make_masang.py를 여러 공원에 쓸 수 있게 일반화한 것. 공원 경계(OSM way 여러 개를 이어 붙임) 안만 들어갈 수 있다.
kind
- wood : 산·숲 공원 → 공원 전체를 나무 반·숲 바닥 반(운동장·마당 둘레는 풀밭), 길이 닿지 않는 숲 안쪽에 게임용 오솔길
- mix  : OSM 숲 표시가 있는 곳만 숲, 나머지는 풀밭에 나무 조금
- wet  : 습지 공원 → 풀밭을 갈대·얕은 물 웅덩이로 바꾸고 길은 나무 데크(b)
- river: 하천가 공원 → 공원 경계 옆 물·갈대도 포함(물가까지 걸어가 볼 수 있게), 물가 갈대 보충
pond=True : OSM에 연못이 없을 때 넓은 풀밭 가운데에 게임용 연못을 하나 만든다(생태 사이트 설명에 연못이 있는 곳)

사용법: python -X utf8 tools/make_park.py <장소id>   (아래 PARKS 표, OSM은 real/<장소id>.osm)
OSM 받기: https://api.openstreetmap.org/api/0.6/map?bbox=<장소 경도-0.00875>,<위도-0.007>,<경도+0.00875>,<위도+0.007>
"""
import json
import math
import random
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter, deque

from PIL import Image, ImageDraw

PARKS = {
    "seongra":    dict(name="성라공원", ways=["480341995", "816366032"], kind="wood", center=(37.6501, 126.8388),
                       labels={"natural=peak": None}),
    "doraeul":    dict(name="도래울 석탄공원", ways=["550980786"], kind="mix", center=(37.6312, 126.8663)),
    "goyangpark": dict(name="고양근린공원", ways=["477219301"], kind="wood", pond=True, center=(37.7054, 126.9003)),
    "jeongbal":   dict(name="정발산공원", ways=["279478563"], kind="wood", center=(37.6597, 126.7733)),
    "angok":      dict(name="안곡습지", ways=["1017094861"], kind="wet", center=(37.6846, 126.7831)),
    "sikgol":     dict(name="식골근린공원", ways=["469423798"], kind="wood", center=(37.6708, 126.7968)),
    "seongjeo":   dict(name="성저공원", ways=["468788683"], kind="mix", center=(37.6812, 126.7553)),
    "sesol":      dict(name="세솔공원", ways=["470125458"], kind="river", center=(37.6489, 126.8871)),
}
KEY = sys.argv[1]
CFG = PARKS[KEY]
OSM, OUT = f"real/{KEY}.osm", f"data/zone_{KEY}.json"
NAME = CFG["name"]
random.seed(sum(map(ord, KEY)))
MAXHALF = 560  # 공원이 너무 크면 장소 점에서 이 거리(m) 안만

root = ET.parse(OSM).getroot()
nodes = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in root.findall("node")}
ways = {w.get("id"): w for w in root.findall("way")}


def tags(el):
    return {x.get("k"): x.get("v") for x in el.findall("tag")}


def ring(ids):
    """way 여러 개를 끝점끼리 이어 닫힌 고리들로."""
    segs = [[nodes[n.get("ref")] for n in ways[i].findall("nd") if n.get("ref") in nodes] for i in ids if i in ways]
    rings = []
    while segs:
        cur = segs.pop(0)
        changed = True
        while changed and cur[0] != cur[-1]:
            changed = False
            for s in segs:
                if s[0] == cur[-1]: cur += s[1:]
                elif s[-1] == cur[-1]: cur += s[::-1][1:]
                elif s[-1] == cur[0]: cur = s + cur[1:]
                elif s[0] == cur[0]: cur = s[::-1] + cur[1:]
                else: continue
                segs.remove(s); changed = True; break
        rings.append(cur)
    return rings


RINGS = ring(CFG["ways"])
allp = [p for r in RINGS for p in r]
la0, lo0 = CFG["center"]
dla, dlo = MAXHALF / 111000, MAXHALF / 88000
pad = 0.0004
BBOX = (max(min(a for a, b in allp) - pad, la0 - dla), max(min(b for a, b in allp) - pad, lo0 - dlo),
        min(max(a for a, b in allp) + pad, la0 + dla), min(max(b for a, b in allp) + pad, lo0 + dlo))

tmp = tempfile.mktemp(suffix=".json")
subprocess.run([sys.executable, "-X", "utf8", "tools/osm_to_tilemap.py", OSM, tmp, "--cell", "5",
                "--bbox", ",".join(map(str, BBOX)), "--reed-shore", "0.2" if CFG["kind"] in ("river", "wet") else "0",
                "--seed", "7", "--name", NAME], check=True)
m = json.load(open(tmp, encoding="utf-8"))
W, H, g = m["w"], m["h"], m["geo"]
R = [list(r) for r in m["rows"]]


def cell(lat, lon):
    return (lon - g["w"]) * g["mx"] / g["cell"], (g["n"] - lat) * g["my"] / g["cell"]


park = Image.new("L", (W, H), 0)
for r in RINGS:
    ImageDraw.Draw(park).polygon([cell(*p) for p in r], fill=1)
wood = Image.new("L", (W, H), 0)
for w in root.findall("way"):
    t = tags(w)
    if t.get("natural") == "wood" or t.get("landuse") == "forest":
        pts = [cell(*nodes[n.get("ref")]) for n in w.findall("nd") if n.get("ref") in nodes]
        if len(pts) > 2:
            ImageDraw.Draw(wood).polygon(pts, fill=1)
P, F = park.load(), wood.load()
IN = [[0 < x < W - 1 and 0 < y < H - 1 and bool(P[x, y]) for x in range(W)] for y in range(H)]
if CFG["kind"] == "river":  # 공원 옆 물·갈대(10칸 안)도 포함
    for _ in range(10):
        add = [(x, y) for y in range(1, H - 1) for x in range(1, W - 1) if not IN[y][x] and R[y][x] in "DWsr"
               and (IN[y - 1][x] or IN[y + 1][x] or IN[y][x - 1] or IN[y][x + 1])]
        for x, y in add:
            IN[y][x] = True


def inside(x, y):
    return 0 <= x < W and 0 <= y < H and IN[y][x]


for y in range(H):
    for x in range(W):
        if not inside(x, y):
            R[y][x] = "X"

kind = CFG["kind"]
# 숲·풀밭 정리
near_k = set()
for y in range(H):
    for x in range(W):
        if R[y][x] in "kB" and inside(x, y):
            for dy in range(-3, 4):
                for dx in range(-3, 4):
                    near_k.add((x + dx, y + dy))
for y in range(H):
    for x in range(W):
        if not inside(x, y) or R[y][x] not in "gt":
            continue
        clearing = math.sin(x * 0.5) + math.cos(y * 0.42) + math.sin((x + y) * 0.23) > 1.5
        if kind == "wood" and (x, y) not in near_k:
            R[y][x] = "g" if clearing or random.random() > 0.55 else "t"
        elif kind in ("mix", "river"):
            if F[x, y]:
                R[y][x] = "g" if clearing or random.random() > 0.55 else "t"
            elif R[y][x] == "g" and random.random() < 0.08:
                R[y][x] = "t"
        elif kind == "wet":  # 습지: 갈대 덤불과 얕은 물웅덩이, 가장자리는 나무
            v = math.sin(x * 0.37) + math.cos(y * 0.31) + math.sin((x - y) * 0.19)
            if F[x, y]:
                R[y][x] = "g" if random.random() > 0.5 else "t"
            elif v > 1.3:
                R[y][x] = "s"
            elif v > 0.2:
                R[y][x] = "r"

# 게임용 연못(설명에 연못이 있는데 OSM에 없을 때): 공원 안 숲 바닥·풀밭이 가장 넓게 트인 곳
if CFG.get("pond") and not any(R[y][x] in "DW" for y in range(H) for x in range(W) if inside(x, y)):
    best = None
    for y in range(6, H - 6):
        for x in range(6, W - 6):
            if all(inside(x + dx, y + dy) and R[y + dy][x + dx] in "gt" for dx in (-5, 0, 5) for dy in (-4, 0, 4)):
                sc = -((x - W / 2) ** 2 + (y - H / 2) ** 2)
                if best is None or sc > best[0]:
                    best = (sc, x, y)
    if best:
        _, px0, py0 = best
        for dy in range(-5, 6):
            for dx in range(-6, 7):
                d = (dx / 6.2) ** 2 + (dy / 4.8) ** 2 + 0.15 * math.sin(dx * 1.3 + dy)
                if d < 0.55: R[py0 + dy][px0 + dx] = "W"
                elif d < 0.85: R[py0 + dy][px0 + dx] = "s"
                elif d < 1.15 and random.random() < 0.5: R[py0 + dy][px0 + dx] = "r"
        m.setdefault("waterLabels", []).append({"x": px0, "y": py0, "text": "연못"})

WALK = set("gpkbl")
paths = [(x, y) for y in range(H) for x in range(W) if R[y][x] in "pk" and inside(x, y)]
if not paths:
    paths = [(x, y) for y in range(H) for x in range(W) if R[y][x] in WALK and inside(x, y)]


def flood(st):
    seen = {st}; q = deque([st])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            xx, yy = x + dx, y + dy
            if 0 <= xx < W and 0 <= yy < H and (xx, yy) not in seen and R[yy][xx] in WALK:
                seen.add((xx, yy)); q.append((xx, yy))
    return seen


def biggest():
    best, done = set(), set()
    for c in paths:
        if c in done or R[c[1]][c[0]] not in WALK:
            continue
        comp = flood(c); done |= comp
        if len(comp) > len(best):
            best = comp
    return best


def trail(a, b, ch="p"):
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) * 2 + 1
    for i in range(n + 1):
        t = i / n
        x = a[0] + (b[0] - a[0]) * t + math.sin(t * 6.3 + a[0]) * 1.2
        y = a[1] + (b[1] - a[1]) * t + math.cos(t * 5.1 + a[1]) * 1.2
        for xi, yi in ((int(round(x)), int(round(y))), (int(round(x)) + 1, int(round(y)))):
            if inside(xi, yi) and R[yi][xi] not in "BDW":
                R[yi][xi] = "b" if (ch == "b" or R[yi][xi] in "sr") else ch


seen = biggest()
trails = 0
for gy in range(4, H - 4, 9):
    for gx in range(4 + (gy // 9 % 2) * 4, W - 4, 9):
        if not all(inside(gx + dx, gy + dy) and R[gy + dy][gx + dx] not in "BDW" for dx in (-2, 0, 2) for dy in (-2, 0, 2)):
            continue
        if any((gx + dx, gy + dy) in seen for dx in range(-3, 4) for dy in range(-3, 4)):
            continue
        tgt = min(seen, key=lambda p: (p[0] - gx) ** 2 + (p[1] - gy) ** 2)
        trail((gx, gy), tgt, "b" if kind == "wet" else "p"); trails += 1
        seen = biggest()
# 길 넓히기(양쪽 한 칸 + 계단 모서리) — 갈대·물 위는 데크
# OSM 길이 한 칸뿐인 공원(thin=True)만 양쪽으로 한 칸 넓힘. 나머지는 계단 모서리만 채움
if CFG.get("thin"):
    dirs = ((1, 0), (-1, 0), (0, 1), (0, -1))
    add = [(x, y) for y in range(1, H - 1) for x in range(1, W - 1)
           if R[y][x] in "gt" and inside(x, y) and any(R[y + dy][x + dx] == "p" for dx, dy in dirs)]
    for x, y in add:
        R[y][x] = "p"
add = [(x, y) for y in range(1, H - 1) for x in range(1, W - 1)
       if R[y][x] in "gt" and inside(x, y) and (R[y - 1][x] in "pb" or R[y + 1][x] in "pb") and (R[y][x - 1] in "pb" or R[y][x + 1] in "pb")]
for x, y in add:
    R[y][x] = "p"

seen = biggest()
cut = 0
for y in range(H):
    for x in range(W):
        if R[y][x] in WALK and (x, y) not in seen:
            R[y][x] = "t" if inside(x, y) else "X"; cut += 1

# 시작 = 장소 점에 가장 가까운 길(건물 옆은 피함)
cx0, cy0 = cell(la0, lon0) if False else cell(la0, lo0)
clear = lambda c: all(R[c[1] + dy][c[0] + dx] != "B" for dx in range(-3, 4) for dy in range(-3, 4) if 0 <= c[0] + dx < W and 0 <= c[1] + dy < H)
cand = [c for c in seen if R[c[1]][c[0]] in "pb" and clear(c)] or list(seen)
sx, sy = min(cand, key=lambda p: (p[0] - cx0) ** 2 + (p[1] - cy0) ** 2)

m["rows"] = ["".join(r) for r in R]
m["name"] = NAME
m["source"] = "OpenStreetMap 기여자(ODbL) · 숲 안 오솔길 등 일부는 게임용"
m["start"] = {"x": sx, "y": sy}

# 표지판: 운동장·연못·산꼭대기·숲 이름 등 공원 안 이름 있는 것(최대 4개)
labels = []
for el in list(root.findall("way")) + list(root.findall("node")):
    t = tags(el)
    if el.tag == "way":
        pts = [cell(*nodes[n.get("ref")]) for n in el.findall("nd") if n.get("ref") in nodes]
    else:
        pts = [cell(float(el.get("lat")), float(el.get("lon")))]
    if not pts:
        continue
    px, py = int(sum(p[0] for p in pts) / len(pts)), int(sum(p[1] for p in pts) / len(pts))
    if not inside(px, py):
        continue
    text = None
    if t.get("natural") == "peak" and t.get("name"):
        text = t["name"] + (f" {t['ele'].split('.')[0]}m" if t.get("ele") else "")
    elif t.get("leisure") == "pitch":
        text = {"basketball": "농구장", "tennis": "테니스장", "soccer": "운동장"}.get(t.get("sport"), "운동장")
    elif t.get("natural") == "water" and t.get("name"):
        text = t["name"]
    elif t.get("leisure") == "playground":
        text = "놀이터"
    elif t.get("natural") == "wetland":
        text = t.get("name") or "습지"
    if text and all(l["text"] != text for l in labels):
        labels.append({"x": px, "y": py, "text": text})
labels = labels[:4]
labels.insert(0, {"x": sx, "y": sy, "text": NAME + " 입구"})
m["labels"] = labels
m.setdefault("waterLabels", [])
json.dump(m, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
print(f"{NAME}: {W}x{H}칸, 걸을 수 있는 칸 {len(seen)}, 오솔길 {trails}, 끊긴 칸 {cut}, 시작 {sx},{sy}",
      Counter("".join(m["rows"])).most_common(), [l["text"] for l in labels])
