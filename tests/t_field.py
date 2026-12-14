"""현장 모드: 가짜 GPS로 켜기 → 탐험가가 실제 위치로 → 실제 촬영(사진 파일) → 생물 고르기 → 핀·도감 표시 → 다른 구역으로 걸어가면 구역 바뀜 → 새로 열어도 기록 남음 → 지우기"""
from playwright.sync_api import sync_playwright
import os, shutil, subprocess, sys, time, io
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
OUT = os.environ.get("OUT", "/tmp")
PORT = 8796
JPG = os.path.join(OUT, "field_test.jpg")
from PIL import Image, ImageDraw
im = Image.new("RGB", (1600, 1200), (120, 170, 90)); d = ImageDraw.Draw(im); d.ellipse((600, 400, 1000, 800), fill=(90, 110, 140)); im.save(JPG, quality=90)
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2)
GEO = """(zi)=>{const z=window.__ZONES[zi].map,g=z.geo;const st=z.start;let best=null;
  for(let y=5;y<z.h-5;y++)for(let x=5;x<z.w-5;x++){if(z.rows[y][x]!=='p')continue;const d=Math.abs(x-st.x-25)+Math.abs(y-st.y);if(!best||d<best[2])best=[x,y,d];}
  const [x,y]=best;return {cell:[x,y],lat:g.n-(y+.5)*g.cell/g.my,lon:g.w+(x+.5)*g.cell/g.mx};}"""
