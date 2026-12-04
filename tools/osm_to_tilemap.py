"""OpenStreetMap(.osm) 파일을 게임 타일맵 JSON으로 바꾼다.

openstreetmap.org → 내보내기(Export)로 받은 map.osm 파일을 넣으면
물·갈대·숲·풀밭·산책로·다리·건물을 칸(기본 4m)마다 하나의 타일로 바꾼다.

사용법
  python3 tools/osm_to_tilemap.py map.osm data/real_map.json \
      [--cell 4] [--bbox 남,서,북,동] [--name "일산호수공원 · 습지 구역"] [--start 위도,경도]

타일 문자(make_temp_map.py와 같음)
  g 풀밭  p 산책로  k 광장  b 다리·데크  l 꽃밭  D 호수  W 연못  s 얕은 물가
  r 갈대·습지  t 나무  B 건물
"""
import argparse
import json
import math
import random
import sys
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw

# 그리는 순서(뒤에 그린 것이 위에 덮인다)와 내부 코드
CODE = {"g": 1, "F": 2, "l": 3, "k": 4, "W": 5, "r": 6, "G": 7, "B": 8, "p": 9, "b": 10, "t": 11}
CHAR = {v: k for k, v in CODE.items()}
CHAR[0] = "g"


def classify_area(tags):
    """닫힌 영역(way/relation)의 태그를 타일 코드로."""
    t = tags.get
    if t("place") in ("island", "islet"):
        return "G"
    if t("building"):
        return "B"
    if t("natural") == "water" or t("water") or t("waterway") == "riverbank" or t("landuse") in ("reservoir", "basin"):
        return "W"
    if t("natural") == "wetland" or t("wetland"):
        return "r"
    if t("natural") in ("wood", "scrub") or t("landuse") == "forest":
        return "F"
    if t("place") in ("island", "islet"):
        return "G"
    if t("leisure") == "garden" or t("landuse") in ("flowerbed",) or t("garden:type"):
        return "l"
    if (t("highway") == "pedestrian" and t("area") == "yes") or t("place") == "square" or t("amenity") in ("parking",) \
            or t("leisure") in ("pitch", "playground", "track") or (t("area") == "yes" and t("surface") in ("paving_stones", "concrete", "asphalt")):
        return "k"
    if t("landuse") in ("grass", "meadow", "recreation_ground", "village_green") or t("leisure") in ("park",) or t("natural") == "grassland":
        return "g"
    return None


