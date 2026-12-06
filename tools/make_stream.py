"""하천 구역 지도를 만든다. 처음 만든 곳: 성사천(원당역 남동쪽 ~ 흥도동, 2026-12-07 선생님 요청).

OSM에서 성사천은 물길 '선'(waterway=stream)뿐이라 물 폭·갈대·둑길은 게임용으로 정한다.
- 물길 중심선(OSM 실제 위치)에서 거리로: 물(W) 4m 안, 얕은 물가(s) 9m 안, 갈대(r) 15m 안 군데군데
- 하천 옆 실제 길(OSM 농로·동네길, 물에서 30m 안)은 둑길(p, 2칸)로. 물길을 건너는 다리(bridge=yes)는 b
- 길이 이어지지 않는 곳은 물길 서쪽 둑을 따라 게임용 둑길을 더해 처음부터 끝까지 걸을 수 있게
- 물길에서 45m 밖은 들어갈 수 없음(X). 고속도로·큰 길·건물은 OSM 그대로 두되 걸을 수 없음

사용법: python -X utf8 tools/make_stream.py real/seongsacheon.osm data/zone_seongsacheon.json
대화천: python -X utf8 tools/make_stream.py real/daehwa.osm data/zone_daehwa.json 527176754 8:21 대화천 "대화천 둑길"
OSM 받기: https://api.openstreetmap.org/api/0.6/map?bbox=126.8455,37.6365,126.8570,37.6462
"""
import json
import math
import random
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter, deque

OSM, OUT = sys.argv[1], sys.argv[2]
STREAM_WAY, NPTS = "405794198", 25         # 성사천 물길, 위쪽(원당 쪽) 25개 점 ≈ 1.1km
NAME = "성사천"
TOP_LABEL = "원당 쪽 둑길"
if len(sys.argv) > 3:  # 다른 하천: make_stream.py osm out 물길way 점수 이름 시작표지판
    STREAM_WAY, NPTS, NAME, TOP_LABEL = sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6]  # 점 범위 "8:21"
CELL = 5.0
CORR = 45                                    # 물길에서 이 거리(m)까지 들어갈 수 있음
random.seed(11)

root = ET.parse(OSM).getroot()
nodes = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in root.findall("node")}
way = next(w for w in root.findall("way") if w.get("id") == STREAM_WAY)
line = [nodes[n.get("ref")] for n in way.findall("nd") if n.get("ref") in nodes]
a0, a1 = (int(v) for v in str(NPTS).split(":")) if ":" in str(NPTS) else (0, int(NPTS))
line = line[a0:a1]
pad = 0.0006
BBOX = (min(a for a, b in line) - pad, min(b for a, b in line) - pad * 1.25, max(a for a, b in line) + pad, max(b for a, b in line) + pad * 1.25)

tmp = tempfile.mktemp(suffix=".json")
subprocess.run([sys.executable, "-X", "utf8", "tools/osm_to_tilemap.py", OSM, tmp, "--cell", str(CELL),
                "--bbox", ",".join(map(str, BBOX)), "--reed-shore", "0", "--seed", "11", "--name", NAME], check=True)
m = json.load(open(tmp, encoding="utf-8"))
W, H, g = m["w"], m["h"], m["geo"]
R = [list(r) for r in m["rows"]]


def cell(lat, lon):
    return (lon - g["w"]) * g["mx"] / g["cell"], (g["n"] - lat) * g["my"] / g["cell"]


S = [cell(*p) for p in line]


def seg_dist(px, py, pts):
    best, bt = 1e9, None
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / (dx * dx + dy * dy or 1)))
        d = math.hypot(a[0] + t * dx - px, a[1] + t * dy - py)
        if d < best:
            # 어느 쪽 둑인지: 물길 진행 방향의 오른쪽(+)/왼쪽(-)
            side = (dx * (py - a[1]) - dy * (px - a[0]))
            best, bt = d, (i + t, side)
    return best * CELL, bt


