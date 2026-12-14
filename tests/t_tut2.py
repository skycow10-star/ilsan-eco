import os, shutil
GAME = os.environ.get("GAME") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "index.html"))
URL = "file://" + GAME
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
OUT = os.environ.get("OUT", "/tmp")
# 실제 학생처럼: 은밀 켜고 동물 쪽으로 '걸어서'(키를 누른 채) 다가가 멈춘 뒤 찍기
import sys
from playwright.sync_api import sync_playwright
touch=len(sys.argv)>1
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME,args=["--no-sandbox"])
    vp={"width":844,"height":390} if touch else {"width":1280,"height":760}
    pg=b.new_page(viewport=vp,has_touch=touch,is_mobile=touch,device_scale_factor=2 if touch else 1); errs=[]
    pg.on("pageerror",lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(500)
    pg.click(".anis button[data-a='코알라']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(400)
    # 단계 0~6 빠르게 진행
    pg.evaluate("()=>{}")
    pg.click("#tutNext"); pg.keyboard.down("ArrowRight"); pg.wait_for_timeout(1200); pg.keyboard.up("ArrowRight"); pg.wait_for_timeout(500)
    pg.click("#tutNext"); pg.wait_for_timeout(600)
    print("skip test:"); pg.click("#tutSkip"); pg.wait_for_timeout(200); print(" after 1 tap tut alive:", pg.evaluate("()=>!!window.__game.tut"), pg.inner_text("#tutSkip"))
    pg.screenshot(path=f"{OUT}/u_skip_{touch}.png")
    # 식물에게 순간이동 후 촬영
    pg.evaluate("""()=>{const g=window.__game,c=g.tut.target;for(let r=40;r<200;r+=4)for(let a=0;a<6.28;a+=0.2){const x=c.x+Math.cos(a)*r,y=c.y+Math.sin(a)*r;if(g.canStand(x,y)){g.player.x=x;g.player.y=y;const d=Math.hypot(c.x-x,c.y-y);g.player.fx=(c.x-x)/d;g.player.fy=(c.y-y)/d;return;}}}""")
    pg.wait_for_timeout(600); pg.evaluate("()=>window.__game.shoot()"); pg.wait_for_timeout(400); pg.click("[data-close]"); pg.wait_for_timeout(600)
    pg.click("#tutNext"); pg.wait_for_timeout(300); pg.click("#sneakBtn"); pg.wait_for_timeout(700)
    print("animal:", pg.evaluate("()=>window.__game.tut.target.sp.name"))
    # 동물 바로 옆(0.6칸)까지 걸어 붙기: 일부러 가깝게
    pg.evaluate("""()=>{const g=window.__game,c=g.tut.target;let best=null,bd=1e9;for(let r=8;r<200;r+=2)for(let a=0;a<6.28;a+=0.1){const x=c.x+Math.cos(a)*r,y=c.y+Math.sin(a)*r;if(g.canStand(x,y)&&r<bd){bd=r;best=[x,y];}}g.player.x=best[0];g.player.y=best[1];const d=Math.hypot(c.x-best[0],c.y-best[1]);g.player.fx=(c.x-best[0])/d;g.player.fy=(c.y-best[1])/d;window._d=d/16;}""")
    pg.keyboard.down("ArrowUp"); pg.wait_for_timeout(300); pg.keyboard.up("ArrowUp"); pg.wait_for_timeout(600)
    print(" close dist(tiles):", round(pg.evaluate("()=>window._d"),2), "state:", pg.evaluate("()=>window.__game.tut.target.state"))
    pg.screenshot(path=f"{OUT}/u_close_{touch}.png")
    pg.evaluate("()=>{const g=window.__game,c=g.tut.target;const d=Math.hypot(c.x-g.player.x,c.y-g.player.y);g.player.fx=(c.x-g.player.x)/d;g.player.fy=(c.y-g.player.y)/d;}")
    pg.keyboard.press("Space"); pg.wait_for_timeout(500)
    if pg.is_visible("[data-close]"): pg.click("[data-close]")
    pg.wait_for_timeout(600)
    print(" step:", pg.evaluate("()=>window.__game.tut&&window.__game.tut.i"), "score", pg.evaluate("()=>window.__game.save.score"))
    b.close(); print(errs or "no errors")
