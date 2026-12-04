"""변환된 구역 지도를 게임용으로 다듬는다(나무·꽃밭 보충, 표지판, 시작 위치).

사용법: python3 tools/zone_post.py 구역.json 설정.json
설정 예: {"trees": 0.22, "flowers": [[37.6538, 126.7687, 140, 0.35]],
          "labels": [["고양꽃전시관", 37.6539, 126.7688]], "start": [37.652, 126.766], "seed": 5}
- trees: 물가에서 먼 풀밭에 나무를 심는 비율
- flowers: [위도, 경도, 반지름(m), 비율] 그 둘레 풀밭을 꽃밭(l)으로(게임용 보충)
"""
import json
import math
import random
import sys

m = json.load(open(sys.argv[1], encoding="utf-8"))
cfg = json.load(open(sys.argv[2], encoding="utf-8"))
random.seed(cfg.get("seed", 5))
R = [list(r) for r in m["rows"]]
W, H, g = m["w"], m["h"], m["geo"]


def to_cell(lat, lon):
    return int((lon - g["w"]) * g["mx"] / g["cell"]), int((g["n"] - lat) * g["my"] / g["cell"])


def near(x, y, ch, r):
    return any(0 <= x + dx < W and 0 <= y + dy < H and R[y + dy][x + dx] in ch for dx in range(-r, r + 1) for dy in range(-r, r + 1))


# 꽃밭: 지점 둘레 풀밭을 덩어리지게
for lat, lon, rad_m, ratio in cfg.get("flowers", []):
    cx, cy = to_cell(lat, lon); rc = rad_m / g["cell"]
    for y in range(H):
        for x in range(W):
            if R[y][x] != "g" or math.hypot(x - cx, y - cy) > rc or near(x, y, "DWsr", 1):
                continue
            # 산책로 옆 2~3칸 띠 모양 + 덩어리
            band = near(x, y, "pk", 2) and not near(x, y, "pk", 0)
            blob = (math.sin(x * 0.9) + math.cos(y * 0.7) + math.sin((x + y) * 0.35)) > 1.2
            if (band and random.random() < ratio) or (blob and random.random() < ratio * 0.8):
                R[y][x] = "l"

# 나무 보충
st = cfg.get("start")
scx, scy = to_cell(*st) if st else (-99, -99)
for y in range(H):
    for x in range(W):
        if R[y][x] != "g" or near(x, y, "pbklB", 1) or abs(x - scx) < 3 and abs(y - scy) < 3:
            continue
        p = cfg.get("trees", 0.2) * (0.35 if near(x, y, "DWsr", 2) else 1.0) * (0.7 if near(x, y, "t", 1) else 1.0)
        if random.random() < p:
            R[y][x] = "t"

m["rows"] = ["".join(r) for r in R]


def land_spot(cx, cy):
    best = None; bd = 1e9
    for y in range(H):
        for x in range(W):
            if R[y][x] == "g" and near(x, y, "pk", 1):
                d = (x - cx) ** 2 + (y - cy) ** 2
                if d < bd:
                    bd, best = d, (x, y)
    return best


labels = []
for name, lat, lon in cfg.get("labels", []):
    s = land_spot(*to_cell(lat, lon))
    if s:
        labels.append({"x": s[0], "y": s[1], "text": name})
m["labels"] = labels
if st:
    cx, cy = to_cell(*st)
    cand = [(x, y) for y in range(H) for x in range(W) if R[y][x] in "pk"]
    sx, sy = min(cand, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2)
    m["start"] = {"x": sx, "y": sy}
if "name" in cfg:
    m["name"] = cfg["name"]
json.dump(m, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False)
cnt = {}
for r in m["rows"]:
    for ch in r:
        cnt[ch] = cnt.get(ch, 0) + 1
print(sys.argv[1], m["w"], m["h"], "t", cnt.get("t"), "l", cnt.get("l"), "k", cnt.get("k"), "labels", [l["text"] for l in labels], "start", m["start"])
