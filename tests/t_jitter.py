"""조이스틱 대각선으로 나무·물가를 따라 걸을 때 탐험가가 앞뒤로 떨리지(끊겨 보이지) 않는지(2026-12-07 선생님: 갑자기 끊김).
모서리 미끄러지기가 누른 방향과 반대로 미는 프레임 수를 셈."""
import os, random
from playwright.sync_api import sync_playwright
U="file:///"+os.path.abspath(os.path.join(os.path.dirname(__file__),"..","index.html")).replace("\\","/")
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":760}); e=[]; pg.on("pageerror",lambda x:e.append(str(x)))
    pg.goto(U); pg.wait_for_timeout(800); pg.click(".anis button[data-a='삵']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(300); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(400); pg.evaluate("()=>closeModal()")
    tot_back=tot=0
    for z in ["seongsacheon","lake","jeongbalsan"]:
        pg.evaluate(f"()=>goZone(zoneIndex('{z}'),null,true)"); pg.wait_for_timeout(600)
        r=pg.evaluate("""()=>{ let back=0, n=0, seed=7; const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
          const R=ROWS, w=(x,y)=>'gpkbl'.includes(R[y]&&R[y][x]);
          for(let k=0;k<400;k++){ let x,y; do{ x=2+Math.floor(rnd()*(MW-4)); y=2+Math.floor(rnd()*(MH-4)); }while(!w(x,y));
            player.x=(x+0.5)*T; player.y=(y+1)*T-1; if(!canStand(player.x,player.y)) continue;
            const sx=rnd()<.5?1:-1, sy=rnd()<.5?1:-1; joy.active=true; joy.x=sx*0.71; joy.y=sy*0.71;
            for(let f=0;f<40;f++){ const ox=player.x, oy=player.y; update(1/60); const dx=player.x-ox, dy=player.y-oy; n++;
              if(dx*sx<-0.01||dy*sy<-0.01) back++; } }
          joy.active=false; return [back,n]; }""")
        print(z, "반대로 밀린 프레임", r[0], "/", r[1]); tot_back+=r[0]; tot+=r[1]
    print("total back", tot_back, "/", tot); print("errors:", e or "none")
