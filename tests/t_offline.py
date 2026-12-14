"""인터넷 없이 쓰기: 작은 웹서버로 열기 → 메뉴에서 모두 받아 두기 → 인터넷 끊고 새로 고침 → 게임·스티커·사진이 나오는지"""
from playwright.sync_api import sync_playwright
import os, shutil, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
OUT = os.environ.get("OUT", "/tmp")
PORT = 8799
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
errs = []
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 760})
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{PORT}/"); pg.wait_for_timeout(1500)
        pg.click(".anis button[data-a='개구리']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(300); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(400)
        pg.click("#menuBtn"); pg.click(".mteach summary"); pg.click("[data-act='offline']"); pg.wait_for_timeout(800)
        print("before:", pg.inner_text("#modalBox").replace("\n", " | ")[:200])
        pg.click("#offGo")
        pg.wait_for_function("()=>/준비 끝|못 받았|못했|덜 됐/.test(document.querySelector('#offMsg').textContent)", timeout=120000)
        print("after:", pg.inner_text("#offMsg"), "/", pg.inner_text("#offN"))
        pg.screenshot(path=f"{OUT}/off_done.png")
        assert "준비 끝" in pg.inner_text("#offMsg")
        ctx.set_offline(True)
        pg.reload(); pg.wait_for_timeout(2500)
        print("offline hud:", pg.inner_text("#hud").replace("\n", " | ")[:120])
        pg.evaluate("()=>window.__game.openDex()"); pg.wait_for_timeout(1500)
        st = pg.evaluate("()=>{const im=[...document.querySelectorAll('img.stk')].slice(0,12);return [im.length, im.filter(i=>i.complete&&i.naturalWidth>0).length]}")
        print("stickers loaded offline:", st)
        ok_photo = pg.evaluate("()=>new Promise(r=>{const i=new Image();i.onload=()=>r(i.naturalWidth);i.onerror=()=>r(0);i.src='photos/1.jpg'})")
        print("photo offline width:", ok_photo)
        pg.screenshot(path=f"{OUT}/off_dex.png")
        assert st[1] == st[0] and st[0] > 0 and ok_photo > 0
        b.close()
finally:
    srv.terminate()
print(errs or "no errors")
