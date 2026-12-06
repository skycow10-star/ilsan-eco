"""시작 화면에서 장소 고르기: 마상근린공원을 고르면 그 구역에서 시작, 다음에 다른 탐험가로 호수공원을 고르면 습지에서 시작."""
from playwright.sync_api import sync_playwright
import os, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.environ.get("OUT", ".")
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8793", "--bind", "127.0.0.1"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(2)
errs = []
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 760}); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("http://127.0.0.1:8793/"); pg.wait_for_selector("#whoName", timeout=15000)
        print("places:", pg.eval_on_selector_all(".places button", "bs=>bs.map(b=>b.textContent.trim()+(b.classList.contains('on')?'*':''))"))
        pg.screenshot(path=OUT + "/place_pick.png")
        pg.click(".places button:has-text('마상근린공원')"); pg.fill("#whoName", "1번"); pg.click("#whoGo"); pg.wait_for_timeout(800)
        z1 = pg.evaluate("()=>ZONES[ZI].label"); print("picked masang ->", z1)
        pg.evaluate("()=>{ if (typeof endTutorial==='function' && tut) endTutorial(true); openWho(false); }"); pg.wait_for_timeout(300)
        pg.click(".places button:has-text('일산호수공원')"); pg.fill("#whoName", "2번"); pg.click("#whoGo"); pg.wait_for_timeout(800)
        z2 = pg.evaluate("()=>ZONES[ZI].label"); print("picked lake ->", z2)
        pg.evaluate("()=>{ if (tut) endTutorial(true); openWho(false); }"); pg.wait_for_timeout(300)
        pg.fill("#whoName", "1번"); pg.click("#whoGo"); pg.wait_for_timeout(800)
        z3 = pg.evaluate("()=>ZONES[ZI].label"); print("1번 again (no pick) ->", z3)
        assert z1 == "마상근린공원" and z2 == "습지" and z3 == "마상근린공원", (z1, z2, z3)
        b.close()
finally:
    srv.terminate()
print("errors:", errs or "no errors")
