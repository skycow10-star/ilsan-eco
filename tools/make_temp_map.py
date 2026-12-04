"""습지 구역 임시 맵 생성기.

실제 OSM 데이터를 받기 전까지 쓰는 맵. 일산호수공원 습지 구역의 배치
(자연학습원 연못·관찰데크, 북쪽 호수, 달맞이섬과 양쪽 다리, 산책로)를 본떴다.
출력 형식은 osm_to_tilemap.py와 같다.

타일 문자
  g 풀밭   p 산책로   k 광장(포장)   b 다리·데크   l 꽃밭
  D 호수(깊은 물)   W 연못   s 얕은 물가   r 갈대·수초
  t 나무   B 건물
"""
import json
import math
import random
import sys

W, H = 64, 44
random.seed(7)
grid = [["g"] * W for _ in range(H)]


def ell(x, y, cx, cy, rx, ry):
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2


def setif(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        grid[y][x] = c


# 호수(북쪽, 깊은 물)와 달맞이섬
for y in range(H):
    for x in range(W):
        if ell(x, y, 52, 6, 20, 11) <= 1:
            grid[y][x] = "D"
        if ell(x, y, 44, 10, 4, 3) <= 1:
            grid[y][x] = "g"

# 자연학습원 연못
for y in range(H):
    for x in range(W):
        if ell(x, y, 24, 24, 12, 8) <= 1:
            grid[y][x] = "W"


def is_water(c):
    return c in "DWs"


def neighbors8(x, y):
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx or dy:
                yield x + dx, y + dy


# 얕은 물가: 땅과 맞닿은 물 타일
shallow = []
for y in range(H):
    for x in range(W):
        if grid[y][x] in "DW":
            for nx, ny in neighbors8(x, y):
                if 0 <= nx < W and 0 <= ny < H and not is_water(grid[ny][nx]):
                    shallow.append((x, y))
                    break
for x, y in shallow:
    grid[y][x] = "s"

# 갈대: 연못 서쪽·남서쪽 물가, 호수 남서쪽 물가
for y in range(H):
    for x in range(W):
        c = grid[y][x]
        if c == "s" and ell(x, y, 24, 24, 12, 8) <= 1.05 and x < 18:
            grid[y][x] = "r"
        if c == "s" and ell(x, y, 52, 6, 20, 11) <= 1.05 and 33 < x < 41 and y > 9:
            grid[y][x] = "r"
for y in range(H):
    for x in range(W):
        if grid[y][x] == "g":
            ang = math.degrees(math.atan2(y - 24, x - 24))
            near_pond = 1.0 < ell(x, y, 24, 24, 12, 8) <= 1.35
            if near_pond and (100 <= ang <= 200) and random.random() < 0.75:
                grid[y][x] = "r"
            near_lake = 1.0 < ell(x, y, 52, 6, 20, 11) <= 1.25
            if near_lake and 32 < x < 40 and random.random() < 0.6:
                grid[y][x] = "r"


def ring(cx, cy, rx, ry, width=0.11, ymin=None):
    for y in range(H):
        for x in range(W):
            v = math.sqrt(ell(x, y, cx, cy, rx, ry))
            if abs(v - 1) <= width and grid[y][x] in "gr":
                if ymin is None or y >= ymin:
                    grid[y][x] = "p"


# 산책로: 연못 둘레길, 호수 둘레길(남쪽), 입구로 가는 길
ring(24, 24, 16, 11.5, 0.07)
ring(52, 6, 23, 14, 0.07, ymin=8)


def line(x0, y0, x1, y1, c="p", w=1):
    n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    for i in range(n + 1):
        t = i / n
        x = round(x0 + (x1 - x0) * t)
        y = round(y0 + (y1 - y0) * t)
        for dx in range(w):
            for dy in range(w):
                if grid[y + dy][x + dx] in "grt":
                    setif(x + dx, y + dy, c)


line(5, 40, 12, 33, w=2)
line(37, 33, 52, 42, w=1)
line(36, 16, 37, 16)

# 광장(입구)과 꽃밭
for y in range(37, 43):
    for x in range(2, 10):
        grid[y][x] = "k"
for y in range(38, 41):
    for x in range(11, 15):
        if grid[y][x] == "g":
            grid[y][x] = "l"

# 관찰데크(연못 남쪽에서 안으로)
for y in range(27, 35):
    for x in (23, 24):
        grid[y][x] = "b"
for y in range(26, 29):
    for x in range(21, 27):
        grid[y][x] = "b"

# 달맞이섬 다리(남쪽·서쪽)와 섬 안 길
for y in range(12, 19):
    grid[y][44] = "b"
for x in range(32, 41):
    grid[10][x] = "b"
for y in range(8, 13):
    for x in range(41, 48):
        if grid[y][x] == "g" and (y == 10 or x == 44):
            grid[y][x] = "p"

# 건물(자연학습원 안내소)
for y in range(36, 38):
    for x in range(3, 6):
        grid[y][x] = "B"


def near(x, y, chars, r):
    for yy in range(y - r, y + r + 1):
        for xx in range(x - r, x + r + 1):
            if 0 <= xx < W and 0 <= yy < H and grid[yy][xx] in chars:
                return True
    return False


# 나무: 물가 버드나무, 서쪽·남동쪽 숲, 그 밖은 듬성듬성
for y in range(H):
    for x in range(W):
        if grid[y][x] != "g" or near(x, y, "pbk", 1):
            continue
        if near(x, y, "sr", 1):
            p = 0.22
        elif x < 9 or (x > 46 and y > 26) or y > 40:
            p = 0.42
        else:
            p = 0.10
        if near(x, y, "t", 0):
            p = 0
        if random.random() < p and not near(x, y, "t", 1 if p < 0.3 else 0):
            grid[y][x] = "t"

labels = [
    {"x": 6, "y": 36, "text": "습지 구역 입구"},
    {"x": 26, "y": 35, "text": "자연학습원 관찰데크"},
    {"x": 46, "y": 19, "text": "달맞이섬 가는 다리"},
    {"x": 13, "y": 31, "text": "갈대 물가"},
]
water_labels = [
    {"x": 24, "y": 21, "text": "자연학습원 연못"},
    {"x": 54, "y": 4, "text": "일산호수"},
    {"x": 44, "y": 8, "text": "달맞이섬"},
]

out = {
    "name": "일산호수공원 · 습지 구역",
    "source": "임시 맵 (실제 지도 데이터 아님)",
    "w": W,
    "h": H,
    "cell_m": 4,
    "rows": ["".join(r) for r in grid],
    "labels": labels,
    "waterLabels": water_labels,
    "start": {"x": 7, "y": 40},
}
path = sys.argv[1] if len(sys.argv) > 1 else "temp_map.json"
with open(path, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False)
print("\n".join(out["rows"]))
