"""혼자 탐험 도전: 시간 고르기 → 사진 찍기 → 시간 끝 → 결과·최고 기록"""
from playwright.sync_api import sync_playwright
import os, shutil
GAME = os.environ.get("GAME") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "index.html"))
URL = "file://" + GAME
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
OUT = os.environ.get("OUT", "/tmp")
errs = []
NEAR = """()=>{const g=window.__game;const c=g.creatures().find(c=>c.state==='idle')||g.creatures()[0];
  for(let r=30;r<200;r+=4)for(let a=0;a<6.28;a+=0.2){const x=c.x+Math.cos(a)*r,y=c.y+Math.sin(a)*r;if(g.canStand(x,y)){g.player.x=x;g.player.y=y;const d=Math.hypot(c.x-x,c.y-y);g.player.fx=(c.x-x)/d;g.player.fy=(c.y-y)/d;g.player.lastMove=-9;return;}}}"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
    for vw, vh, tag in [(1280, 760, "pc"), (390, 760, "phone")]:
        pg = b.new_page(viewport={"width": vw, "height": vh})
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(500)
        pg.click(".anis button[data-a='" + ("상괭이" if tag == "pc" else "오랑우탄") + "']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(300); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(600)
        assert not pg.is_visible("#soloBtn"), "도전 중이 아닌데 버튼이 보임"
        pg.screenshot(path=f"{OUT}/s_{tag}_btn.png")
        pg.click("#menuBtn"); pg.click("[data-act='solo']"); pg.wait_for_timeout(300)
        pg.screenshot(path=f"{OUT}/s_{tag}_pick.png")
        pg.click("[data-solo='5']"); pg.wait_for_timeout(600)
        print(tag, "chips:", pg.inner_text("#chips").replace("\n", " | "))
        assert pg.is_visible("#soloBtn"), "도전 중 버튼이 안 보임"
        for _ in range(2):
            pg.evaluate(NEAR); pg.wait_for_timeout(400); pg.keyboard.press("Space"); pg.wait_for_timeout(700)
            if pg.is_visible("#modal.open, .modal.open") or pg.evaluate("()=>document.querySelector('#modalBox')&&document.querySelector('#modalBox').offsetParent!==null"):
                pass
            pg.evaluate("()=>{const x=document.querySelector('[data-close]'); if(x) x.click();}"); pg.wait_for_timeout(300)
        print(tag, "chips after photos:", pg.inner_text("#chips").replace("\n", " | "))
        # 사진 창이 열린 채로 시간이 끝나면, 창을 닫은 뒤 결과가 나와야 함
        pg.evaluate("()=>window.__game.openDex()"); pg.wait_for_timeout(200)
        pg.evaluate("()=>{window.__game.save.solo.endsAt=Date.now()+300}"); pg.wait_for_timeout(1200)
        print(tag, "while modal:", pg.inner_text("#chips").replace("\n", " | "))
        pg.evaluate("()=>{const x=document.querySelector('[data-close]'); if(x) x.click();}"); pg.wait_for_timeout(800)
        pg.screenshot(path=f"{OUT}/s_{tag}_result.png")
        print(tag, "result:", pg.inner_text("#modalBox h2"), "/", pg.inner_text("#modalBox p")[:60])
        assert "도전 끝" in pg.inner_text("#modalBox h2")
        best = pg.evaluate("()=>window.__game.save.soloBest")
        print(tag, "best:", best)
        # 자랑하기: 결과 그림 카드 + 공유(테스트 브라우저엔 공유 창이 없어 복사/글 창으로 넘어감)
        card = pg.evaluate("()=>{const s=window.__game.save.solo,r=s.res;const got=r.got.map(id=>({id,name:''}));return window.__game.soloCard(s,r,got).toDataURL()}")
        import base64; open(f"{OUT}/s_{tag}_card.png", "wb").write(base64.b64decode(card.split(",")[1]))
        pg.click("#soloShare"); pg.wait_for_timeout(600)
        pg.screenshot(path=f"{OUT}/s_{tag}_share.png")
        print(tag, "share:", (pg.inner_text("#toast") if pg.query_selector("#toast") else "") or pg.inner_text("#modalBox h2"))
        if pg.query_selector("#soloAgain") is None:
            pg.evaluate("()=>{const x=document.querySelector('[data-close]'); if(x) x.click();}"); pg.wait_for_timeout(300)
            pg.evaluate("()=>window.__game.save.solo&&0"); 
        if pg.query_selector("#soloAgain") is None:
            pg.click("#menuBtn"); pg.click("[data-act='solo']"); pg.wait_for_timeout(300)
        else:
            pg.click("#soloAgain"); pg.wait_for_timeout(300)
        assert "최고" in pg.inner_text(".solopick")
        pg.close()
    b.close()
print(errs or "no errors")