D = [[0.0] * W for _ in range(H)]
SIDE = [[0.0] * W for _ in range(H)]
ALONG = [[0.0] * W for _ in range(H)]
for y in range(H):
    for x in range(W):
        d, (al, sd) = seg_dist(x + 0.5, y + 0.5, S)
        D[y][x], SIDE[y][x], ALONG[y][x] = d, sd, al


def inside(x, y):
    return 0 < x < W - 1 and 0 < y < H - 1 and D[y][x] <= CORR


# 1) 바깥은 X, 안쪽 OSM 건물(B)은 그대로, 숲은 나무가 많게
for y in range(H):
    for x in range(W):
        if not inside(x, y):
            R[y][x] = "X"
        elif R[y][x] in "kpl":  # 하천 밖 주차장·마당·작은 길은 풀밭으로(둑길은 아래에서 다시 그림)
            R[y][x] = "g"

# 2) 실제 길: 물에서 30m 안을 지나는 동네길·농로를 둑길로(2칸), 다리는 b
ROAD_OK = {"unclassified", "residential", "service", "track", "footway", "path", "cycleway", "living_street", "tertiary"}
bridges = []
for w in root.findall("way"):
    t = {x.get("k"): x.get("v") for x in w.findall("tag")}
    if t.get("highway") not in ROAD_OK:
        continue
    pts = [cell(*nodes[n.get("ref")]) for n in w.findall("nd") if n.get("ref") in nodes]
    if len(pts) < 2:
        continue
    if t.get("bridge") == "yes":
        bridges.append(pts)
        continue
    for a, b in zip(pts, pts[1:]):
        n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 2) + 1
        for i in range(n + 1):
            x = a[0] + (b[0] - a[0]) * i / n; y = a[1] + (b[1] - a[1]) * i / n
            for ox, oy in ((0, 0), (1, 0), (0, 1)):
                xi, yi = int(x) + ox, int(y) + oy
                if inside(xi, yi) and D[yi][xi] <= 30 and D[yi][xi] > 9 and R[yi][xi] != "B":
                    R[yi][xi] = "p"

# 3) 물길: 물(W)·얕은 물가(s)·갈대(r, 군데군데 덩어리)
for y in range(H):
    for x in range(W):
        if not inside(x, y):
            continue
        d = D[y][x]
        if d <= 4:
            R[y][x] = "W"
        elif d <= 9:
            R[y][x] = "s"
        elif d <= 15 and R[y][x] in "gt":
            clump = math.sin(ALONG[y][x] * 2.1 + (1 if SIDE[y][x] > 0 else 0) * 2) + math.sin(ALONG[y][x] * 0.7) * 0.6
            if clump > 0.1 or random.random() < 0.15:
                R[y][x] = "r"

# 4) 다리: OSM 다리를 물 위에 b로(2칸 폭)
for pts in bridges:
    for a, b in zip(pts, pts[1:]):
        n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 3) + 1
        for i in range(n + 1):
            x = a[0] + (b[0] - a[0]) * i / n; y = a[1] + (b[1] - a[1]) * i / n
            for ox, oy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                xi, yi = int(x) + ox, int(y) + oy
                if inside(xi, yi) and D[yi][xi] <= 16:
                    R[yi][xi] = "b"

# 5) 게임용 둑길: 물길 한쪽(오른쪽 둑) 19~25m 거리를 따라 처음부터 끝까지(실제 길이 없는 곳을 이어 줌)
for y in range(H):
    for x in range(W):
        if inside(x, y) and SIDE[y][x] > 0 and 19 <= D[y][x] <= 25 and R[y][x] in "gtr":
            R[y][x] = "p"
# 반대쪽 둑에는 좁은 오솔길(한 칸)
for y in range(H):
    for x in range(W):
        if inside(x, y) and SIDE[y][x] < 0 and 21 <= D[y][x] <= 24 and R[y][x] in "gtr":
            R[y][x] = "p"
