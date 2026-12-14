"""시작 화면에서 장소 고르기: 마상근린공원을 고르면 튜토리얼(성사고)을 마친 뒤 그 구역에서 시작, 다음에 다른 탐험가로 호수공원을 고르면 습지에서 시작."""
from playwright.sync_api import sync_playwright
import os, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.environ.get("OUT", ".")
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8793", "--bind", "127.0.0.1"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(2)
errs = []
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 760}); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("http://127.0.0.1:8793/"); pg.wait_for_selector(".anis button", timeout=15000)
        print("places:", pg.eval_on_selector_all(".places button", "bs=>bs.map(b=>b.textContent.trim()+(b.classList.contains('on')?'*':''))"))
        pg.screenshot(path=OUT + "/place_pick.png")
        pg.dispatch_event(".places button:has-text('마상근린공원')", "click"); pg.click(".anis button[data-a='나비']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(800)
        zt = pg.evaluate("()=>ZONES[ZI].label"); print("tutorial at ->", zt)
        pg.evaluate("()=>{ if (tut) endTutorial(false); }"); pg.wait_for_timeout(300)
        z1 = pg.evaluate("()=>ZONES[ZI].label"); print("after tutorial ->", z1)
        tabs = pg.evaluate("()=>{ openFullMap(); const t=[...document.querySelectorAll('#modal .tabs .tab')].map(b=>b.textContent.trim()); closeModal(); return t; }"); print("full map tabs:", tabs)
        pg.evaluate("()=>openWho(false)"); pg.wait_for_timeout(300)
        pg.dispatch_event(".places button:has-text('일산호수공원')", "click"); pg.click(".anis button[data-a='산양']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(800); pg.evaluate("()=>{ if (tut) endTutorial(false); }"); pg.wait_for_timeout(300)
        z2 = pg.evaluate("()=>ZONES[ZI].label"); print("picked lake ->", z2)
        pg.evaluate("()=>{ if (tut) endTutorial(true); openWho(false); }"); pg.wait_for_timeout(300)
        pg.click(".anis button[data-a='나비']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(800)
        z3 = pg.evaluate("()=>ZONES[ZI].label"); print("1번 again (no pick) ->", z3)
        assert zt == "성사고등학교" and not any("성사고" in t for t in tabs) and z1 == "마상근린공원" and z2 == "습지" and z3 == "마상근린공원", (z1, z2, z3)
        b.close()
finally:
    srv.terminate()
print("errors:", errs or "no errors")
