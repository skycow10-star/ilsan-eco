"""화면을 끄거나 다른 앱으로 가면 배경 음악·소리가 멈추는지(2026-12-07 휴대폰에서 노래가 계속 나옴)."""
import os
from playwright.sync_api import sync_playwright
U="file:///"+os.path.abspath(os.path.join(os.path.dirname(__file__),"..","index.html")).replace("\\","/")
with sync_playwright() as p:
    b=p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"]); pg=b.new_page(viewport={"width":1280,"height":760}); e=[]; pg.on("pageerror",lambda x:e.append(str(x)))
    pg.goto(U); pg.wait_for_timeout(800); pg.click(".anis button[data-a='삵']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(300); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(400); pg.evaluate("()=>closeModal()")
    pg.mouse.click(640,380); pg.wait_for_timeout(2500)
    before=pg.evaluate("()=>({music:!!(music.el&&!music.el.paused), sfx:sctx&&sctx.state})")
    pg.evaluate("()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'))}"); pg.wait_for_timeout(500)
    hid=pg.evaluate("()=>({music:!!(music.el&&!music.el.paused), sfx:sctx&&sctx.state})")
    pg.evaluate("()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>false});document.dispatchEvent(new Event('visibilitychange'))}"); pg.wait_for_timeout(1500)
    back=pg.evaluate("()=>({music:!!(music.el&&!music.el.paused), sfx:sctx&&sctx.state})")
    print("before",before,"hidden",hid,"back",back)
    print("ok" if not hid["music"] and hid["sfx"]!="running" and back["sfx"]=="running" else "FAIL"); print("errors:", e or "none")
