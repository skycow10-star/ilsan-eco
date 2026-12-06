"""호수공원 구역 지도에서 큰 길만 넓힌다(2026-12-07 선생님: 큰 길과 좁은 길 넓이가 똑같아 보임).

지도를 처음부터 다시 만들지 않고(습지 지도는 다시 만들기 어려움) 지금 지도 JSON 위에 덧칠한다.
- 큰 길 = OSM highway가 cycleway·pedestrian·service·track 이거나 width 3m 이상 → 4칸(약 20m) 굵기로 풀밭·나무·화단(g t l) 칸을 길(p)로
- 좁은 길(footway·path)은 그대로 1~2칸. 다만 비스듬한 길의 계단 모서리만 채워 끊겨 보이지 않게
- 물(D W s)·갈대(r)·건물(B)·다리(b)·광장(k)·공원 밖(X)은 건드리지 않음
같은 지도에 여러 번 돌려도 결과가 같다(이미 길인 칸은 그대로).

사용법: python -X utf8 tools/widen_lake.py real/map.osm data/real_wetland.json data/zone_plaza.json data/zone_flower.json data/zone_forest.json
"""
import json
import sys
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw

MAIN_HW = {"cycleway", "pedestrian", "service", "track"}
MAIN_W = 4

osm = sys.argv[1]
root = ET.parse(osm).getroot()
nodes = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in root.findall("node")}
main_ways = []
for w in root.findall("way"):
    t = {x.get("k"): x.get("v") for x in w.findall("tag")}
    hw = t.get("highway")
    if not hw or t.get("area") == "yes":
        continue
    try:
        width = float(t.get("width", "0").replace("m", ""))
    except ValueError:
        width = 0
    if hw in MAIN_HW or (hw in ("footway", "path") and width >= 3):
        pts = [nodes[n.get("ref")] for n in w.findall("nd") if n.get("ref") in nodes]
        if len(pts) > 1:
            main_ways.append(pts)

for path in sys.argv[2:]:
    m = json.load(open(path, encoding="utf-8"))
    W, H, g = m["w"], m["h"], m["geo"]
    R = [list(r) for r in m["rows"]]

    def cell(lat, lon):
        return (lon - g["w"]) * g["mx"] / g["cell"], (g["n"] - lat) * g["my"] / g["cell"]

    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    for pts in main_ways:
        xy = [cell(*p) for p in pts]
        if all(x < -5 or x > W + 5 for x, _ in xy) or all(y < -5 or y > H + 5 for _, y in xy):
            continue
        d.line(xy, fill=1, width=MAIN_W, joint="curve")
        for x, y in xy:  # 꺾이는 곳을 둥글게
            d.ellipse((x - MAIN_W / 2, y - MAIN_W / 2, x + MAIN_W / 2, y + MAIN_W / 2), fill=1)
    M = mask.load()
    wide = 0
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if M[x, y] and R[y][x] in "gtl":
                R[y][x] = "p"; wide += 1
    corner = 0
    add = [(x, y) for y in range(1, H - 1) for x in range(1, W - 1)
           if R[y][x] in "gt" and (R[y - 1][x] == "p" or R[y + 1][x] == "p") and (R[y][x - 1] == "p" or R[y][x + 1] == "p")]
    for x, y in add:
        R[y][x] = "p"; corner += 1
    m["rows"] = ["".join(r) for r in R]
    json.dump(m, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    print(path, "큰 길로 바뀐 칸", wide, "모서리 채움", corner)
