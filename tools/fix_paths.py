"""막힌 길 고치기: 구역 지도에서 걸어서 못 지나가는 곳을 찾아 고친다(2026-12-07 선생님: 성사천에 길이 막혀 못 지나가는 곳).

게임은 상하좌우로만 걷기 때문에(대각선 X), OSM 선을 칸으로 바꿀 때 생기는 '모서리로만 닿은 칸'은 지나갈 수 없다.
고치는 것
1) 건너편에 안 닿는 다리: 다리(b) 한 덩어리(3칸 이상)가 한쪽 땅에만 붙어 있으면, 다리가 놓인 방향으로 다리 끝에서 물(s·W·D·r)을 6칸 안에서 곧게 이어
   반대쪽 땅에 닿게 한다(가장 짧은 것 하나).
2) 비스듬한 다리: 다리 칸끼리 모서리로만 닿아 있으면 사이의 물 칸 하나를 다리로 채워 계단처럼 이어지게.
3) 나무에서 끊긴 길: 길 끝이 나무(t)에 막히고 6칸 안에 걸을 수 있는 칸이 있으면 그 사이를 길(p)로.
4) 대각선으로만 붙은 걸을 수 있는 곳: 사이의 나무(t) 칸 하나를 풀밭(g)으로. 물·건물·바깥(X)은 바꾸지 않음.
5) 시작점과 이어지지 않는 걸을 수 있는 칸 수는 알려만 줌(지우지 않음).
(물가에서 끝나는 길에 다리를 새로 놓는 것은 해 봤더니 물가를 따라 엉뚱한 다리가 생겨서 하지 않음.)

사용법: python -X utf8 tools/fix_paths.py [구역 key ...]   (없으면 모든 구역)  →  data/<지도 파일>을 고쳐 씀
make_park.py·make_stream.py·make_school.py로 지도를 새로 만든 뒤에도 꼭 다시 돌릴 것. 두 번 돌려도 같음.
"""
import json
import sys
from collections import deque
from pathlib import Path

D = Path(__file__).resolve().parent.parent / "data"
WALK = set("gpkbl")
LAND = set("gpkl")
WATER = set("sWDr")
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def land_groups(R, W, H, cells):
    """다리 덩어리 둘레의 땅 칸을 8방향으로 이어진 묶음으로 나눔"""
    cs = set(cells)
    nb = {(a, b) for cx, cy in cells for a, b in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1))
          if 0 <= a < W and 0 <= b < H and (a, b) not in cs and R[b][a] in LAND}
    groups, left = [], set(nb)
    while left:
        s = left.pop(); g = {s}; q = [s]
        while q:
            px, py = q.pop()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    n = (px + dx, py + dy)
                    if n in left:
                        left.remove(n); g.add(n); q.append(n)
        groups.append(g)
    return groups