PATH_HW = {"footway", "path", "cycleway", "pedestrian", "track", "steps", "service", "living_street", "bridleway"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("osm")
    ap.add_argument("out")
    ap.add_argument("--cell", type=float, default=4.0, help="한 칸의 크기(m)")
    ap.add_argument("--bbox", help="남,서,북,동 (위도·경도). 없으면 파일의 범위")
    ap.add_argument("--name", default="일산호수공원 · 습지 구역")
    ap.add_argument("--start", help="시작 위치 위도,경도")
    ap.add_argument("--lake-area", type=float, default=60000, help="이 넓이(㎡) 이상인 물은 호수(D)")
    ap.add_argument("--tree-density", type=float, default=0.04, help="숲이 아닌 풀밭에 흩어 심을 나무 비율")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--park", help="이 이름의 공원 밖은 들어갈 수 없는 숲(X)으로 막는다")
    ap.add_argument("--shore-water", type=int, default=4, help="물가에서 이 칸 수 안의 호수는 잔잔한 물(W)로")
    ap.add_argument("--reed-shore", type=float, default=0.3, help="물가 중 갈대로 덮을 비율(지도에 습지 정보가 적을 때 보충)")
    a = ap.parse_args()
    random.seed(a.seed)

    root = ET.parse(a.osm).getroot()
    nodes, ways, rels = {}, {}, []
    node_tags = []
    for el in root:
        if el.tag == "node":
            nodes[el.get("id")] = (float(el.get("lat")), float(el.get("lon")))
            tags = {t.get("k"): t.get("v") for t in el.findall("tag")}
            if tags:
                node_tags.append((el.get("id"), tags))
        elif el.tag == "way":
            ways[el.get("id")] = ([n.get("ref") for n in el.findall("nd")], {t.get("k"): t.get("v") for t in el.findall("tag")})
        elif el.tag == "relation":
            rels.append(([(m.get("type"), m.get("ref"), m.get("role")) for m in el.findall("member")], {t.get("k"): t.get("v") for t in el.findall("tag")}))

    if a.bbox:
        s, w, n, e = map(float, a.bbox.split(","))
    else:
        b = root.find("bounds")
        if b is not None:
            s, w, n, e = (float(b.get(k)) for k in ("minlat", "minlon", "maxlat", "maxlon"))
        else:
            lats = [p[0] for p in nodes.values()]; lons = [p[1] for p in nodes.values()]
            s, w, n, e = min(lats), min(lons), max(lats), max(lons)
    lat0 = (s + n) / 2
    mx = 111320 * math.cos(math.radians(lat0)); my = 110540
    W = int(math.ceil((e - w) * mx / a.cell)); H = int(math.ceil((n - s) * my / a.cell))
    if W * H > 200 * 200:
        print(f"경고: 맵이 큽니다 ({W}x{H}칸). --bbox로 범위를 줄이거나 --cell을 키우세요.", file=sys.stderr)

    def xy(nid):
        lat, lon = nodes[nid]
        return ((lon - w) * mx / a.cell, (n - lat) * my / a.cell)

    def ring_area_m2(pts):
        ar = 0
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            ar += x1 * y2 - x2 * y1
        return abs(ar) / 2 * a.cell * a.cell

    def join_rings(way_ids):
        """여러 way를 끝점끼리 이어 닫힌 고리로."""
        segs = [list(ways[i][0]) for i in way_ids if i in ways and all(r in nodes for r in ways[i][0])]
        rings = []
        while segs:
            cur = segs.pop(0)
            changed = True
            while cur[0] != cur[-1] and changed:
                changed = False
                for k, sg in enumerate(segs):
                    if sg[0] == cur[-1]: cur += sg[1:]
                    elif sg[-1] == cur[-1]: cur += sg[::-1][1:]
                    elif sg[-1] == cur[0]: cur = sg[:-1] + cur
                    elif sg[0] == cur[0]: cur = sg[::-1][:-1] + cur
                    else: continue
                    segs.pop(k); changed = True; break
            if len(cur) >= 4:
                rings.append(cur)
        return rings

    # 영역 모으기: (코드, 바깥 고리들, 안쪽 고리들, 이름)
    areas = []
    for nds, tags in ways.values():
        if len(nds) >= 4 and nds[0] == nds[-1] and all(r in nodes for r in nds):
            c = classify_area(tags)
            if c:
                areas.append((c, [nds], [], tags.get("name")))
                if c == "G" and (tags.get("landuse") == "forest" or tags.get("natural") in ("wood", "scrub")):
                    areas.append(("F", [nds], [], None))
    for members, tags in rels:
        if tags.get("type") != "multipolygon":
            continue
        c = classify_area(tags)
        if not c:
            continue
        outer = join_rings([r for t, r, role in members if t == "way" and role in ("outer", "")])
        inner = join_rings([r for t, r, role in members if t == "way" and role == "inner"])
        if outer:
            areas.append((c, outer, inner, tags.get("name")))

    # 그리기 순서대로 정렬
    areas.sort(key=lambda x: (CODE[x[0]] if not (x[0] == "F" and x[3] is None and any(a[0] == "G" and a[1] == x[1] for a in areas)) else 7.5))
    img = Image.new("L", (W, H), CODE["g"]); dr = ImageDraw.Draw(img)
    water_labels, labels = [], []
    for c, outer, inner, name in areas:
        code = c
        pts_outer = [[xy(r) for r in ring] for ring in outer]
        if c == "W" and sum(ring_area_m2(p) for p in pts_outer) >= a.lake_area:
            code = "D"
        val = CODE.get(code, CODE["W"])
        if code == "D":
            val = 12
        for p in pts_outer:
            dr.polygon(p, fill=val)
        for ring in inner:
            dr.polygon([xy(r) for r in ring], fill=CODE["g"])
        if name and c != "g":
            p = max(pts_outer, key=len)
            cx = sum(x for x, _ in p) / len(p); cy = sum(y for _, y in p) / len(p)
            (water_labels if c in ("W",) or code == "D" or c == "G" else labels).append({"x": int(cx), "y": int(cy), "text": name})

    # 길(선)
    for nds, tags in ways.values():
        hw = tags.get("highway")
        if hw not in PATH_HW or not all(r in nodes for r in nds):
            continue
        if tags.get("area") == "yes":
            continue
        pts = [xy(r) for r in nds]
        wide = 2 if hw in ("cycleway", "pedestrian", "service") else 1
        is_bridge = tags.get("bridge") in ("yes", "boardwalk") or tags.get("man_made") == "bridge"
        dr.line(pts, fill=CODE["b"] if is_bridge else CODE["p"], width=wide)
    # 나무 점
    tree_pts = []
    for nid, tags in node_tags:
        if tags.get("natural") == "tree":
            tree_pts.append(xy(nid))

    park_mask = None
    if a.park:
        pm = Image.new("L", (W, H), 0); pd = ImageDraw.Draw(pm)
        for nds, tags in ways.values():
            if tags.get("name") == a.park and tags.get("leisure") == "park" and all(r in nodes for r in nds):
                pd.polygon([xy(r) for r in nds], fill=1)
        park_mask = np.array(pm)
        if park_mask.sum() == 0:
            print("경고: 공원 경계를 찾지 못했습니다:", a.park, file=sys.stderr); park_mask = None
    arr = np.array(img, dtype=np.int16)
    out = [["g"] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            v = int(arr[y, x])
            out[y][x] = "D" if v == 12 else CHAR.get(v, "g")
            if out[y][x] == "G":
                out[y][x] = "g"
    # 물 위를 지나는 길은 다리로
    for y in range(H):
        for x in range(W):
            if out[y][x] == "p":
                v = int(arr[y, x])
                # 길을 그리기 전 값을 알 수 없으므로 이웃으로 판단
                wet = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                          if 0 <= x + dx < W and 0 <= y + dy < H and out[y + dy][x + dx] in "DWr")
                if wet >= 2:
                    out[y][x] = "b"

    def inb(x, y):
        return 0 <= x < W and 0 <= y < H

    # 대각선으로만 이어진 길은 걸을 수 없으니 한 칸을 더 채워 이어 준다
    walk_set = "pkb"
    for y in range(H - 1):
        for x in range(W - 1):
            a1, b1, c1, d1 = out[y][x], out[y][x + 1], out[y + 1][x], out[y + 1][x + 1]
            for (p1, p2, o1, o2) in ((a1, d1, (x + 1, y), (x, y + 1)), (b1, c1, (x, y), (x + 1, y + 1))):
                if p1 in walk_set and p2 in walk_set and out[o1[1]][o1[0]] not in walk_set and out[o2[1]][o2[0]] not in walk_set:
                    fx, fy = o1 if out[o1[1]][o1[0]] not in "DW" else o2
                    out[fy][fx] = "b" if out[fy][fx] in "DWr" else "p"

    def near(x, y, chars, r):
        return any(inb(xx, yy) and out[yy][xx] in chars for yy in range(y - r, y + r + 1) for xx in range(x - r, x + r + 1))

    # 얕은 물가
    shallow = []
    for y in range(H):
        for x in range(W):
            if out[y][x] in "DW":
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        if inb(x + dx, y + dy) and out[y + dy][x + dx] not in "DWs":
                            shallow.append((x, y)); break
                    else:
                        continue
                    break
    for x, y in shallow:
        out[y][x] = "s"

    # 물가에서 가까운 호수 물은 잔잔한 물(W)로: 연못 생물이 살 자리
    from collections import deque
    dist = [[99] * W for _ in range(H)]
    q = deque()
    for y in range(H):
        for x in range(W):
            if out[y][x] == "s":
                dist[y][x] = 0; q.append((x, y))
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if inb(nx, ny) and out[ny][nx] in "DW" and dist[ny][nx] > dist[y][x] + 1:
                dist[ny][nx] = dist[y][x] + 1; q.append((nx, ny))
    for y in range(H):
        for x in range(W):
            if out[y][x] == "D" and dist[y][x] <= a.shore_water:
                out[y][x] = "W"

    # 갈대 보충: 물가를 따라 덩어리지게(지도에 습지 정보가 부족한 경우)
    if a.reed_shore > 0:
        def noise(x, y):
            v = 0
            for sc, wt in ((9, 0.6), (4, 0.4)):
                gx, gy = x / sc, y / sc
                x0, y0 = int(gx), int(gy)
                fx, fy = gx - x0, gy - y0
                h = lambda i, j: random.Random(i * 92821 + j * 68917 + a.seed).random()
                top = h(x0, y0) * (1 - fx) + h(x0 + 1, y0) * fx
                bot = h(x0, y0 + 1) * (1 - fx) + h(x0 + 1, y0 + 1) * fx
                v += wt * (top * (1 - fy) + bot * fy)
            return v
        cut = sorted(noise(x, y) for x, y in shallow)[int(len(shallow) * (1 - a.reed_shore))] if shallow else 1
        for x, y in shallow:
            if out[y][x] == "s" and noise(x, y) >= cut and not near(x, y, "pbk", 0):
                out[y][x] = "r"

    # 숲(F) → 듬성듬성한 나무, 풀밭에는 조금
    for y in range(H):
        for x in range(W):
            c = out[y][x]
            if c == "F":
                out[y][x] = "g"
                if random.random() < 0.45 and not near(x, y, "t", 0) and not near(x, y, "pbk", 0):
                    out[y][x] = "t"
            elif c == "g" and random.random() < a.tree_density and not near(x, y, "pbkt", 1):
                out[y][x] = "t"
    for tx, ty in tree_pts:
        x, y = int(tx), int(ty)
        if inb(x, y) and out[y][x] == "g":
            out[y][x] = "t"

    if park_mask is not None:
        for y in range(H):
            for x in range(W):
                if not park_mask[y, x]:
                    out[y][x] = "X"

    # 시작 위치: 지정한 곳이나 가운데에서 가장 가까운 산책로
    if a.start:
        la, lo = map(float, a.start.split(","))
        sx, sy = (lo - w) * mx / a.cell, (n - la) * my / a.cell
    else:
        sx, sy = W / 2, H / 2
    walk = [(x, y) for y in range(H) for x in range(W) if out[y][x] in "pk"] or [(x, y) for y in range(H) for x in range(W) if out[y][x] == "g"]
    start = min(walk, key=lambda p: (p[0] - sx) ** 2 + (p[1] - sy) ** 2)

    # 표지판은 가장 가까운 걸을 수 있는 칸 옆 풀밭에
    def to_land(l):
        if park_mask is not None and not (0 <= l["x"] < W and 0 <= l["y"] < H and park_mask[l["y"], l["x"]]):
            return None
        best = min(((x, y) for y in range(H) for x in range(W) if out[y][x] == "g" and near(x, y, "p", 1)),
                   key=lambda p: (p[0] - l["x"]) ** 2 + (p[1] - l["y"]) ** 2, default=None)
        if best:
            l = dict(l, x=best[0], y=best[1])
        return l
    inside = lambda l: 0 <= l["x"] < W and 0 <= l["y"] < H
    labels = [l for l in (to_land(l) for l in labels if inside(l)) if l][:12]
    water_labels = [l for l in water_labels if inside(l)]

    res = {
        "name": a.name,
        "source": "© OpenStreetMap 기여자 (ODbL) 데이터를 게임용 타일로 바꾼 지도",
        "w": W, "h": H, "cell_m": a.cell,
        "rows": ["".join(r) for r in out],
        "labels": labels,
        "waterLabels": water_labels[:8],
        "start": {"x": start[0], "y": start[1]},
        "geo": {"s": s, "w": w, "n": n, "e": e, "cell": a.cell, "mx": mx, "my": my},
    }
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False)
    counts = {}
    for r in out:
        for ch in r:
            counts[ch] = counts.get(ch, 0) + 1
    print(f"{W}x{H}칸 ({a.cell}m), 타일 수:", dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
