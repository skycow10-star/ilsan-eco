import sys
from playwright.sync_api import sync_playwright
import os, shutil
GAME = os.environ.get("GAME") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "index.html"))
URL = "file://" + GAME
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
OUT = os.environ.get("OUT", "/tmp")
touch=len(sys.argv)>1
errs=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME,args=["--no-sandbox"])
    vp={"width":844,"height":390} if touch else {"width":1280,"height":760}
    pg=b.new_page(viewport=vp,has_touch=touch,is_mobile=touch,device_scale_factor=2 if touch else 1)
    pg.on("pageerror",lambda e: errs.append(str(e))); pg.on("console",lambda m: m.type=="error" and errs.append(m.text))
    pg.goto(URL); pg.wait_for_timeout(700)
    pg.click(".anis button[data-a='이구아나']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(300); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(400)
    print(pg.inner_text("#hud").replace("\n"," | "))
    for zi in [1,2,3]:
        pg.click("#mini"); pg.wait_for_timeout(300); pg.click(f"[data-z='{zi}']"); pg.wait_for_timeout(1500)
        print(pg.inner_text("#hud").replace("\n"," | "))
        names=pg.evaluate("()=>[...new Set(window.__game.creatures().map(c=>c.sp.name))].join(',')"); print("  creatures:", names)
        pg.screenshot(path=f"{OUT}/zone{zi}_{touch}.png")
    # 걸어서 구역 넘기기: 습지 남쪽 끝 산책로에서 아래로 걷기
    pg.evaluate("()=>window.__game.goZone(0,null,true)"); pg.wait_for_timeout(800)
    ok=pg.evaluate("""()=>{const g=window.__game,R=g.rows,H=R.length,W=R[0].length;
      for(let y=H-3;y>H-12;y--)for(let x=5;x<W-5;x++){ if(R[y][x]==='p'&&R[y+1][x]==='p'&&R[y+2]&&R[y+2][x]==='p'){g.player.x=(x+0.5)*16;g.player.y=(y+0.5)*16;return [x,y];}} return null;}""")
    print("edge spot:", ok)
    pg.keyboard.down("ArrowDown"); pg.wait_for_timeout(2500); pg.keyboard.up("ArrowDown"); pg.wait_for_timeout(1200)
    print("after walking zone:", pg.evaluate("()=>window.__game.zi"), pg.inner_text("#hud").split(chr(10))[0])
    pg.screenshot(path=f"{OUT}/zone_walk_{touch}.png")
    b.close()
print(errs or "no errors")
