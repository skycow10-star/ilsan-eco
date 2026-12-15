"""동물의 움직임: 모든 동물 × 모든 행동을 오류 없이 그리고, 60초 동안 사는 곳(물·땅)을 벗어나지 않고 한 번에 멀리 튀지 않으며, 가마우지는 헤엄 그림을 쓴다."""
import os
from playwright.sync_api import sync_playwright
U = "file:///" + os.path.abspath("index.html").replace("\\", "/")
with sync_playwright() as p:
    b = p.chromium.launch(args=["--allow-file-access-from-files"]); E = []
    pg = b.new_context(viewport={"width": 390, "height": 800}).new_page(); pg.on("pageerror", lambda x: E.append(str(x)))
    pg.goto(U); pg.wait_for_timeout(1200); pg.click(".anis button[data-a='개구리']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(400); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(500)
    r = pg.evaluate("""async()=>{const A=SPECIES.filter(s=>s.cat!=='식물');A.forEach(stkLoad);for(let i=0;i<100&&!A.every(s=>SPR[s.id].big);i++)await new Promise(o=>setTimeout(o,100));
      const out={load:A.filter(s=>!SPR[s.id].big).map(s=>s.name),wet:[],jump:[],still:[],pose:0};for(let i=0;i<40&&!poseImg(spByName('민물가마우지'),'swim');i++)await new Promise(o=>setTimeout(o,50));out.pose=!!poseImg(spByName('민물가마우지'),'swim');
      for(const sp of A)for(const k of [null,...Object.keys(BEH)])for(const st of ['idle','flee']){const c={sp,x:100,y:100,hx:100,hy:100,state:st,t:.3,vx:40,vy:-30,fly:true,alpha:1,ph:1,flip:false,beh:k?{k,t0:now-1,until:now+3}:null};creatureDraw(c)}
      for(const z of [0,4,6,12]){setZone(z);save.month=5;player.x=-9999;player.y=-9999;spawnAll();const C=creatures.filter(c=>!c.isTree),S=C.map(c=>[c.x,c.y,0]),n0=now;
        for(let f=0;f<1800;f++){now+=1/30;for(let i=0;i<C.length;i++){const c=C[i];behTick(c);const bk=c.beh?c.beh.k:null,d0=[c.x,c.y,c.upT];if(FLYERS.has(c.sp.shape))c.airborne=!['rest','nectar','pollen','aphid'].includes(bk);moveStep(c,1/30,bk);
          const d=Math.hypot(c.x-d0[0],c.y-d0[1]);S[i][2]+=d;if(d>4)out.jump.push(c.sp.name);if(!c.airborne&&WATER.has(tileAt(c.hx/T|0,c.hy/T|0))!==WATER.has(tileAt(c.x/T|0,c.y/T|0)))out.wet.push(c.sp.name)}}
        C.forEach((c,i)=>{if(MV[c.mk]&&S[i][2]<5)out.still.push(c.sp.name)});now=n0}
      out.wet=[...new Set(out.wet)];out.jump=[...new Set(out.jump)];out.still=[...new Set(out.still)];return out}""")
    print(r); assert not E, E; assert not r["load"] and r["pose"] and not r["wet"] and not r["jump"], r
    b.close()
print("움직임 시험 통과")
