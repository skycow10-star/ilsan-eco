"""현장 사진 → 선생님 시트: 시트 주소 넣은 수업 링크 → 번호 적고 켜기 → 촬영 → 가짜 시트로 전송(인터넷 끊김이면 기다렸다 다시) → 같은 사진 두 번 안 보냄"""
from playwright.sync_api import sync_playwright
import os, shutil, subprocess, sys, time, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
OUT = os.environ.get("OUT", "/tmp"); PORT = 8795
JPG = os.path.join(OUT, "send_test.jpg")
from PIL import Image
Image.new("RGB", (1600, 1200), (120, 170, 90)).save(JPG, quality=90)
SID = "AKfycbTEST_abcdefghijklmnopqrstuvwxyz0123456789"
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2)
errs, got, state = [], [], {"fail": True}
def route(r):
    if state["fail"]: return r.abort()
    got.append(json.loads(r.request.post_data)); r.fulfill(status=200, content_type="application/json", body='{"ok":true}', headers={"Access-Control-Allow-Origin": "*"})
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 760})
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e) + " @ " + (e.stack or "")[:400]))
        pg.route("https://script.google.com/**", route)
        # 선생님: 생태 수업 반 링크를 붙여 넣어 링크 만들기
        pg.goto(f"http://127.0.0.1:{PORT}/"); pg.wait_for_selector(".anis button", timeout=15000)
        pg.click(".anis button[data-a='너구리']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(300); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(400)
        pg.evaluate("()=>openTeacher()"); pg.fill("#tLabel", "5-3 현장")
        pg.fill("#tSheet", "https://eco-tamgu.pages.dev/app/?반=" + SID); pg.click("#tMake"); pg.wait_for_timeout(300)
        url = pg.inner_text(".linkbox"); print("link:", url); assert "s=" + SID in url
        url = url.replace(url.split("?")[0], f"http://127.0.0.1:{PORT}/")
        # 학생
        pg.close()
        pg2 = ctx.new_page(); pg2.on("pageerror", lambda e: errs.append("pg2 " + str(e) + " @ " + (e.stack or "")[:400])); pg2.route("https://script.google.com/**", route)
        pg2.goto(url); pg2.wait_for_selector(".anis button", timeout=15000)
        pg2.click(".anis button[data-a='눈표범']"); pg2.dispatch_event("#whoGo", "click"); pg2.wait_for_timeout(300); pg2.click("#tutSkip"); pg2.click("#tutSkip"); pg2.wait_for_timeout(400)
        pg2.evaluate("()=>closeModal()")
        assert pg2.evaluate("()=>CLASS.s") == SID
        pg2.evaluate("()=>{document.getElementById('fieldBtn').click()}"); pg2.wait_for_timeout(300)
        assert "선생님 구글 시트" in pg2.inner_text("#modalBox"); pg2.screenshot(path=f"{OUT}/s_consent.png")
        assert "선생님께는" in pg2.inner_text("#modalBox") and "눈표범" in pg2.inner_text("#modalBox"), "나의 동물 안내가 없음"
        pg2.click("#fieldYes"); pg2.wait_for_timeout(300)
        pg2.evaluate("()=>{fieldStop(); fieldTest();}"); pg2.wait_for_timeout(300)
        with pg2.expect_file_chooser() as fc: pg2.click("#shootBtn")
        fc.value.set_files(JPG); pg2.wait_for_timeout(1000)
        assert pg2.is_checked("#fpSend"); pg2.screenshot(path=f"{OUT}/s_pick.png")
        pg2.click(".fpick [data-sp='11']"); pg2.wait_for_timeout(1500)
        # 인터넷 끊김 → 아직 안 감, 기록에 ⏳
        assert not got
        pg2.evaluate("()=>openFieldRecords()"); pg2.wait_for_timeout(300); assert pg2.locator("#modalBox use[href='#i-hourglass']").count() >= 1
        state["fail"] = False
        pg2.click("#frSend"); pg2.wait_for_timeout(2000)
        assert len(got) == 1, got; d = got[0]
        print({k: (v if k not in ("photo", "thumb") else v[:30] + "…") for k, v in d.items()})
        assert d["app"] == "ilsan" and d["who"] == "눈표범" and d["label"] == "5-3 현장" and d["sp"] == "왜가리" and d["test"] is True
        assert "김학생" not in json.dumps(d, ensure_ascii=False) and d["photo"].startswith("data:image/jpeg;base64,") and d["thumb"].startswith("data:image/jpeg;base64,") and len(d["thumb"]) < 40000
        assert round(d["lat"], 4) == d["lat"] and d["acc"] >= 10
        assert pg2.locator("#modalBox use[href='#i-cloud']").count() >= 1; pg2.screenshot(path=f"{OUT}/s_sent.png")
        pg2.evaluate("()=>fieldFlush()"); pg2.wait_for_timeout(800); assert len(got) == 1, "두 번 보냄"
        # 보내기 끔 선택한 학생 (새 수업 코드로)
        pg3 = ctx.new_page(); pg3.route("https://script.google.com/**", route)
        pg3.goto(url.replace("c=", "c=z")); pg3.wait_for_selector(".anis button", timeout=15000)
        pg3.click(".anis button[data-a='코끼리']"); pg3.dispatch_event("#whoGo", "click"); pg3.wait_for_timeout(300); pg3.click("#tutSkip"); pg3.click("#tutSkip"); pg3.wait_for_timeout(300); pg3.evaluate("()=>closeModal()")
        pg3.evaluate("()=>document.getElementById('fieldBtn').click()"); pg3.wait_for_timeout(200); pg3.check("#sendOff"); pg3.click("#fieldYes"); pg3.wait_for_timeout(200)
        pg3.evaluate("()=>{fieldStop(); fieldTest();}")
        with pg3.expect_file_chooser() as fc: pg3.click("#shootBtn")
        fc.value.set_files(JPG); pg3.wait_for_timeout(1000)
        assert pg3.locator("#fpSend").count() == 0
        pg3.click(".fpick [data-sp='0']"); pg3.wait_for_timeout(1000); assert len(got) == 1
        # 시트 없는 링크: 이전처럼 보내기 없음
        assert pg3.evaluate("()=>sheetIdOf('https://script.google.com/macros/s/" + SID + "/exec')") == SID
        assert pg3.evaluate("()=>sheetIdOf('아무말')") is None
        b.close()
finally:
    srv.terminate()
print("errors:", errs or "no errors")
