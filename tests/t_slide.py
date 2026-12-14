"""모서리 미끄러지기: 한 칸짜리 길 입구에 비껴 서서 걸어도 걸리지 않는지(성사천)."""
import os
from playwright.sync_api import sync_playwright
U="file:///"+os.path.abspath(os.path.join(os.path.dirname(__file__),"..","index.html")).replace("\\","/")
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":760}); e=[]; pg.on("pageerror",lambda x:e.append(str(x)))
    pg.goto(U); pg.wait_for_timeout(800); pg.click(".anis button[data-a='삵']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(300); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(400); pg.evaluate("()=>closeModal()")
    pg.evaluate("()=>goZone(zoneIndex('seongsacheon'),null,true)"); pg.wait_for_timeout(1200)
    res=[]
    spots=pg.evaluate("""()=>{ const R=ROWS, w=(x,y)=>'gpkbl'.includes(R[y][x]); const out=[];
      for(let y=2;y<MH-3;y++)for(let x=2;x<MW-6;x++) if(w(x,y)&&w(x,y+1)&&w(x+1,y)&&!w(x+1,y+1)&&w(x+2,y)&&w(x+3,y)) out.push([x,y]);
      return out.slice(0,8); }""")
    for x,y in spots:
        pg.evaluate(f"()=>{{ player.x=({x}+0.5)*T; player.y=({y}+1)*T+2; }}")
        st=pg.evaluate("()=>canStand(player.x,player.y)")
        pg.keyboard.down("ArrowRight"); pg.wait_for_timeout(700); pg.keyboard.up("ArrowRight")
        px=pg.evaluate("()=>Math.floor(player.x/T)"); res.append((x,y,st,px>=x+2))
    print(res); print("passed", sum(r[3] for r in res), "/", len(res)); print("errors:", e or "none")
