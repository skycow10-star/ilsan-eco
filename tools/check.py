"""헤드리스 브라우저로 게임을 열어 오류를 확인하고 스크린샷을 찍는다."""
import sys
from playwright.sync_api import sync_playwright

url = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/shot"
errors = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    for name, vp, touch in [("desk", {"width": 1280, "height": 760}, False), ("phone", {"width": 844, "height": 390}, True)]:
        ctx = b.new_context(viewport=vp, has_touch=touch, is_mobile=touch, device_scale_factor=2 if touch else 1)
        pg = ctx.new_page()
        pg.on("console", lambda m: m.type in ("error", "warning") and errors.append(f"{name} console {m.type}: {m.text}"))
        pg.on("pageerror", lambda e: errors.append(f"{name} pageerror: {e}"))
        pg.goto(url)
        pg.wait_for_timeout(600)
        pg.screenshot(path=f"{out}_{name}_intro.png")
        pg.click("[data-close]")
        pg.wait_for_timeout(200)
        if name == "desk":
            # 연못 쪽으로 걸어가기
            pg.keyboard.down("ArrowRight"); pg.wait_for_timeout(1500); pg.keyboard.up("ArrowRight")
            pg.keyboard.down("ArrowUp"); pg.wait_for_timeout(1800); pg.keyboard.up("ArrowUp")
            pg.wait_for_timeout(300)
            pg.screenshot(path=f"{out}_{name}_walk.png")
            # 관찰데크로 순간이동해서 촬영 시험
            pg.evaluate("""() => { const g = window.__game; const s=g.save; g.player.x = 120.5*16; g.player.y = 116.5*16; }""")
            pg.wait_for_timeout(500)
            pg.screenshot(path=f"{out}_{name}_deck.png")
            info = pg.evaluate("""() => { const g = window.__game; return g.creatures().map(c => [c.sp.name, Math.round(Math.hypot(c.x-g.player.x, c.y-g.player.y)/16)]).sort((a,b)=>a[1]-b[1]).slice(0,8); }""")
            print("nearest:", info)
            pg.keyboard.press("Space")
            pg.wait_for_timeout(500)
            pg.screenshot(path=f"{out}_{name}_photo.png")
            pg.keyboard.press("Escape")
            pg.keyboard.press("b")
            pg.wait_for_timeout(300)
            pg.screenshot(path=f"{out}_{name}_dex.png")
            pg.keyboard.press("Escape")
            pg.keyboard.press("m")
            pg.wait_for_timeout(200)
            pg.click("[data-m='1']")
            pg.wait_for_timeout(300)
            pg.evaluate("""() => { const g = window.__game; g.player.x = 96*16; g.player.y = 112*16; }""")
            pg.wait_for_timeout(400)
            pg.screenshot(path=f"{out}_{name}_winter.png")
        else:
            pg.wait_for_timeout(400)
            pg.screenshot(path=f"{out}_{name}_play.png")
        ctx.close()
    b.close()
print("\n".join(errors) if errors else "no errors")
