"""성사체육공원 구역 지도를 만든다 (덕양구 성사동, 생태 수업 웹앱 '성사체육공원'과 같은 곳).

OSM에는 공원 경계가 테니스장 둘레만 있고, 정작 생태 관찰 장소인 동쪽 숲 언덕(natural=wood)에는 길이 없다.
그래서: 1) osm_to_tilemap.py로 넓게 변환 → 2) 공원 경계 ∪ 붙어 있는 숲 두 덩어리만 들어갈 수 있게 하고 나머지는 X
→ 3) 숲은 나무를 빽빽하게 → 4) 숲속에 게임용 숲길(고리 길 + 능선 길 + 쉼터)을 그린다(실제 등산로 위치는 아님)
→ 5) 표지판·시작 위치.

사용법: python -X utf8 tools/make_seongsa.py 성사.osm data/zone_seongsa.json
OSM 받기: https://api.openstreetmap.org/api/0.6/map?bbox=126.834,37.656,126.853,37.668
"""
import json
import math
import random
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import deque

from PIL import Image, ImageDraw

OSM, OUT = sys.argv[1], sys.argv[2]
BBOX = (37.6574, 126.8405, 37.6645, 126.8474)  # 남, 서, 북, 동
PARK_WAYS = {"607690481"}                        # leisure=park 성사체육공원 (테니스장 둘레)
WOOD_WAYS = {"488552093"}                       # 공원 바로 동쪽 숲 언덕(더 동쪽 숲은 큰길 건너라 뺌)
random.seed(41)

tmp = tempfile.mktemp(suffix=".json")
subprocess.run([sys.executable, "-X", "utf8", "tools/osm_to_tilemap.py", OSM, tmp, "--cell", "5",
                "--bbox", ",".join(map(str, BBOX)), "--reed-shore", "0", "--seed", "41", "--name", "성사체육공원"], check=True)
m = json.load(open(tmp, encoding="utf-8"))
W, H, g = m["w"], m["h"], m["geo"]
R = [list(r) for r in m["rows"]]


def cell(lat, lon):
    return (lon - g["w"]) * g["mx"] / g["cell"], (g["n"] - lat) * g["my"] / g["cell"]


root = ET.parse(OSM).getroot()
nodes = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in root.findall("node")}
park = Image.new("L", (W, H), 0); wood = Image.new("L", (W, H), 0)
for w in root.findall("way"):
    if w.get("id") in PARK_WAYS | WOOD_WAYS:
        pts = [cell(*nodes[n.get("ref")]) for n in w.findall("nd") if n.get("ref") in nodes]
        ImageDraw.Draw(park).polygon(pts, fill=1)
        if w.get("id") in WOOD_WAYS:
            ImageDraw.Draw(wood).polygon(pts, fill=1)
P, F = park.load(), wood.load()


def inside(x, y):
    return 0 <= x < W and 0 <= y < H and P[x, y]


# 2) 공원 밖은 들어갈 수 없는 숲(X). 가장자리 1칸 여유를 두고 지도 테두리도 X
for y in range(H):
    for x in range(W):
        if not inside(x, y) or x < 1 or y < 1 or x >= W - 1 or y >= H - 1:
            R[y][x] = "X"

# 3) 숲 언덕: 나무 반, 숲 바닥 반(빈터는 넓게) — 숲 바닥(g)도 걸어 다니며 찾을 수 있게
for y in range(H):
    for x in range(W):
        if F[x, y] and inside(x, y) and R[y][x] in "gt":
            clearing = math.sin(x * 0.45) + math.cos(y * 0.38) + math.sin((x - y) * 0.21) > 1.6
            R[y][x] = "g" if clearing or random.random() > 0.5 else "t"

# 4) 숲길: 숲 덩어리의 가운데·크기를 재서 고리 길 + 능선 길 + 들머리
wc = [(x, y) for y in range(H) for x in range(W) if F[x, y] and inside(x, y)]
cx = sum(p[0] for p in wc) / len(wc); cy = sum(p[1] for p in wc) / len(wc)
rx = (max(p[0] for p in wc) - min(p[0] for p in wc)) / 2; ry = (max(p[1] for p in wc) - min(p[1] for p in wc)) / 2