def fix(m):
    R = [list(r) for r in m["rows"]]
    W, H = m["w"], m["h"]
    wk = lambda x, y: 0 <= x < W and 0 <= y < H and R[y][x] in WALK
    n_ext = n_stair = n_tree = n_diag = 0
    for _ in range(3):
        # 2) 비스듬한 다리 이어 붙이기
        for y in range(H - 1):
            for x in range(W - 1):
                a, b, c, d = R[y][x], R[y][x + 1], R[y + 1][x], R[y + 1][x + 1]
                if a == "b" and d == "b" and b not in WALK and c not in WALK:
                    opts = [(x + 1, y), (x, y + 1)]
                elif b == "b" and c == "b" and a not in WALK and d not in WALK:
                    opts = [(x, y), (x + 1, y + 1)]
                else:
                    continue
                for ox, oy in opts:
                    if R[oy][ox] in WATER:
                        R[oy][ox] = "b"; n_stair += 1; break
        # 1) 건너편에 안 닿는 다리 늘이기
        seen = set()
        for y in range(H):
            for x in range(W):
                if R[y][x] != "b" or (x, y) in seen:
                    continue
                comp = [(x, y)]; seen.add((x, y)); i = 0
                while i < len(comp):
                    cx, cy = comp[i]; i += 1
                    for a, b in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if 0 <= a < W and 0 <= b < H and (a, b) not in seen and R[b][a] == "b":
                            seen.add((a, b)); comp.append((a, b))
                touches_water = any(R[b][a] in "sWD" for cx, cy in comp for a, b in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)) if 0 <= a < W and 0 <= b < H)
                gs = land_groups(R, W, H, comp)
                if not touches_water or len(gs) != 1 or len(comp) < 3:  # 한두 칸짜리 점(징검돌·물가 장식)은 그대로
                    continue
                near = gs[0]; best = None
                bw = max(a for a, _ in comp) - min(a for a, _ in comp); bh = max(b for _, b in comp) - min(b for _, b in comp)
                axis = DIRS if abs(bw - bh) <= 1 else (DIRS[:2] if bw > bh else DIRS[2:])  # 다리가 놓인 방향으로만 늘림(옆으로 삐죽 X)
                for cx, cy in comp:
                    for dx, dy in axis:
                        cells = []
                        for k in range(1, 7):
                            fx, fy = cx + dx * k, cy + dy * k
                            if not (0 < fx < W - 1 and 0 < fy < H - 1):
                                cells = None; break
                            t = R[fy][fx]
                            if t in LAND:
                                if (fx, fy) in near or any((fx + ax, fy + ay) in near for ax in (-1, 0, 1) for ay in (-1, 0, 1)):
                                    cells = None
                                break
                            if t not in WATER:
                                cells = None; break
                            cells.append((fx, fy))
                        else:
                            cells = None
                        if cells and (best is None or len(cells) < len(best)):
                            best = cells
                if best:
                    for fx, fy in best:
                        R[fy][fx] = "b"
                    n_ext += 1
        # 3) 나무에서 끊긴 길
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                if R[y][x] not in "pb":
                    continue
                nb = [(dx, dy) for dx, dy in DIRS if R[y + dy][x + dx] in "pb"]
                if len(nb) != 1:
                    continue
                dx, dy = -nb[0][0], -nb[0][1]
                cells = []
                for k in range(1, 7):
                    fx, fy = x + dx * k, y + dy * k
                    if not (0 < fx < W - 1 and 0 < fy < H - 1):
                        cells = None; break
                    t = R[fy][fx]
                    if t in WALK:
                        break
                    if t != "t":
                        cells = None; break
                    cells.append((fx, fy))
                else:
                    cells = None
                if cells:
                    for fx, fy in cells:
                        R[fy][fx] = "p"
                    n_tree += 1
        # 4) 대각선으로만 붙은 땅
        for y in range(H - 1):
            for x in range(W - 1):
                a, b, c, d = wk(x, y), wk(x + 1, y), wk(x, y + 1), wk(x + 1, y + 1)
                if a and d and not b and not c:
                    opts = [(x + 1, y), (x, y + 1)]
                elif b and c and not a and not d:
                    opts = [(x, y), (x + 1, y + 1)]
                else:
                    continue
                for ox, oy in opts:
                    if R[oy][ox] == "t":
                        R[oy][ox] = "g"; n_diag += 1; break
    m["rows"] = ["".join(r) for r in R]
    s = (m["start"]["x"], m["start"]["y"]); seen = {s}; q = deque([s])
    while q:
        x, y = q.popleft()
        for dx, dy in DIRS:
            a, b = x + dx, y + dy
            if wk(a, b) and (a, b) not in seen:
                seen.add((a, b)); q.append((a, b))
    lost = sum(1 for y in range(H) for x in range(W) if wk(x, y)) - len(seen)
    return n_ext, n_stair, n_tree, n_diag, lost


if __name__ == "__main__":
    zs = json.loads((D / "zones.json").read_text(encoding="utf-8"))
    want = set(sys.argv[1:])
    for z in zs:
        if want and z["key"] not in want:
            continue
        p = D / ("real_wetland.json" if z["key"] == "wetland" else f"zone_{z['key']}.json")  # 칸 지도 원본(그다음 tools/make_smooth.py를 다시 돌릴 것)
        m = json.loads(p.read_text(encoding="utf-8"))
        ne, ns, nt, nd, lost = fix(m)
        p.write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
        print(f"{z['key']:13} 다리 늘림 {ne:2} · 비스듬한 다리 채움 {ns:3} · 나무 사이 길 {nt:2} · 모서리 넓힘 {nd:3} · 시작점과 안 이어진 칸 {lost}")
