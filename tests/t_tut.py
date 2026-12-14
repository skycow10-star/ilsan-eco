from playwright.sync_api import sync_playwright
import sys
import os, shutil
GAME = os.environ.get("GAME") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "index.html"))
URL = "file://" + GAME
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
OUT = os.environ.get("OUT", "/tmp")
touch = len(sys.argv)>1
errs=[]
def walk_to(pg, getter, stop_tiles):
    # 대상 쪽으로 걸을 수 있는 칸을 따라 순간이동하며 접근(시험용)
    pg.evaluate("""([stop])=>{const g=window.__game,c=g.tut.target;
      let best=null,bd=1e9;for(let r=stop*16;r<stop*16+80;r+=4)for(let a=0;a<6.28;a+=0.2){const x=c.x+Math.cos(a)*r,y=c.y+Math.sin(a)*r;if(g.canStand(x,y)){const d=Math.abs(r-stop*16);if(d<bd){bd=d;best=[x,y];}}}
      if(best){g.player.x=best[0];g.player.y=best[1];const d=Math.hypot(c.x-best[0],c.y-best[1]);g.player.fx=(c.x-best[0])/d;g.player.fy=(c.y-best[1])/d;g.player.lastMove=-10;}}""", [stop_tiles])
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME,args=["--no-sandbox"])
    vp={"width":844,"height":390} if touch else {"width":1280,"height":760}
    pg=b.new_page(viewport=vp,has_touch=touch,is_mobile=touch,device_scale_factor=2 if touch else 1)
    pg.on("pageerror",lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(500)
    pg.click(".anis button[data-a='독수리']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(1500)
    pg.screenshot(path=f"{OUT}/tut0_{touch}.png")
    pg.click("#tutNext"); pg.wait_for_timeout(300)
    pg.keyboard.down("ArrowRight"); pg.wait_for_timeout(1200); pg.keyboard.up("ArrowRight"); pg.wait_for_timeout(600)
    print("step after move:", pg.evaluate("()=>window.__game.tut&&window.__game.tut.i"))
    pg.click("#tutNext"); pg.wait_for_timeout(900)
    pg.screenshot(path=f"{OUT}/tut3_{touch}.png")
    walk_to(pg,None,3); pg.wait_for_timeout(600)
    print("step after approach:", pg.evaluate("()=>window.__game.tut.i"), pg.evaluate("()=>window.__game.tut.target.sp.name"))
    pg.screenshot(path=f"{OUT}/tut4_{touch}.png")
    pg.evaluate("()=>window.__game.shoot()"); pg.wait_for_timeout(500); pg.click("[data-close]"); pg.wait_for_timeout(600)
    print("step after shot:", pg.evaluate("()=>window.__game.tut.i"))
    pg.click("#tutNext"); pg.wait_for_timeout(300)
    pg.click("#sneakBtn"); pg.wait_for_timeout(600)
    print("step after sneak:", pg.evaluate("()=>window.__game.tut.i"), pg.evaluate("()=>window.__game.tut.target.sp.name"))
    walk_to(pg,None,4); pg.wait_for_timeout(500)
    pg.screenshot(path=f"{OUT}/tut7_{touch}.png")
    pg.evaluate("()=>window.__game.shoot()"); pg.wait_for_timeout(500)
    if pg.is_visible("[data-close]"): pg.click("[data-close]")
    pg.wait_for_timeout(600)
    print("step after animal:", pg.evaluate("()=>window.__game.tut&&window.__game.tut.i"), "score", pg.evaluate("()=>window.__game.save.score"))
    pg.screenshot(path=f"{OUT}/tut8_{touch}.png")
    pg.click("#tutNext"); pg.wait_for_timeout(300)
    print("done:", pg.evaluate("()=>window.__game.save.tutDone"), pg.evaluate("()=>Object.keys(window.__game.save.dex).length"))
    b.close()
print(errs or "no errors")
