"""구역 사이를 실제로 걸어서 넘어가 보기: 이어진 구역 쌍마다 가장자리 칸 여러 곳에서 밖으로 걸어 구역이 바뀌는지, 되돌아 튕기지 않는지"""
from playwright.sync_api import sync_playwright
import os, sys, shutil, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
from check_zones import crossings, zs
GAME = os.environ.get("GAME") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "index.html"))
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
errs, fails = [], []
cr = [c for c in crossings() if c[5]]
random.seed(1); groups = {}
for c in cr: groups.setdefault((c[0], c[3]), []).append(c)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1280, "height": 760})
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("file://" + GAME); pg.wait_for_timeout(500)
    pg.click(".anis button[data-a='거북']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(300); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(400)
    for (i, j), cs in sorted(groups.items()):
        picks = [cs[0], cs[len(cs) // 2], cs[-1]]
        for (_, x, y, _, sp, _) in picks:
            m = zs[i]["m"]; W, H = m["w"], m["h"]
            d = min((x, "ArrowLeft"), (y, "ArrowUp"), (W - 1 - x, "ArrowRight"), (H - 1 - y, "ArrowDown"))[1]
            pg.evaluate(f"()=>{{const g=window.__game;g.goZone({i},null,true);}}"); pg.wait_for_timeout(300)
            pg.evaluate(f"()=>{{const g=window.__game;g.player.x=({x}+0.5)*16;g.player.y=({y}+0.5)*16;}}")
            pg.keyboard.down(d); pg.wait_for_timeout(500); pg.keyboard.up(d); pg.wait_for_timeout(1500)
            zi = pg.evaluate("()=>window.__game.zi")
            ok = zi == j
            print(f"{zs[i]['key']}({x},{y}) {d} → {zs[zi]['key']} {'OK' if ok else '✗ 기대 '+zs[j]['key']}")
            if not ok: fails.append((i, x, y, j, zi))
    b.close()
print("실패:", fails or "없음")
print(errs or "no errors")
