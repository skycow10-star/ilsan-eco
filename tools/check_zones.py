"""구역 사이 이동 점검: 각 구역 가장자리의 걸을 수 있는 칸에서 넘어가는 구역·도착 칸을 게임과 같은 방식으로 계산.
python -X utf8 tools/check_zones.py"""
import json, sys
from pathlib import Path
from collections import deque, Counter
D = Path(__file__).resolve().parent.parent / "data"
WALK = set("gpkbl")
zs = json.loads((D / "zones.json").read_text(encoding="utf-8"))
for z in zs:
    z["m"] = json.loads((D / z["map"]).read_text(encoding="utf-8"))
def geo_of(m, x, y): g = m["geo"]; return g["n"] - y * g["cell"] / g["my"], g["w"] + x * g["cell"] / g["mx"]
def cell_in(m, lat, lon): g = m["geo"]; return (lon - g["w"]) * g["mx"] / g["cell"], (g["n"] - lat) * g["my"] / g["cell"]
def nearest_walk(m, tx, ty, margin=3, reach=None):
    R, W, H = m["rows"], m["w"], m["h"]; best, bd = None, 1e9
    for y in range(max(margin, int(ty) - 14), min(H - 1 - margin, int(ty) + 14) + 1):
        for x in range(max(margin, int(tx) - 14), min(W - 1 - margin, int(tx) + 14) + 1):
            if R[y][x] not in WALK or R[y][x] == "l" or (reach is not None and (x, y) not in reach): continue
            d = (x + .5 - tx) ** 2 + (y + .5 - ty) ** 2
            if d < bd: bd, best = d, (x, y)
    return best
def comp(m, s):
    R, W, H = m["rows"], m["w"], m["h"]; seen = {s}; q = deque([s])
    while q:
        x, y = q.popleft()
        for a, b in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if 0 <= a < W and 0 <= b < H and (a, b) not in seen and R[b][a] in WALK: seen.add((a, b)); q.append((a, b))
    return seen
main = {}
for i, z in enumerate(zs):
    m = z["m"]; main[i] = comp(m, (m["start"]["x"], m["start"]["y"]))
def crossings():
    """(구역 번호, x, y, 넘어갈 구역 번호, 도착 칸, 문제 없음) 목록. 시작점에서 걸어갈 수 있는 가장자리 칸만"""
    out = []
    for i, z in enumerate(zs):
        m = z["m"]; R, W, H = m["rows"], m["w"], m["h"]
        for y in range(H):
            for x in range(W):
                if R[y][x] not in WALK or (x, y) not in main[i]: continue
                tx, ty = x + .5, y + .5
                if min(tx, ty, W - tx, H - ty) >= 1.0: continue
                lat, lon = geo_of(m, tx, ty); hit = None
                for j, o in enumerate(zs):
                    if j == i: continue
                    a, b = cell_in(o["m"], lat, lon)
                    if 5 < a < o["m"]["w"] - 5 and 5 < b < o["m"]["h"] - 5: hit = j; break
                if hit is None: continue
                sp = nearest_walk(zs[hit]["m"], *cell_in(zs[hit]["m"], lat, lon), reach=main[hit])  # 게임처럼 시작점과 이어진 칸만
                out.append((i, x, y, hit, sp, sp is not None and sp in main[hit]))
    return out
if __name__ == "__main__":
    bad = 0; links = Counter()
    for i, x, y, hit, sp, ok in crossings():
        links[(zs[i]["key"], zs[hit]["key"], ok)] += 1
        if not ok: bad += 1; print(f"  ✗ {zs[i]['key']}({x},{y}) → {zs[hit]['key']} 도착 {sp}")
    print("넘어가는 길(갈 수 있는 가장자리 칸 수):")
    for (a, b, ok), n in sorted(links.items()): print(f"  {a} → {b}: {n}칸 {'OK' if ok else '문제'}")
    pairs = {(a, b) for (a, b, ok) in links if ok}
    for a, b in sorted(pairs):
        if (b, a) not in pairs: print(f"  ⚠ {a}→{b}는 되는데 {b}→{a} 길이 없음")
    print("문제 칸:", bad)
