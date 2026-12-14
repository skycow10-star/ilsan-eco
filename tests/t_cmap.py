"""우리 반 지도: #map=ID.열쇠로 열기 → 선생님 메뉴 버튼 생김·주소에서 열쇠 지움 → (가짜 시트) 핀 목록 → 구역별 핀·이름표·생물 목록 → 핀 누르면 작은 사진 → 이름표로 거르기 → 열쇠 틀리면 안내"""
from playwright.sync_api import sync_playwright
import os, shutil, subprocess, sys, time, json, base64, io
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
OUT = os.environ.get("OUT", "/tmp"); PORT = 8792
SID = "AKfycbTEST_abcdefghijklmnopqrstuvwxyz0123456789"; KEY = "0123456789abcdef0123456789abcdef"
from PIL import Image
b = io.BytesIO(); Image.new("RGB", (160, 120), (200, 80, 60)).save(b, "JPEG"); THUMB = "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2)
errs, calls, state = [], [], {"pins": []}
def route(r):
    d = json.loads(r.request.post_data); calls.append(d)
    body = {"ok": True, "pins": state["pins"]} if d.get("key") == KEY else {"ok": False, "err": "key"}
    r.fulfill(status=200, content_type="application/json", body=json.dumps(body), headers={"Access-Control-Allow-Origin": "*"})
try:
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        ctx = br.new_context(viewport={"width": 390, "height": 760})
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.route("https://script.google.com/**", route)
        pg.goto(f"http://127.0.0.1:{PORT}/"); pg.wait_for_selector(".anis button", timeout=15000)
        # 습지 구역 길 위 좌표 세 곳으로 가짜 핀 만들기
        pts = pg.evaluate("""()=>{const z=ZONES[0].map,g=z.geo,o=[];for(let y=8;y<z.h-8&&o.length<3;y+=9)for(let x=8;x<z.w-8;x++){if(z.rows[y][x]==='p'){o.push({lat:g.n-(y+.5)*g.cell/g.my,lon:g.w+(x+.5)*g.cell/g.mx,x,y});break;}}return o}""")
        now = int(time.time() * 1000)
        state["pins"] = [
            {"t": now - 60000, "label": "5-3", "who": "15번", "sp": "왜가리", "cat": "새", "zone": "습지", "lat": pts[0]["lat"], "lon": pts[0]["lon"], "acc": 10, "test": False, "rid": "a1", "url": "https://drive.google.com/x", "thumb": THUMB},
            {"t": now - 30000, "label": "5-3", "who": "3모둠", "sp": "이름 모를 곤충", "cat": "곤충", "zone": "습지", "lat": pts[1]["lat"], "lon": pts[1]["lon"], "acc": 12, "test": False, "rid": "a2", "url": "", "thumb": ""},
            {"t": now - 86400000 * 3, "label": "5-3", "who": "15번", "sp": "청둥오리", "cat": "새", "zone": "습지", "lat": pts[2]["lat"], "lon": pts[2]["lon"], "acc": 10, "test": False, "rid": "a3", "url": "", "thumb": ""},
            {"t": now - 10000, "label": "5-3", "who": "7번", "sp": "개망초", "cat": "식물", "zone": "", "lat": None, "lon": None, "acc": None, "test": False, "rid": "a4", "url": "", "thumb": ""},
        ]
        pg.click(".anis button[data-a='너구리']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(300); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(300)
        pg.evaluate("()=>closeModal()")
        assert not pg.is_visible("#classMapBtn")
        pg.goto(f"http://127.0.0.1:{PORT}/#map={SID}.{KEY}"); pg.reload(); pg.wait_for_timeout(2500)
        print("hash after:", pg.evaluate("()=>location.hash")); assert pg.evaluate("()=>location.hash") == ""
        assert "우리 반 지도" in pg.inner_text("#modalBox h2"), pg.inner_text("#modalBox")
        assert calls and calls[-1]["op"] == "list" and calls[-1]["key"] == KEY
        txt = pg.inner_text("#modalBox"); print(txt[:300].replace("\n", " | "))
        assert "15번 1" in txt and "3모둠 1" in txt and "왜가리" in txt and "청둥오리" not in txt  # 오늘만
        assert "2종" in txt  # 이름 아는 생물: 왜가리·개망초 (모르는 곤충은 안 셈)
        pg.screenshot(path=f"{OUT}/cm_today.png")
        # 핀 누르기
        pg.evaluate("""(pt)=>{const fm=document.querySelector('#cm'),r=fm.getBoundingClientRect(),z=ZONES[0].map,[x,y]=cellIn(ZONES[0],pt.lat,pt.lon);fm.dispatchEvent(new MouseEvent('click',{clientX:r.left+x/z.w*r.width,clientY:r.top+(y-2)/z.h*r.height,bubbles:true}))}""", pts[0])
        pg.wait_for_timeout(300); assert pg.locator("#cmPin img").count() == 1 and "왜가리" in pg.inner_text("#cmPin")
        pg.screenshot(path=f"{OUT}/cm_pin.png")
        pg.click("[data-day='all']"); pg.wait_for_timeout(300); assert "청둥오리" in pg.inner_text("#modalBox") and "15번 2" in pg.inner_text("#modalBox")
        pg.click("[data-who='3모둠']"); pg.wait_for_timeout(300)
        assert pg.evaluate("()=>cmap.who") == "3모둠"
        pg.click("[data-close]"); pg.wait_for_timeout(200)
        # 메뉴에서 다시 열기
        pg.click("#menuBtn"); pg.click(".mteach summary"); assert pg.is_visible("#classMapBtn"); pg.click("#classMapBtn"); pg.wait_for_timeout(600)
        assert "우리 반 지도" in pg.inner_text("#modalBox h2")
        # 열쇠가 틀리면
        pg.evaluate(f"()=>{{localStorage.setItem('ilsan-eco:classmap', JSON.stringify({{id:'{SID}',key:'wrongwrongwrongwrong'}})); cmap.pins=null; closeModal(); openClassMap();}}"); pg.wait_for_timeout(800)
        print("wrong key:", pg.inner_text("#modalBox p")[:60]); assert "열쇠" in pg.inner_text("#modalBox")
        br.close()
finally:
    srv.terminate()
print("errors:", errs or "no errors")