errs = []
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 760}, permissions=["geolocation"], geolocation={"latitude": 37.0, "longitude": 126.0})
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{PORT}/"); pg.wait_for_selector(".anis button", timeout=15000)
        pg.click(".anis button[data-a='연어']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(300); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(500)
        pg.evaluate("()=>{window.__ZONES=ZONES}")
        w = pg.evaluate(GEO, 0); print("wetland target cell", w["cell"])
        assert not pg.is_visible("#fieldBtn")
        pg.click("#menuBtn"); pg.click("[data-act='field']"); pg.wait_for_timeout(300); pg.screenshot(path=f"{OUT}/f_consent.png"); pg.click("#fieldYes")
        pg.wait_for_timeout(1500)
        print("outside chip:", pg.inner_text("#chips").split("\n")[0])
        ctx.set_geolocation({"latitude": w["lat"], "longitude": w["lon"], "accuracy": 8}); pg.wait_for_timeout(2500)
        pc = pg.evaluate("()=>[Math.floor(window.__game.player.x/16),Math.floor(window.__game.player.y/16),window.__game.zi]")
        print("player cell", pc, "chip:", pg.inner_text("#chips").split("\n")[0])
        assert pc[2] == 0 and abs(pc[0] - w["cell"][0]) <= 2 and abs(pc[1] - w["cell"][1]) <= 2
        # 진짜 현장 모드에선 조이스틱·화살표로 안 움직이고, 조이스틱은 숨김
        x0 = pg.evaluate("()=>window.__game.player.x"); pg.keyboard.down("ArrowLeft"); pg.wait_for_timeout(600); pg.keyboard.up("ArrowLeft")
        assert abs(pg.evaluate("()=>window.__game.player.x") - x0) < 1, "현장 모드인데 화살표로 움직임"
        print("joystick hidden:", pg.evaluate("()=>getComputedStyle(document.getElementById('joy')).display")); assert pg.evaluate("()=>getComputedStyle(document.getElementById('joy')).display") == "none"
        # 몇 m 걸어가면 탐험가도 걸어서 따라감
        w2 = pg.evaluate("(w)=>{const z=ZONES[0].map,g=z.geo;let [x,y]=w.cell;for(let k=1;k<12;k++)for(const [a,b] of [[x+k,y],[x-k,y],[x,y+k],[x,y-k]]){if(z.rows[b]&&z.rows[b][a]==='p'&&k>=3)return {cell:[a,b],lat:g.n-(b+.5)*g.cell/g.my,lon:g.w+(a+.5)*g.cell/g.mx};}return null}", w)
        ctx.set_geolocation({"latitude": w2["lat"], "longitude": w2["lon"], "accuracy": 8}); pg.wait_for_timeout(400)
        mid = pg.evaluate("()=>window.__game.player.moving"); pg.wait_for_timeout(2500)
        pc2 = pg.evaluate("()=>[Math.floor(window.__game.player.x/16),Math.floor(window.__game.player.y/16)]")
        print("walked to", pc2, "target", w2["cell"], "was walking:", mid); assert abs(pc2[0] - w2["cell"][0]) <= 1 and abs(pc2[1] - w2["cell"][1]) <= 1
        with pg.expect_file_chooser() as fc: pg.click("#shootBtn")
        fc.value.set_files(JPG); pg.wait_for_timeout(1200)
        pg.screenshot(path=f"{OUT}/f_pick.png")
        pg.fill("#fpSearch", "왜가리"); pg.wait_for_timeout(200)
        pg.click(".fpick [data-sp='11']"); pg.wait_for_timeout(800)
        st = pg.evaluate("()=>{const f=window.__game.field;return [f.pins.length,[...f.real],f.pins[0]&&Math.round(f.pins[0].blob.size/1024),f.pins[0]&&f.pins[0].zone]}")
        print("after shot pins/real/kb/zone:", st)
        assert st[0] == 1 and 11 in st[1] and st[3] == "wetland"
        pg.screenshot(path=f"{OUT}/f_world.png")
        pg.click("#mini"); pg.wait_for_timeout(500); pg.screenshot(path=f"{OUT}/f_map.png")
        pg.evaluate("""()=>{const fm=document.querySelector('#fm'),r=fm.getBoundingClientRect(),p=window.__game.field.pins[0],z=window.__ZONES[0].map,g=z.geo;
          const x=(p.lon-g.w)*g.mx/g.cell,y=(g.n-p.lat)*g.my/g.cell; fm.dispatchEvent(new MouseEvent('click',{clientX:r.left+x/z.w*r.width,clientY:r.top+y/z.h*r.height,bubbles:true}));}""")
        pg.wait_for_timeout(500); print("pin opens:", pg.inner_text("#modalBox h2")); assert "왜가리" in pg.inner_text("#modalBox h2")
        pg.screenshot(path=f"{OUT}/f_photo.png")
        pg.click("#fpBack"); pg.wait_for_timeout(200)
        pg.evaluate("()=>window.__game.openDex()"); pg.wait_for_timeout(400)
        print("dex badge:", pg.locator(".card .real").count()); assert pg.locator(".card .real").count() == 1
        pg.click(".card[data-id='11']"); pg.wait_for_timeout(300); assert "공원에서 찍은 사진 1장" in pg.inner_text("#dexDetail")
        pg.evaluate("()=>document.querySelector('[data-close]').click()"); pg.wait_for_timeout(300)
        # 다른 구역(광장)으로 걸어감
        q = pg.evaluate(GEO, 1)
        ctx.set_geolocation({"latitude": q["lat"], "longitude": q["lon"], "accuracy": 10}); pg.wait_for_timeout(2500)
        print("after walk zone:", pg.evaluate("()=>window.__game.zi"), pg.inner_text("#chips").split("\n")[0]); assert pg.evaluate("()=>window.__game.zi") == 1
        # 새로 열기 → 기록 남음
        pg.reload(); pg.wait_for_timeout(1500)
        pg.evaluate("()=>openFieldRecords()"); pg.wait_for_timeout(400)
        print("records:", pg.inner_text("#modalBox h2")); assert "1장" in pg.inner_text("#modalBox h2")
        pg.screenshot(path=f"{OUT}/f_records.png")
        pg.click("#frClear"); pg.click("#frClear"); pg.wait_for_timeout(500)
        assert pg.evaluate("()=>window.__game.field.pins.length") == 0
        # 집에서 시험하기(선생님 메뉴): GPS 없이 탐험가 자리로 핀
        ctx.clear_permissions(); pg.evaluate("()=>closeModal()"); pg.wait_for_timeout(200)
        pg.click("#menuBtn"); pg.click(".mteach summary"); pg.click("[data-act='fieldtest']"); pg.wait_for_timeout(800)
        print("test chip:", pg.inner_text("#chips").splitlines()[0]); assert "시험" in pg.inner_text("#chips")
        with pg.expect_file_chooser() as fc: pg.click("#shootBtn")
        fc.value.set_files(JPG); pg.wait_for_timeout(1000)
        pg.click("[data-tab='bird']"); pg.wait_for_timeout(300); pg.screenshot(path=f"{OUT}/f_pick_bird.png")
        vis = pg.evaluate("()=>[...document.querySelectorAll('.fpick [data-sp]')].filter(b=>b.offsetParent).length"); print("bird tab buttons:", vis); assert 30 < vis < 45
        pg.click("[data-unk='bird']"); pg.wait_for_timeout(600)
        r = pg.evaluate("()=>{const p=window.__game.field.pins[0];return [p.test,p.zone,p.lat!==null,p.unk,fieldName(p)]}")
        print("test pin:", r); assert r[0] is True and r[2] and r[3] == "bird"
        pg.screenshot(path=f"{OUT}/f_test.png")
        b.close()
finally:
    srv.terminate()
print(errs or "no errors")
