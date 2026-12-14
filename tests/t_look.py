"""탐험가 그림·동물 옷·설명 창·듣기 버튼 확인. 사용법: python -X utf8 tests/t_look.py"""
import os
from playwright.sync_api import sync_playwright
U = "file:///" + os.path.abspath("index.html").replace("\\", "/")
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True).new_page(); err = []
    pg.on("pageerror", lambda e: err.append(str(e)))
    pg.add_init_script("window.__said=[];speechSynthesis.speak=(u)=>__said.push(u.text);speechSynthesis.cancel=()=>__said.push('x')")
    pg.goto(U); pg.wait_for_timeout(1200); 
    # 시작: 한 번에 한 가지씩. 동물을 안 고르면 넘어가지 않고, 이전으로 돌아올 수 있다
    pg.click("#whoNext"); assert pg.is_visible(".anis"); pg.click(".anis button[data-a='개구리']"); assert not pg.is_visible("#whoGo")
    pg.click("#whoNext"); assert pg.is_visible(".looks") and not pg.is_visible(".anis"); pg.click("#whoNext"); assert pg.is_visible(".places") and pg.locator(".places img").count() == 26
    pg.click("#whoBack"); assert pg.is_visible(".looks"); pg.click("#whoNext"); pg.click("#whoGo"); pg.wait_for_timeout(900)
    assert pg.evaluate("()=>{const k=tut.i;tut.i=1;target=creatures[0];updateChips();const r=document.body.classList.contains('canshoot');tut.i=k;target=null;updateChips();return r}") is False, "걷기 연습 중에 지금 찍어요가 나옴"
    # 안내 창이 탐험가 발을 가리지 않는다
    r = pg.evaluate("()=>[(player.y-camY)*Z/dpr, tutEl.getBoundingClientRect().top]"); assert r[0] < r[1] + 4, r
    pg.click("#tutTalk"); assert "물총새" in pg.evaluate("()=>__said.at(-1)"); assert "그만" in pg.inner_text("#tutTalk")
    pg.click("#tutNext"); assert pg.evaluate("()=>__said.at(-1)") == "x" and "듣기" in pg.inner_text("#tutTalk")
    pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(600)
    # 동물마다 옷이 있고, 세 방향·네 걸음 그림이 비어 있지 않다
    bad = pg.evaluate("""()=>{const bad=[];for(const a of [null,...ANIMALS.concat([TEACHER_ANI]).map(x=>x[0])]){if(a&&!SUITS[a]){bad.push(a);continue}
      for(const look of "bg"){const f=heroFrames({look,hat:1,vest:2,hair:3,ani:a});for(const d of ["down","side","up"])f[d].forEach((c,i)=>{const x=c.getContext("2d").getImageData(0,0,c.width,c.height).data;let n=0;for(let k=3;k<x.length;k+=4)if(x[k]>200)n++;if(n<8000)bad.push([a,d,i,n])})}}return bad}"""); assert not bad, bad
    # 꾸미기: 동물 옷을 입으면 모자·조끼 칸이 숨고, 저장된다. 탐험대 옷으로 돌아올 수 있다
    pg.evaluate("()=>openDress()"); pg.click("[data-suit=a]"); assert pg.evaluate("()=>[save.heroSuit,heroCfg().ani]") == ["a", "개구리"] and not pg.is_visible("#teamOnly")
    pg.click("[data-look=g]"); assert pg.evaluate("()=>heroCfg().look+heroCfg().ani") == "g개구리"
    pg.click("[data-suit=t]"); assert pg.evaluate("()=>heroCfg().ani") is None and pg.is_visible("#teamOnly"); pg.click("[data-suit=a]")
    pg.evaluate("()=>{closeModal();persist()}"); pg.reload(); pg.wait_for_timeout(1200); assert pg.evaluate("()=>readSave('개구리').heroSuit") == "a"
    # 설명 창: 모든 생물에서 문장·카드·팁이 나오고 옆으로 넘치지 않는다
    if pg.is_visible("#whoGo"): pg.click(".anis button[data-a='개구리']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(600)
    bad = pg.evaluate("""()=>{const bad=[];for(const s of SPECIES){openPhoto(s,2,false,{},null);const q=(x)=>box.querySelector(x);if(q(".says").textContent.replace(/\\s/g,"")!==s.desc.replace(/\\s/g,"")||q(".facts").children.length!==3||!q(".tipbox").textContent.includes(s.tip)||!q("#toDex")||box.scrollWidth>box.clientWidth+1)bad.push(s.name)}closeModal();return bad}"""); assert not bad, bad
    s = pg.evaluate("()=>{const s=SPECIES[1];save.dex[s.id]={n:2,stars:3,seasons:['봄'],obs:false,beh:[]};openDex(s.id);return s.name}"); pg.click("#dexDetail [data-talk]"); assert s in pg.evaluate("()=>__said.at(-1)"); pg.click("#dexDetail [data-more]"); assert "2번" in pg.inner_text("#dexDetail .kv")
    pg.evaluate("()=>closeModal()"); assert pg.evaluate("()=>__said.at(-1)") == "x"
    # 위쪽 한 줄: 얼굴은 옷을 따라 바뀌고, 도감을 누르면 열린다. 모든 장소 이름이 좁은 화면에서도 잘리지 않는다
    f0 = pg.evaluate("()=>document.querySelector('#hud .face img').src"); pg.click("#hud .face"); pg.click("[data-suit=t]"); assert f0 != pg.evaluate("()=>document.querySelector('#hud .face img').src"); pg.evaluate("()=>closeModal()")
    pg.click("#hud [data-top=dex]"); assert "도감" in pg.inner_text("#modalBox h2"); pg.evaluate("()=>closeModal()")
    for w in (390, 360):
        pg.set_viewport_size({"width": w, "height": 740}); bad = pg.evaluate("()=>{const k=ZI,bad=[];ZONES.forEach((z,i)=>{ZI=i;updateHud();const b=document.querySelector('.where b');if(b.scrollWidth>b.clientWidth)bad.push(z.label)});ZI=k;updateHud();return bad}"); assert bad == [], (w, bad)
    # 메뉴: 흔한 화면 크기에서 스크롤 없이 다 보이고, X·바깥·Esc로 닫힌다. 밑에 있는 버튼이 같이 눌리지 않는다
    for w, h in ((390, 844), (390, 664), (375, 667), (360, 600), (844, 390), (740, 360), (1280, 720)):
        pg.set_viewport_size({"width": w, "height": h}); pg.click("#menuBtn"); pg.wait_for_timeout(250); r = pg.evaluate("()=>[menu.scrollHeight,menu.clientHeight]"); assert r[0] <= r[1], (w, h, r); pg.click("#menuX"); assert not pg.is_visible("#menu")
    pg.set_viewport_size({"width": 390, "height": 844}); pg.click("#menuBtn"); pg.touchscreen.tap(200, 40); pg.wait_for_timeout(200); assert not pg.is_visible("#menu") and not pg.evaluate("()=>modalOpen()")
    pg.click("#menuBtn"); pg.keyboard.press("Escape"); assert not pg.is_visible("#menu")
    # 지금 찍어요: 찍을 수 있을 때만 촬영 버튼 위에 나온다
    r = pg.evaluate("()=>{const t=target,c=creatures[0];target=c;updateChips();const a=shootTip.innerText;target=null;updateChips();const b=document.body.classList.contains('canshoot');target=t;return [a,b]}"); assert "지금 찍어요" in r[0] and r[1] is False, r
    # 조이스틱을 오른쪽으로 끌면 오른쪽으로 움직인다
    bx = pg.locator("#joy").bounding_box(); cx, cy = bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2; pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx + 50, cy); r = pg.evaluate("()=>[joy.x,joy.y,joy.active]"); pg.mouse.up(); assert r[0] > .6 and abs(r[1]) < .1 and r[2] and not pg.evaluate("()=>joy.active"), r
    # 지도의 생물은 도감 그림, 모든 생물에 그림이 있다
    assert pg.evaluate("()=>SPECIES.every(s=>s.stk)"); pg.evaluate("()=>{goZone(0,null,true)}"); pg.wait_for_timeout(1500)
    assert pg.evaluate("()=>creatures.filter(c=>!c.isTree&&!isTreeSp(c.sp)).every(c=>SPR[c.sp.id].big)"); pg.evaluate("()=>{for(const c of creatures){c.state='flee';c.t=.3;creatureDraw(c);c.state='idle'}}")
    for k in pg.evaluate("()=>Object.keys(BEH)"): pg.evaluate("(k)=>{for(const c of creatures.slice(0,40)){const o=c.beh;c.beh={k,t0:now-1};creatureDraw(c);c.beh=o}}", k)
    # 미션: 종류마다 그림 카드가 나오고 옆으로 넘치지 않는다. 찾아가기는 살아 있는 생물을 가리키고, 찍으면 끝난다
    bad = pg.evaluate("""()=>{const bad=[],m=missionEnsure(),old=m.items,od=m.done;missionRand=Math.random;for(const d of MISSION_DEFS){const n=d.id==='place'?{text:'대표',goal:1,sp:10}:d.make(misAct());if(!n)continue;const it={id:d.id,icon:d.icon,...n};m.items=[it];m.done=[false];openMissions();const c=box.querySelector('.ps').children.length;if(c<Math.min(it.goal,2)&&it.goal>1||!c||box.scrollWidth>box.clientWidth+1||!box.querySelector('.f'))bad.push([d.id,c])}m.items=old;m.done=od;closeModal();return bad}"""); assert not bad, bad
    r = pg.evaluate("()=>{const s=SPECIES.find(s=>!save.dex[s.id]&&creatures.some(c=>c.sp===s&&canReach(c)));openDex(s.id);box.querySelector('[data-find]').click();const g=[guideC()&&guideC().sp.id===s.id,modalOpen(),/✕/.test(chips.innerText)];render();save.dex[s.id]={n:1,stars:1,seasons:[],beh:[]};updateChips();return g.concat(guide===null)}"); assert r == [True, False, True, True], r
    r = pg.evaluate("()=>{const s=SPECIES.find(s=>s.zone==='숲'&&!livesHere(s)&&activeNow(s)&&!s.only);guideGo({sp:s.id,n:(save.dex[s.id]||{}).n||0});const z=ZONES[ZI].key;guide=null;return z}"); assert r == "forest", r
    # 도감: 목록 ↔ 한 장, 배지, 사진 정보
    pg.evaluate("()=>openDex()"); pg.click(".dtabs .tab[data-f='새']"); pg.click(".card >> nth=3"); assert not pg.is_visible(".dexgrid") and pg.is_visible("#dexDetail .spname"); pg.click("#dexDetail [data-back]"); assert pg.is_visible(".dexgrid")
    pg.evaluate("()=>openRecord()"); assert pg.is_visible("#modalBox h2") and pg.locator(".badges button").count() == 9 and not pg.is_visible(".stamps"); pg.click("[data-more]"); assert pg.is_visible(".stamps")
    pg.evaluate("()=>openPhoto(spByName('쇠백로'),2,false,0,null)"); assert not pg.is_visible(".credit") and not pg.is_visible(".facts"); pg.click(".pinfo"); assert "사진:" in pg.inner_text(".credit"); pg.click("[data-more]"); assert pg.is_visible(".facts")
    r = pg.evaluate("()=>[box.querySelector('.pic').clientWidth,box.clientWidth]"); assert r[0] == r[1], r; pg.evaluate("()=>closeModal()")
    assert not err, err; b.close(); print("look ok")
