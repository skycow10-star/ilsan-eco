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
    pg.goto(URL); pg.wait_for_timeout(600)
    pg.click(".anis button[data-a='삵']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(300); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(500)
    pg.screenshot(path=f"{OUT}/a_start_{touch}.png")
    pg.click("#missionBtn"); pg.wait_for_timeout(300); pg.screenshot(path=f"{OUT}/a_mission_{touch}.png"); pg.click("[data-close]")
    # 행동하는 새를 찾아 '사냥 중'으로 만들고 찍기
    got=pg.evaluate("""()=>{const g=window.__game;const c=g.creatures().find(c=>['왜가리','쇠백로','중대백로','흰뺨검둥오리','청둥오리'].includes(c.sp.name));if(!c)return null;
      c.beh={k:c.sp.name.includes('오리')?'dabble':'hunt',t0:0,until:1e9};c.tut=true;
      for(let r=40;r<200;r+=4)for(let a=0;a<6.28;a+=0.2){const x=c.x+Math.cos(a)*r,y=c.y+Math.sin(a)*r;if(g.canStand(x,y)){g.player.x=x;g.player.y=y;const d=Math.hypot(c.x-x,c.y-y);g.player.fx=(c.x-x)/d;g.player.fy=(c.y-y)/d;g.player.lastMove=-9;return c.sp.name;}}}""")
    print("target:", got); pg.wait_for_timeout(700)
    pg.screenshot(path=f"{OUT}/a_beh_{touch}.png"); print("chips:", pg.inner_text("#chips").split("\n")[0])
    pg.keyboard.press("Space") if not touch else pg.click("#shootBtn"); pg.wait_for_timeout(900)
    pg.screenshot(path=f"{OUT}/a_photo_{touch}.png", full_page=False)
    bq=pg.query_selector("#bquiz b.q"); print("beh quiz:", bq.inner_text() if bq else None)
    if bq:
        btns=pg.query_selector_all("#bquiz button.opt"); print([x.inner_text() for x in btns])
    if pg.query_selector("#toCmp"): pg.click("#toCmp"); pg.wait_for_timeout(500); pg.screenshot(path=f"{OUT}/a_cmp_{touch}.png"); print("compare ok")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    for m in [1]:
        pg.keyboard.press("m"); pg.wait_for_timeout(200); pg.click(f"[data-m='{m}']"); pg.wait_for_timeout(900)
    pg.screenshot(path=f"{OUT}/a_winter_{touch}.png")
    print("mission:", pg.inner_text("#missionBtn"))
    b.close()
print(errs or "no errors")
