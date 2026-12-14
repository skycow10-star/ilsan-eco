"""부드러운 지도(모든 장소): 걸을 수 있는 칸에 모두 실제로 갈 수 있는지, 물·건물·숲은 못 들어가는지, 벽 따라 걸을 때 떨림, 생물이 건물 뒤에 안 숨는지, 그리는 속도.
사용: python -X utf8 tests/t_smooth.py [html]"""
import os
import sys
from playwright.sync_api import sync_playwright

F = sys.argv[1] if len(sys.argv) > 1 else "index.html"
U = "file:///" + os.path.abspath(os.path.join(os.path.dirname(__file__), "..", F)).replace("\\", "/")
bad = []
with sync_playwright() as p:
    b = p.chromium.launch(args=["--allow-file-access-from-files"])
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
    e = []
    pg.on("pageerror", lambda x: e.append(str(x)))
    pg.goto(U); pg.wait_for_timeout(1200)
    pg.click(".anis button[data-a='삵']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(300)
    pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(400); pg.evaluate("()=>closeModal()")
    for k in pg.evaluate("()=>ZONES.map(z=>z.key)"):
        pg.evaluate(f"()=>goZone(zoneIndex('{k}'),null,true)"); pg.wait_for_timeout(150)
        r = pg.evaluate("""()=>{ const W=MW*4, H=MH*4, seen=new Uint8Array(W*H), sx=Math.round((MAP.start.x+.5)*4), sy=Math.round((MAP.start.y+.5)*4), q=[sy*W+sx]; seen[q[0]]=1;
          while(q.length){ const i=q.pop(), x=i%W, y=(i-x)/W; for(const [a,b] of [[1,0],[-1,0],[0,1],[0,-1]]){ const X=x+a,Y=y+b; if(X<0||Y<0||X>=W||Y>=H) continue; const j=Y*W+X; if(!seen[j]&&canStand(X*4,Y*4)){ seen[j]=1; q.push(j); } } }
          const reach=reachMap(), near=(x,y)=>{ for(let b=-3;b<=3;b++)for(let a=-3;a<=3;a++){ const X=Math.round(x*4)+a,Y=Math.round(y*4)+b; if(X>=0&&Y>=0&&X<W&&Y<H&&seen[Y*W+X]) return true; } return false; };
          const lost=[]; let walkN=0, inW=0, inF=0, inB=0; for(let y=0;y<MH;y++)for(let x=0;x<MW;x++){ const c=ROWS[y][x]; if(WALK.has(c)&&reach[y*MW+x]){ walkN++; if(!near(x+.5,y+.5)) lost.push([x,y,c]); } const s=seen[(y*4+2)*W+x*4+2]; if(s&&WATER.has(c)) inW++; if(s&&c==='f') inF++; if(s&&MAP.vec.blds.some(b=>{let q=0;b.p.forEach((m,i)=>{const n=b.p[(i+1)%b.p.length];if((m[1]>y+.5)!==(n[1]>y+.5)&&x+.5<(n[0]-m[0])*(y+.5-m[1])/(n[1]-m[1])+m[0])q^=1});return q})) inB++; }
          const hid=creatures.filter(c=>!c.isTree&&!c.airborne&&smHidden(Math.floor(c.x/T),Math.floor(c.y/T))).map(c=>c.sp.name);
          return {start:canStand((MAP.start.x+.5)*T,(MAP.start.y+.5)*T), walkN, lost:lost.length, ex:lost.slice(0,6), inW, inF, inB, hid, n:creatures.length, kinds:new Set(creatures.map(c=>c.sp.id)).size}; }""")
        j = pg.evaluate("""()=>{ let back=0,flip=0,stuck=0,seed=7; const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647, gz=goZone; 
          for(let k=0;k<150;k++){ let n=0; do{ player.x=(3+rnd()*(MW-6))*T; player.y=(3+rnd()*(MH-6))*T; }while(!canStand(player.x,player.y)&&++n<9999); const an=rnd()*6.283, z=ZI; joy.active=true; joy.x=Math.cos(an); joy.y=Math.sin(an); let pv=[0,0];
            for(let f=0;f<150;f++){ const ox=player.x,oy=player.y; update(1/60); if(ZI!==z){ goZone(z,null,true); break; } const v=[player.x-ox,player.y-oy]; if(!canStand(player.x,player.y)) stuck++; if(v[0]*joy.x+v[1]*joy.y<-0.2) back++; if(v[0]*pv[0]<-0.09||v[1]*pv[1]<-0.09) flip++; pv=v; } }
          joy.active=false; return [back,flip,stuck]; }""")
        ms = pg.evaluate("()=>{goZone(ZI,null,true);render();const a=performance.now();for(let i=0;i<30;i++){update(.016);render();drawMini();}ctx.getImageData(0,0,1,1);return Math.round((performance.now()-a)/3)/10}")
        ok = r["start"] and not r["lost"] and not r["inB"] and not r["hid"] and sum(j) <= 2
        if not ok: bad.append(k)
        print("OK " if ok else "BAD", k, r, "떨림", j, "한 장면", ms, "ms", flush=True)
    b.close()
print("실패:", bad or "없음"); print("errors:", e or "none")
