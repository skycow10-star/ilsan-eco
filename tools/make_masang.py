"""마상근린공원 구역 지도를 만든다 (덕양구 주교동·성사동, 생태 수업 웹앱 '마상공원'과 같은 곳).

OSM에 공원 경계(way 813690290)·숲(way 478028300)·운동장·실제 산책로(footway·steps)가 있다.
1) osm_to_tilemap.py로 넓게 변환 → 2) 공원 경계 안만 들어갈 수 있게 하고 나머지는 X
→ 3) 공원 전체(항공사진상 숲)를 나무 반·숲 바닥 반(걸어 다니며 곤충을 찾게) → 4) 이어지지 않은 칸 정리 → 5) 표지판·시작 위치.
길은 OSM에 있는 실제 산책로를 그대로 쓴다(숲 안 길이 모자라면 OSM 길 사이를 잇는 짧은 오솔길만 더함).

사용법: python -X utf8 tools/make_masang.py real/masang.osm data/zone_masang.json
OSM 받기: https://api.openstreetmap.org/api/0.6/map?bbox=126.8290,37.6590,126.8365,37.6660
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

OSM, OUT = sys.argv[1], sys.argv[2]
BBOX = (37.6594, 126.8299, 37.6656, 126.8356)  # 남, 서, 북, 동
PARK_WAYS = {"813690290"}                      # leisure=park 마상근린공원 (relation 11180870의 바깥 경계)
WOOD_WAYS = {"478028300"}                      # 공원 북쪽 숲
random.seed(7)

tmp = tempfile.mktemp(suffix=".json")
subprocess.run([sys.executable, "-X", "utf8", "tools/osm_to_tilemap.py", OSM, tmp, "--cell", "5",
                "--bbox", ",".join(map(str, BBOX)), "--reed-shore", "0", "--seed", "7", "--name", "마상근린공원"], check=True)
m = json.load(open(tmp, encoding="utf-8"))
W, H, g = m["w"], m["h"], m["geo"]
R = [list(r) for r in m["rows"]]


def cell(lat, lon):
    return (lon - g["w"]) * g["mx"] / g["cell"], (g["n"] - lat) * g["my"] / g["cell"]


root = ET.parse(OSM).getroot()
nodes = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in root.findall("node")}
park = Image.new("L", (W, H), 0); wood = Image.new("L", (W, H), 0)
for w in root.findall("way"):
    pts = [cell(*nodes[n.get("ref")]) for n in w.findall("nd") if n.get("ref") in nodes]
    if w.get("id") in PARK_WAYS:
        ImageDraw.Draw(park).polygon(pts, fill=1)
    if w.get("id") in WOOD_WAYS:
        ImageDraw.Draw(wood).polygon(pts, fill=1)
P, F = park.load(), wood.load()


def inside(x, y):
    return 0 < x < W - 1 and 0 < y < H - 1 and P[x, y]


# 2) 공원 밖은 X
for y in range(H):
    for x in range(W):
        if not inside(x, y):
            R[y][x] = "X"

# 3) 숲: 나무 반, 숲 바닥 반(빈터는 넓게). 항공사진을 보면 OSM 숲 표시가 없는 남쪽 언덕도 숲이라
#    공원 전체를 숲으로 하되, 운동장·농구장(k) 둘레 3칸은 풀밭으로 둔다
near_k = set()
for y in range(H):
    for x in range(W):
        if R[y][x] == "k" and inside(x, y):
            for dy in range(-3, 4):
                for dx in range(-3, 4):
                    near_k.add((x + dx, y + dy))
for y in range(H):
    for x in range(W):
        if inside(x, y) and (x, y) not in near_k and R[y][x] in "gt":
            clearing = math.sin(x * 0.5) + math.cos(y * 0.42) + math.sin((x + y) * 0.23) > 1.5
            R[y][x] = "g" if clearing or random.random() > 0.55 else "t"

# 4) 시작 = 공원 남쪽 끝 산책로(운동장 옆), 이어지지 않은 칸은 나무로
WALK = set("gpkbl")
paths = [(x, y) for y in range(H) for x in range(W) if R[y][x] == "p" and inside(x, y)]
sx, sy = max(paths, key=lambda p: p[1]) if paths else (W // 2, H // 2)


def reach():
    seen = {(sx, sy)}; q = deque([(sx, sy)])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            xx, yy = x + dx, y + dy
            if 0 <= xx < W and 0 <= yy < H and (xx, yy) not in seen and R[yy][xx] in WALK:
                seen.add((xx, yy)); q.append((xx, yy))
    return seen


# 실제 산책로가 닿지 않는 숲 안쪽에는 게임용 오솔길(1칸)을 가장 가까운 길까지 낸다
def trail(a, b):
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) * 2 + 1
    for i in range(n + 1):
        t = i / n
        x = a[0] + (b[0] - a[0]) * t + math.sin(t * 6.3 + a[0]) * 1.2
        y = a[1] + (b[1] - a[1]) * t + math.cos(t * 5.1 + a[1]) * 1.2
        xi, yi = int(round(x)), int(round(y))
        if inside(xi, yi) and R[yi][xi] != "B":
            R[yi][xi] = "p"
            if inside(xi + 1, yi) and R[yi][xi + 1] != "B":
                R[yi][xi + 1] = "p"


def edge_ok(x, y):
    return all(inside(x + dx, y + dy) and R[y + dy][x + dx] != "B" for dx in (-2, 0, 2) for dy in (-2, 0, 2))


seen = reach()
trails = 0
for gy in range(4, H - 4, 9):
    for gx in range(4 + (gy // 9 % 2) * 4, W - 4, 9):
        if not edge_ok(gx, gy) or any((gx + dx, gy + dy) in seen for dx in range(-3, 4) for dy in range(-3, 4)):
            continue
        tgt = min(seen, key=lambda p: (p[0] - gx) ** 2 + (p[1] - gy) ** 2)
        trail((gx, gy), tgt); trails += 1
        seen = reach()
print("게임용 오솔길", trails)
# 길 넓히기(2026-12-07 선생님 휴대폰 확인: 비스듬한 길이 계단처럼 끊겨 보임)
# 1) 길을 dirs 쪽으로 한 칸씩 넓힘(성사는 원래 3칸이라 한쪽만, 마상은 OSM 길이 가늘어 양쪽) 2) 계단 모서리(위·옆이 모두 길인 칸)를 채워 비스듬한 길도 매끈하게
def widen_paths(R, ok, dirs=((1, 0), (-1, 0), (0, 1), (0, -1))):
    H, W = len(R), len(R[0])
    if True:
        add = [(x, y) for y in range(1, H - 1) for x in range(1, W - 1)
               if R[y][x] in "gt" and ok(x, y) and any(R[y + dy][x + dx] == "p" for dx, dy in dirs)]
        for x, y in add:
            R[y][x] = "p"
    if True:
        add = [(x, y) for y in range(1, H - 1) for x in range(1, W - 1)
               if R[y][x] in "gt" and ok(x, y) and (R[y - 1][x] == "p" or R[y + 1][x] == "p") and (R[y][x - 1] == "p" or R[y][x + 1] == "p")]
        for x, y in add:
            R[y][x] = "p"


widen_paths(R, inside)
seen = reach()
cut = 0
for y in range(H):
    for x in range(W):
        if R[y][x] in WALK and (x, y) not in seen:
            R[y][x] = "t" if inside(x, y) else "X"; cut += 1

m["rows"] = ["".join(r) for r in R]
m["name"] = "마상근린공원"
m["source"] = "OpenStreetMap 기여자(ODbL)"
m["start"] = {"x": sx, "y": sy}


def centroid(ids, tag=None):
    for w in root.findall("way"):
        t = {x.get("k"): x.get("v") for x in w.findall("tag")}
        if w.get("id") in ids or (tag and all(t.get(k) == v for k, v in tag.items())):
            pts = [cell(*nodes[n.get("ref")]) for n in w.findall("nd") if n.get("ref") in nodes]
            cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
            if inside(int(cx), int(cy)):
                yield int(cx), int(cy)


labels = []
wc = [(x, y) for y in range(H) for x in range(W) if F[x, y] and inside(x, y)]
if wc:
    labels.append({"x": int(sum(p[0] for p in wc) / len(wc)), "y": int(sum(p[1] for p in wc) / len(wc)), "text": "북쪽 숲"})
for (x, y) in centroid(set(), {"leisure": "pitch", "sport": "soccer"}):
    labels.append({"x": x, "y": y, "text": "운동장"})
for (x, y) in centroid(set(), {"leisure": "pitch", "sport": "basketball"}):
    labels.append({"x": x, "y": y, "text": "농구장"})
for (x, y) in centroid({"813690294"}):
    labels.append({"x": x, "y": y, "text": "궁도장"})
m["labels"] = labels
m["waterLabels"] = []
json.dump(m, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
print(f"{W}x{H}칸, 걸을 수 있는 칸 {len(seen)}, 끊긴 칸 정리 {cut}, 시작 {sx},{sy}", Counter("".join(m["rows"])).most_common())