# 끝과 중간에 물을 건너는 징검다리 다리(b): 물길을 4등분한 자리마다
for frac in (0.25, 0.6, 0.92):
    al = frac * (len(S) - 1)
    i = int(al); t = al - i
    a, b = S[i], S[min(i + 1, len(S) - 1)]
    cx, cy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    for k in range(-26, 27):
        for w in (0, 1):
            xi, yi = int(round(cx + nx * k * 0.2 + dx / L * w)), int(round(cy + ny * k * 0.2 + dy / L * w))
            if inside(xi, yi):
                if D[yi][xi] <= 16:
                    R[yi][xi] = "b"
                elif R[yi][xi] in "gtr" and D[yi][xi] <= 25:
                    R[yi][xi] = "p"

# 6) 둑 풀밭에 나무 조금 더(버드나무는 물가 나무라 게임이 알아서 고름)
for y in range(H):
    for x in range(W):
        if inside(x, y) and R[y][x] == "g" and D[y][x] > 28 and random.random() < 0.35:
            R[y][x] = "t"

# 7) 길 모서리 채우기 + 이어지지 않은 칸 정리
for _ in range(1):
    add = [(x, y) for y in range(1, H - 1) for x in range(1, W - 1)
           if R[y][x] in "gt" and inside(x, y) and (R[y - 1][x] == "p" or R[y + 1][x] == "p") and (R[y][x - 1] == "p" or R[y][x + 1] == "p")]
    for x, y in add:
        R[y][x] = "p"
WALK = set("gpkbl")
cand = [(x, y) for y in range(H) for x in range(W) if R[y][x] == "p" and inside(x, y)]
s0 = S[0]


def flood(st):
    seen = {st}; q = deque([st])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            xx, yy = x + dx, y + dy
            if 0 <= xx < W and 0 <= yy < H and (xx, yy) not in seen and R[yy][xx] in WALK:
                seen.add((xx, yy)); q.append((xx, yy))
    return seen


# 가장 큰 이어진 땅을 고르고, 시작 = 그 안에서 원당 쪽(물길 위쪽 끝)에 가장 가까운 둑길
seen, done = set(), set()
for c in cand:
    if c in done:
        continue
    comp = flood(c); done |= comp
    if len(comp) > len(seen):
        seen = comp
clear = lambda c: all(R[c[1] + dy][c[0] + dx] != "B" for dx in range(-4, 5) for dy in range(-4, 5) if 0 <= c[0] + dx < W and 0 <= c[1] + dy < H)
sx, sy = min((c for c in cand if c in seen and clear(c)), key=lambda p: (p[0] - s0[0]) ** 2 + (p[1] - s0[1]) ** 2)
cut = 0
for y in range(H):
    for x in range(W):
        if R[y][x] in WALK and (x, y) not in seen:
            R[y][x] = "t" if inside(x, y) else "X"; cut += 1

m["rows"] = ["".join(r) for r in R]
m["name"] = NAME
m["source"] = "OpenStreetMap 기여자(ODbL) · 물 폭·갈대·둑길 일부는 게임용"
m["start"] = {"x": sx, "y": sy}
mid = S[len(S) // 2]
m["waterLabels"] = [{"x": int(mid[0]), "y": int(mid[1]), "text": "성사천"}]
q1 = S[len(S) // 5]; q4 = S[len(S) * 4 // 5]
m["labels"] = [{"x": sx, "y": sy, "text": TOP_LABEL}, {"x": int(q4[0]) + 4, "y": int(q4[1]), "text": "갈대 물가"}]
json.dump(m, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
print(f"{W}x{H}칸, 걸을 수 있는 칸 {len(seen)}, 끊긴 칸 정리 {cut}, 시작 {sx},{sy}, 다리 {len(bridges)}", Counter("".join(m["rows"])).most_common())
