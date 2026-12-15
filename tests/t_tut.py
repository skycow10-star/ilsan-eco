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
    pg.click("#tutNext"); pg.wait_for_timeout(900)
    pg.keyboard.down("ArrowRight"); pg.wait_for_timeout(600); pg.keyboard.up("ArrowRight")
    print("step 1 (follow):", pg.evaluate("()=>window.__game.tut.i"))
    walk_to(pg,None,3); pg.wait_for_timeout(700)
    s=pg.evaluate("()=>window.__game.tut.i"); print("step after approach:", s, pg.evaluate("()=>window.__game.tut.target.sp.name")); assert s==2, s
    pg.screenshot(path=f"{OUT}/tut2_{touch}.png")
    pg.evaluate("()=>window.__game.shoot()"); pg.wait_for_timeout(600); pg.click("#modalBox .btnrow [data-close]"); pg.wait_for_timeout(700)
    s=pg.evaluate("()=>window.__game.tut.i"); print("step after shot:", s, pg.evaluate("()=>window.__game.tut.target.sp.name")); assert s==3, s
    pg.click("#sneakBtn"); pg.wait_for_timeout(300)
    walk_to(pg,None,4); pg.wait_for_timeout(500)
    pg.screenshot(path=f"{OUT}/tut3_{touch}.png")
    pg.evaluate("()=>window.__game.shoot()"); pg.wait_for_timeout(600)
    if pg.is_visible("#modalBox .btnrow [data-close]"): pg.click("#modalBox .btnrow [data-close]")
    pg.wait_for_timeout(700)
    s=pg.evaluate("()=>window.__game.tut&&window.__game.tut.i"); print("step after animal:", s, "score", pg.evaluate("()=>window.__game.save.score")); assert s==4, s
    pg.click("#tutNext"); pg.wait_for_timeout(300)
    d=pg.evaluate("()=>window.__game.save.tutDone"); print("done:", d, pg.evaluate("()=>Object.keys(window.__game.save.dex).length")); assert d
    b.close()
print(errs or "no errors"); assert not errs
