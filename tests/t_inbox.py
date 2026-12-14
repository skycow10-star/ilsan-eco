"""선생님 '모은 결과 보기' → 표로 복사: 클립보드에 탭 글(시트용)과 표(문서용)가 들어가는지"""
from playwright.sync_api import sync_playwright
import os, shutil, json, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
OUT = os.environ.get("OUT", "/tmp")
PORT = 8797
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2)
errs = []
now = int(time.time() * 1000)
inbox = [{"v": 1, "c": "abc", "l": "5학년 3반", "p": "3번", "d": now, "g": "2.a.c", "f": 2, "o": 1, "s": 95, "mi": 2},
         {"v": 1, "c": "abc", "l": "5학년 3반", "p": "1번", "d": now, "g": "b", "f": 1, "o": 0, "s": 100, "mi": 1}]
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 760}, permissions=["clipboard-read", "clipboard-write"])
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{PORT}/"); pg.wait_for_selector(".anis button", timeout=15000)
        pg.click(".anis button[data-a='너구리']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(300); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(400)
        pg.evaluate("(v)=>localStorage.setItem('ilsan-eco:inbox', v)", json.dumps(inbox))
        pg.click("#menuBtn"); pg.click(".mteach summary"); pg.click("[data-act='inbox']"); pg.wait_for_timeout(400)
        pg.click("#inCopy"); pg.wait_for_timeout(500)
        pg.screenshot(path=f"{OUT}/inbox_copy.png")
        txt = pg.evaluate("()=>navigator.clipboard.readText()")
        html = pg.evaluate("async()=>{const it=await navigator.clipboard.read();for(const i of it) if(i.types.includes('text/html')) return await (await i.getType('text/html')).text(); return ''}")
        print(txt)
        print("html table:", "<table" in html, html.count("<tr>"))
        lines = txt.split("\n")
        assert lines[0].startswith("수업\t탐험가") and len(lines) == 3 and "1번" in lines[1]
        assert html.count("<tr>") == 3
        b.close()
finally:
    srv.terminate()
print(errs or "no errors")
