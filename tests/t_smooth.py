"""부드러운 지도 시험판(smooth.html): 교문에서 학교 안 여러 곳까지 걸어갈 수 있는지, 건물은 못 뚫는지, 네 계절 그림, 화면 속도, 기록이 본 게임과 안 섞이는지."""
import os
import sys
from playwright.sync_api import sync_playwright

U = "file:///" + os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "smooth.html")).replace("\\", "/")
OUT = sys.argv[1] if len(sys.argv) > 1 else None
fail = []
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
    e = []
    pg.on("pageerror", lambda x: e.append(str(x)))
    pg.goto(U); pg.wait_for_timeout(1200)
    pg.click(".anis button[data-a='삵']"); pg.click("#whoGo"); pg.wait_for_timeout(300)
    pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(400); pg.evaluate("()=>closeModal()")
    # 탐험가가 설 수 있는 자리(4픽셀 간격)를 시작점에서 퍼뜨려 보기
    r = pg.evaluate("""()=>{ const sx=Math.round((MAP.start.x+.5)*4), sy=Math.round((MAP.start.y+.5)*4), seen=new Set([sx+','+sy]), q=[[sx,sy]];
      while(q.length){ const [x,y]=q.pop(); for(const [a,b] of [[1,0],[-1,0],[0,1],[0,-1]]){ const k=(x+a)+','+(y+b); if(!seen.has(k)&&canStand((x+a)*4,(y+b)*4)){ seen.add(k); q.push([x+a,y+b]); } } }
      const near=(x,y)=>{ for(let a=-5;a<=5;a++)for(let b=-5;b<=5;b++) if(seen.has((Math.round(x*4)+a)+','+(Math.round(y*4)+b))) return true; return false; };
      const spots={'운동장':[24.5,39],'현관 앞':[27,27.5],'안마당':[23.5,22],'주차장':[12,26],'작은 코트':[18,37.3],'초록 코트':[31.5,29],'북쪽 동 앞':[36,27],'북쪽 길':[20,15.5]};
      const bad=[]; for(const c of creatures){ if(!c.isTree&&smHidden(Math.floor(c.x/T),Math.floor(c.y/T))) bad.push(c.sp.name); }
      const cells=[]; for(let y=0;y<MH;y++)for(let x=0;x<MW;x++) if(WALK.has(ROWS[y][x])&&!near(x+.5,y+.5)) cells.push([x,y,ROWS[y][x]]);
      return {n:seen.size, spots:Object.entries(spots).map(([k,v])=>[k,near(...v)]), inside:canStand(22*T,25*T)||canStand(35*T,18*T), bad, cells, start:canStand(player.x,player.y), cr:creatures.length}; }""")
    print(r)
    fail += [k for k, ok in r["spots"] if not ok]
    if r["inside"]: fail.append("건물 속에 섬")
    if not r["start"]: fail.append("시작 자리")
    if r["bad"]: fail.append("가려진 생물 " + ",".join(r["bad"]))
    # 건물 벽을 따라 비스듬히 걸어도 떨리지 않는지(조이스틱 여러 방향)
    back = pg.evaluate("""()=>{ let back=0,seed=7,flip=0; const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
      for(let k=0;k<300;k++){ do{ player.x=rnd()*MW*T; player.y=rnd()*MH*T; }while(!canStand(player.x,player.y)); const an=rnd()*6.283; joy.active=true; joy.x=Math.cos(an); joy.y=Math.sin(an);
        let pv=[0,0]; for(let f=0;f<300;f++){ const ox=player.x,oy=player.y; update(1/60); const v=[player.x-ox,player.y-oy]; if(v[0]*pv[0]<-0.09||v[1]*pv[1]<-0.09) flip++; pv=v; if(!canStand(player.x,player.y)) return -1; if((player.x-ox)*joy.x+(player.y-oy)*joy.y<-0.2) back++; } } joy.active=false; return back+flip; }""")
    print("뒤로 밀리거나 방향이 뒤집힌 프레임", back)
    if back: fail.append("떨림")
    for m, n in ((4, "spring"), (7, "summer"), (10, "autumn"), (1, "winter")):
        t = pg.evaluate(f"()=>{{const a=performance.now();save.month={m};spawnAll();const t=performance.now()-a;player.x=27*T;player.y=31*T;return Math.round(t)}}")
        pg.wait_for_timeout(600)
        if OUT: pg.screenshot(path=f"{OUT}/s_{n}.png")
        print(n, "땅 그리는 시간", t, "ms")
    c = pg.context.new_cdp_session(pg); c.send("Emulation.setCPUThrottlingRate", {"rate": 4})
    ms = pg.evaluate("()=>{const a=performance.now();for(let i=0;i<60;i++){update(.016);render();drawMini();}return (performance.now()-a)/60}")
    print("한 장면 계산(CPU 4배 느리게)", round(ms, 1), "ms")
    c.send("Emulation.setCPUThrottlingRate", {"rate": 1})
    ks = pg.evaluate("()=>Object.keys(localStorage)"); print(ks)
    if any(k.startswith(("ilsan-wetland", "ilsan-eco:")) for k in ks): fail.append("기록 섞임")
    b.close()
print("실패:", fail or "없음"); print("errors:", e or "none")
