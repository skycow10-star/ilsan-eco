"""학교 한 곳을 구역 지도로 만든다(학교 울타리 안만 걸을 수 있음). 처음 만든 곳: 성사고등학교.

학교 경계(amenity=school way) 안만 들어갈 수 있고 나머지는 X. 건물·운동장(pitch)·학교 안 길은 OSM 그대로.
OSM에 학교 안 길이 거의 없어서, 정문에서 건물·운동장까지 이어지지 않는 풀밭·화단은 나무로 정리한다.

사용법: python -X utf8 tools/make_school.py real/seongsa.osm data/zone_seongsago.json 607690478 성사고등학교
아직 zones.json에는 넣지 않음(선생님 결정 전). 넣을 때:
  {"key": "seongsago", "label": "성사고등학교", "icon": "🏫", "map": "zone_seongsago.json", "homes": ["광장", "꽃밭"], "far": true}
"""
import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter, deque

from PIL import Image, ImageDraw

OSM, OUT, WAY, NAME = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
root = ET.parse(OSM).getroot()
nodes = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in root.findall("node")}
way = next(w for w in root.findall("way") if w.get("id") == WAY)
ll = [nodes[n.get("ref")] for n in way.findall("nd") if n.get("ref") in nodes]
pad = 0.0003
BBOX = (min(a for a, b in ll) - pad, min(b for a, b in ll) - pad, max(a for a, b in ll) + pad, max(b for a, b in ll) + pad)

tmp = tempfile.mktemp(suffix=".json")
subprocess.run([sys.executable, "-X", "utf8", "tools/osm_to_tilemap.py", OSM, tmp, "--cell", "4",
                "--bbox", ",".join(map(str, BBOX)), "--reed-shore", "0", "--seed", "5", "--name", NAME], check=True)
m = json.load(open(tmp, encoding="utf-8"))
W, H, g = m["w"], m["h"], m["geo"]
R = [list(r) for r in m["rows"]]


def cell(lat, lon):
    return (lon - g["w"]) * g["mx"] / g["cell"], (g["n"] - lat) * g["my"] / g["cell"]


mask = Image.new("L", (W, H), 0)
ImageDraw.Draw(mask).polygon([cell(*p) for p in ll], fill=1)
M = mask.load()


def inside(x, y):
    return 0 < x < W - 1 and 0 < y < H - 1 and M[x, y]


for y in range(H):
    for x in range(W):
        if not inside(x, y):
            R[y][x] = "X"

# 시작 = 학교 가장자리에서 가장 가까운 길(p) 또는 마당(k), 없으면 가운데 풀밭
WALK = set("gpkbl")
cand = [(x, y) for y in range(H) for x in range(W) if inside(x, y) and R[y][x] in "pk"]
cand = cand or [(x, y) for y in range(H) for x in range(W) if inside(x, y) and R[y][x] in WALK]
cx, cy = W / 2, H / 2
sx, sy = min(cand, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2)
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
m["name"] = NAME
m["source"] = "OpenStreetMap 기여자(ODbL)"
m["start"] = {"x": sx, "y": sy}
labels = []
for w in root.findall("way"):
    t = {x.get("k"): x.get("v") for x in w.findall("tag")}
    pts = [cell(*nodes[n.get("ref")]) for n in w.findall("nd") if n.get("ref") in nodes]
    if not pts:
        continue
    px, py = int(sum(p[0] for p in pts) / len(pts)), int(sum(p[1] for p in pts) / len(pts))
    if not inside(px, py):
        continue
    if t.get("leisure") in ("pitch", "track"):
        labels.append({"x": px, "y": py, "text": "운동장"})
    elif t.get("building"):
        labels.append({"x": px, "y": py, "text": t.get("name") or "학교 건물"})
m["labels"] = labels[:4]
m["waterLabels"] = []
json.dump(m, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
print(f"{W}x{H}칸, 걸을 수 있는 칸 {len(seen)}, 끊긴 칸 정리 {cut}, 시작 {sx},{sy}", Counter("".join(m["rows"])).most_common(), labels)