def paint(x, y, ch="p", r=1):
    for dy in range(-r + 1, r):
        for dx in range(-r + 1, r):
            xx, yy = int(round(x)) + dx, int(round(y)) + dy
            if inside(xx, yy) and 0 < xx < W - 1 and 0 < yy < H - 1 and R[yy][xx] not in "B":
                R[yy][xx] = ch


def line(a, b, ch="p", r=2):
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) * 2 + 1
    for i in range(n + 1):
        t = i / n
        paint(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, ch, r)


def wobble(pts, amp=1.6):
    out = []
    for i, (x, y) in enumerate(pts):
        out.append((x + math.sin(i * 0.7) * amp, y + math.cos(i * 0.55) * amp))
    return out


# 고리 길(숲 크기의 55%)
loop = wobble([(cx + rx * 0.55 * math.cos(a), cy + ry * 0.6 * math.sin(a)) for a in [i * math.pi * 2 / 48 for i in range(49)]])
loop = [p for p in loop]
for a, b in zip(loop, loop[1:]):
    line(a, b)
# 능선 길: 북서→남동으로 가로지름
ridge = wobble([(cx - rx * 0.55 + i * rx * 1.0 / 24, cy - ry * 0.8 + i * ry * 1.72 / 24) for i in range(25)], 2.2)
for a, b in zip(ridge, ridge[1:]):
    line(a, b)

# 들머리: 테니스장 쪽 길(p·k)에서 가장 가까운 고리 길 점까지
court = [(x, y) for y in range(H) for x in range(W) if R[y][x] in "pk" and inside(x, y) and not F[x, y]]
best = None
for (x, y) in court:
    for (lx, ly) in loop:
        d = (x - lx) ** 2 + (y - ly) ** 2
        if best is None or d < best[0]:
            best = (d, (x, y), (lx, ly))
if best:
    line(best[1], best[2])
# 쉼터 두 곳(넓은 마당) + 전망 쉼터
rests = [loop[12], loop[30], ridge[22]]
for (x, y) in rests:
    for dy in range(-2, 3):
        for dx in range(-3, 4):
            if inside(int(x) + dx, int(y) + dy) and 0 < int(x) + dx < W - 1 and 0 < int(y) + dy < H - 1:
                R[int(y) + dy][int(x) + dx] = "k"

# 길 옆 나무 한 칸 비우기(걸을 때 덜 답답하게)는 하지 않음: 숲길 느낌을 살림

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


widen_paths(R, inside, ((1, 0), (0, 1)))

# 5) 이어지지 않은 걸을 수 있는 칸은 나무로(갇히는 곳 없게). 시작 = 들머리
WALK = set("gpkbl")
sx, sy = (int(best[1][0]), int(best[1][1])) if best else (int(cx), int(cy))
seen = {(sx, sy)}; q = deque([(sx, sy)])
while q:
    x, y = q.popleft()
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        xx, yy = x + dx, y + dy
        if 0 <= xx < W and 0 <= yy < H and (xx, yy) not in seen and R[yy][xx] in WALK:
            seen.add((xx, yy)); q.append((xx, yy))
cut = 0
for y in range(H):
    for x in range(W):
        if R[y][x] in WALK and (x, y) not in seen:
            R[y][x] = "t" if inside(x, y) else "X"; cut += 1

m["rows"] = ["".join(r) for r in R]
m["name"] = "성사체육공원"
m["source"] = "OpenStreetMap 기여자(ODbL) · 숲길은 게임용으로 그림"
m["start"] = {"x": sx, "y": sy}


def lab(x, y, text):
    return {"x": int(x), "y": int(y), "text": text}


tennis = min(court, key=lambda p: (p[0] - sx) ** 2 + (p[1] - sy) ** 2) if court else (sx, sy)
m["labels"] = [lab(cx, cy - ry * 0.85, "참나무 숲"), lab(*rests[0], "쉼터"), lab(*rests[1], "쉼터"), lab(*rests[2], "능선 쉼터")]
pk = [(x, y) for y in range(H) for x in range(W) if R[y][x] == "k" and not F[x, y] and inside(x, y)]
if pk:
    m["labels"].append(lab(sum(p[0] for p in pk) / len(pk), sum(p[1] for p in pk) / len(pk), "테니스장"))
m["waterLabels"] = []
json.dump(m, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
from collections import Counter
print(f"{W}x{H}칸, 걸을 수 있는 칸 {len(seen)}, 끊긴 칸 정리 {cut}, 시작 {sx},{sy}", Counter("".join(m["rows"])).most_common())
