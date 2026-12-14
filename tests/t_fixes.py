"""2026-12-14 점검에서 고친 것 확인: 탭 여러 개의 기록 합치기, 수업 끝과 사진 고르기, 두 번 누르기, 보내기 건너뛰기·동의, 튜토리얼, 기록 지우기, 해낼 수 있는 미션, 저장 실패 안내 등.
실제로 밖에 보내지 않는다(127.0.0.1 말고는 모두 막거나 흉내 냄). 사용: python -X utf8 tests/t_fixes.py [번호…]"""
from playwright.sync_api import sync_playwright
import json, os, socket, subprocess, sys, time, traceback
ROOT = os.environ.get("ROOT") or os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.environ.get("OUT") or os.environ.get("TEMP", "/tmp")
def free_port(): # 멈춘 검사가 남긴 서버에 잘못 붙지 않게 늘 빈 포트
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); return s.getsockname()[1]
PORT = free_port(); PORT2 = free_port(); URL = f"http://127.0.0.1:{PORT}/"
SID, SID2, SID3 = ("AKfycb" + c * 30 for c in "ABC")
JPG = os.path.join(OUT, "fixes_test.jpg")
from PIL import Image
Image.new("RGB", (800, 600), (120, 170, 90)).save(JPG, quality=85)
# 잠든 탭 흉내: window.__mute 동안에는 다른 탭의 저장 알림을 못 받음
INIT = "for (const t of ['storage','focus','visibilitychange','pageshow']) addEventListener(t, (e) => { if (window.__mute) e.stopImmediatePropagation(); }, true);"
# 생물을 하나 골라 바로 앞에 서서 찍기(not: 빼고 고를 번호들)
SHOT = """(o)=>{ closeModal(); scare=()=>{}; const c=creatures.find(c=>c.state==='idle'&&!c.isTree&&(o.id?c.sp.id===o.id:!save.dex[c.sp.id]&&c.sp.cat==='식물'&&!(o.not||[]).includes(c.sp.id))); if(!c) return 0;
  c.beh=null; for(let r=20;r<90;r+=3)for(let a=0;a<6.28;a+=.2){const x=c.x+Math.cos(a)*r,y=c.y+Math.sin(a)*r;if(canStand(x,y)){player.x=x;player.y=y;pinned=c;player.lastMove=-9;fireShutter();closeModal();return c.sp.id;}} return 0; }"""
errs, sent, net = [], [], {"mode": "ok"}

def route(r):
    u = r.request.url
    if u.startswith(URL): return r.continue_()
    if "script.google.com" in u and r.request.method == "POST":
        sid = u.split("/s/")[1].split("/")[0]; d = json.loads(r.request.post_data); sent.append((sid, d["rid"]))
        if net["mode"] == "down" or sid in net.get("dead", ()): return r.abort()
        if d["rid"] in net.get("refuse", ()): return r.fulfill(status=200, content_type="application/json", body='{"ok":false}', headers={"Access-Control-Allow-Origin": "*"})
        return r.fulfill(status=200, content_type="application/json", body='{"ok":true}', headers={"Access-Control-Allow-Origin": "*"})
    return r.abort()

def new_ctx(b, **kw):
    c = b.new_context(viewport={"width": 390, "height": 760}, service_workers="block", **kw); c.add_init_script(INIT); c.route("**/*", route); return c
def page(c, url="", who=None, skip=True):
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e) + " @ " + (e.stack or "")[:300])); pg.goto(URL + url); pg.wait_for_function("()=>window.__game")
    if who: start(pg, who, skip)
    return pg
def start(pg, who, skip=True):
    pg.wait_for_selector(".anis button"); pg.click(f".anis button[data-a='{who}']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(250)
    if skip and pg.evaluate("()=>!!tut"): pg.evaluate("()=>endTutorial(true)"); pg.wait_for_timeout(350)
def title(pg): return pg.inner_text("#modalBox h2") if pg.evaluate("()=>modalOpen()") else ""
def stored(pg, who): return json.loads(pg.evaluate("(k)=>localStorage.getItem(k)", "ilsan-wetland-v2:p:" + who))
def cls(code, sid=""): return f"?c={code}&m=5&t=%EB%82%AE&min=10&n=T" + (f"&s={sid}" if sid else "")
def can_play(pg): return pg.evaluate("()=>!!profile&&!tut&&!!save.tutDone") # 도전·현장 모드는 메뉴 안에 있고, 튜토리얼이 끝나야 쓸 수 있음
def pick(pg):
    with pg.expect_file_chooser() as fc: pg.evaluate("()=>shoot()")
    return fc.value

def t1(b):
    c = new_ctx(b); A = page(c, who="너구리"); B = page(c)
    B.wait_for_timeout(300); assert B.evaluate("()=>profile") == "너구리"
    for pg in (A, B): pg.evaluate("()=>{scare=()=>{}}") # 지나가던 동물이 저절로 놀라 점수가 바뀌지 않게. 놀람은 아래에서 직접 한 번만 넣음
    s0 = stored(A, "너구리") # 들어오자마자 놀란 동물이 있을 수 있어 이 값을 기준으로 셈
    x = B.evaluate(SHOT, {}); B.wait_for_timeout(300); assert x
    assert A.evaluate("(i)=>!!save.dex[i]", x), "다른 탭의 도감이 안 옴"; assert A.inner_text("#hud [data-top=dex] b") == "1", "정보판이 낡음"
    # 잠든 탭(알림을 못 받음)이 설정을 바꾸거나 사진을 찍어도 안 사라짐, 같은 생물은 횟수가 더해짐
    A.evaluate("()=>{window.__mute=1}"); y = B.evaluate(SHOT, {}); B.evaluate(SHOT, {"id": x}); B.evaluate("()=>{save.score-=3;save.scared++;persist()}")
    assert not A.evaluate("(i)=>!!save.dex[i]", y)
    z = A.evaluate(SHOT, {"not": [x, y]}); A.evaluate(SHOT, {"id": x}); A.evaluate("()=>{save.score-=2;persist()}"); A.wait_for_timeout(300)
    s = stored(A, "너구리"); assert set(s["dex"]) >= {str(x), str(y), str(z)} and s["dex"][str(x)]["n"] == 3 and s["scared"] == s0["scared"] + 1 and s["score"] == s0["score"] - 5 - 2 * (s["flowerSteps"] - s0["flowerSteps"]), (s0, s) # 5점은 직접 깎은 것, 2점씩은 옮겨 선 자리의 꽃을 밟은 것
    m = list(s["missions"].values())[0]; assert len(m["photos"]) == 5, m["photos"]
    raw = A.evaluate("()=>localStorage.getItem(saveKey())"); A.wait_for_timeout(800); assert raw == A.evaluate("()=>localStorage.getItem(saveKey())"), "두 탭이 서로 계속 다시 씀"
    # 기록 지우기: 잠든 탭이 다시 저장해도 되살아나지 않음
    A.evaluate("()=>openDex()"); B.evaluate("()=>resetExplore()"); A.evaluate("()=>{save.mini=!save.mini;persist()}"); s = stored(A, "너구리"); assert s["dex"] == {} and s["score"] == 100, s["dex"]
    A.wait_for_timeout(200); assert A.evaluate("()=>Object.keys(save.dex).length") == 0 and "0/" in A.inner_text("#modalBox h2"), "열린 도감이 낡음"
    # 거꾸로: 옛 화면(합치기를 모르는 예전 게임)이 지운 기록을 통째로 다시 써도 되돌림
    old = dict(s); old.pop("gen"); old["dex"] = {"1": {"n": 1, "stars": 1, "seasons": ["봄"]}}; A.evaluate("()=>{window.__mute=0}")
    B.evaluate("(v)=>localStorage.setItem(saveKey(), v)", json.dumps(old)); A.wait_for_timeout(300); assert stored(A, "너구리")["dex"] == {}
    n = B.evaluate(SHOT, {}); A.wait_for_timeout(300); assert A.evaluate("()=>Object.keys(save.dex)") == [str(n)]
    # 돌아왔을 때(pageshow)도 읽음
    A.evaluate("()=>{window.__mute=1}"); n2 = B.evaluate(SHOT, {}); A.evaluate("()=>{window.__mute=0;dispatchEvent(new Event('pageshow'))}"); assert A.evaluate("(i)=>!!save.dex[i]", n2)
    # 수업 기록
    C = page(c, cls("k1"), who="너구리"); C.wait_for_timeout(500); A.evaluate("()=>{save.audio=!save.audio;persist()}"); assert "k1" in stored(A, "너구리")["sessions"]
    # 예전 형식 그대로 읽기
    today = A.evaluate("()=>todayStr()")
    leg = {"tod": "낮", "dex": {"1": {"stars": 2, "n": 4, "month": 5, "seasons": ["봄"], "obs": True}}, "month": 5, "scared": 1, "flowerSteps": 0, "score": 97, "seenIntro": True, "tutDone": True, "zone": "wetland", "missionsDone": 2,
           "mission": {"key": today + "|5|낮|lake", "items": [{"id": "obs", "icon": "?", "text": "q", "goal": 3}, {"id": "stars", "icon": "s", "text": "s", "goal": 2}], "done": [False, True], "photos": [{"z": "wetland", "id": 1, "stars": 3}], "calm": [1], "obs0": 0, "beh0": 0, "scared0": 1, "all": False}}
    A.evaluate("([v])=>{localStorage.setItem('ilsan-wetland-v2:p:삵',v);useProfile('삵');goZone(0,null,true)}", [json.dumps(leg)]); A.wait_for_timeout(300)
    r = A.evaluate("()=>{persist();const m=curMission();return [save.dex[1].n,save.score,m.done,missionProgress(m,m.items[0]),save.missionsDone,soloMis()]}"); assert r == [4, 97, [False, True], 1, 2, 1], r
    assert "mission" not in stored(A, "삵"); c.close()

def t1b(b):
    """같은 동물로 두 창: 장소·달·시간대가 달라도 빈 미션을 서로 지우고 만들며 끝없이 저장하지 않음"""
    c = new_ctx(b); A = page(c, who="너구리"); B = page(c); B.wait_for_timeout(500)
    for pg in (A, B): pg.evaluate("()=>{window.__n=0;const o=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k===saveKey())__n++;return o.call(this,k,v)};Object.defineProperty(document,'hidden',{get:()=>false})}")
    for mv in ("()=>goZone(zoneIndex('masang'),null,true)", "()=>{save.month=10;persist();spawnAll()}", "()=>{save.tod='저녁';persist();spawnAll()}", "()=>goZone(1,null,true)"):
        B.evaluate(mv); B.wait_for_timeout(1500); n = [pg.evaluate("()=>__n") for pg in (A, B)]; B.wait_for_timeout(3000); m = [pg.evaluate("()=>__n") for pg in (A, B)]
        assert n == m and sum(m) < 25, f"저장이 멈추지 않음 {n} → {m}"; assert A.is_visible("#missionBtn") and B.is_visible("#missionBtn"), "미션 단추가 사라짐"
    print("   저장 횟수(멈춘 뒤)", m)
    x = A.evaluate(SHOT, {}); A.wait_for_timeout(400); assert A.evaluate("()=>curMission().photos.length") == 1 and B.evaluate("(i)=>!!save.dex[i]", x); B.evaluate("()=>goZone(2,null,true)"); B.wait_for_timeout(500); assert A.evaluate("()=>curMission().photos.length") == 1; c.close()

def t2(b):
    c = new_ctx(b); pg = page(c, cls("k2"), who="연어"); pg.evaluate("()=>fieldTest()")
    ch = pick(pg); pg.evaluate("()=>{session().endsAt=Date.now()-1}"); pg.wait_for_timeout(900); assert title(pg) == "", "카메라를 켜 둔 동안 결과 창이 뜸"
    ch.set_files(JPG); pg.wait_for_selector(".fpick"); pg.wait_for_timeout(900); assert "무엇을" in title(pg), title(pg)
    pg.click(".fpick [data-sp='11']"); pg.wait_for_timeout(1200); assert pg.evaluate("()=>field.pins.length") == 1; assert "탐험 끝" in title(pg), title(pg)
    pg.reload(); pg.wait_for_timeout(600); start(pg, "연어"); pg.wait_for_timeout(900); assert "탐험 끝" in title(pg), "새로 고침하니 결과를 못 봄"
    pg.click(".mclose"); pg.wait_for_timeout(700); assert title(pg) == ""
    pg.reload(); pg.wait_for_timeout(600); start(pg, "연어"); pg.wait_for_timeout(900); assert title(pg) == "", "본 결과가 또 나옴"
    # 찍지 않고 닫으면 결과가 나옴
    pg2 = page(c, cls("k2b"), who="연어"); pg2.evaluate("()=>fieldTest()"); pick(pg2); pg2.evaluate("()=>{session().endsAt=Date.now()-1;persist();fieldCam.dispatchEvent(new Event('cancel'))}"); pg2.wait_for_timeout(700); assert "탐험 끝" in title(pg2); c.close()

def t2b(b):
    """튜토리얼 중에 수업 시간이 끝나면 알맞은 안내, 튜토리얼이 끝나면 결과"""
    c = new_ctx(b); pg = page(c, cls("k2t"), who="연어"); pg.wait_for_timeout(600); pg.evaluate("()=>startTutorial()"); pg.wait_for_timeout(400); pg.evaluate("()=>{session().endsAt=Date.now()-1;persist()}"); pg.wait_for_timeout(900)
    s = pg.inner_text("#chips"); assert "튜토리얼이 끝나면 결과가 나와요" in s and "창을 닫으면" not in s and title(pg) == "", s
    pg.evaluate("()=>endTutorial(true)"); pg.wait_for_timeout(1200); assert "탐험 끝" in title(pg), title(pg); c.close()

def t3_4(b):
    c = new_ctx(b); pg = page(c, who="나비"); pg.evaluate("()=>fieldTest()"); pick(pg).set_files(JPG); pg.wait_for_selector(".fpick")
    pg.mouse.click(5, 400); pg.wait_for_timeout(200); assert "무엇을" in title(pg) and not pg.query_selector("#fpDrop"), "바깥 누르기로 닫힘"
    for act in (lambda: pg.click(".mclose"), lambda: pg.keyboard.press("Escape"), lambda: pg.click("#fpCancel")):
        act(); pg.wait_for_timeout(100); assert pg.is_visible("#fpDrop") and "무엇을" in title(pg); pg.screenshot(path=OUT + "/fix3.png"); pg.click("#fpStay")
    # 4: 저장이 끝나기 전에 여러 번
    pg.evaluate("()=>{for(const i of [11,11,1]) document.querySelector(`.fpick [data-sp='${i}']`).click()}"); pg.wait_for_timeout(800)
    assert pg.evaluate("()=>field.pins.length") == 1 and pg.evaluate("()=>fdbDo('readonly',(s)=>s.count())") == 1, "두 장 저장됨"
    pick(pg).set_files(JPG); pg.wait_for_selector(".fpick"); pg.click("#fpCancel"); pg.click("#fpDrop"); pg.wait_for_timeout(300); assert title(pg) == "" and pg.evaluate("()=>field.pins.length") == 1
    pg.evaluate("()=>openRecord()"); pg.mouse.click(5, 5); pg.wait_for_timeout(100); assert title(pg) == "", "보통 창이 바깥 누르기로 안 닫힘"; c.close()

PUT = """async(L)=>{ const blob=await new Promise(r=>{const c=document.createElement('canvas');c.width=c.height=20;c.toBlob(r,'image/jpeg')});
  for(const [id,sheet,t,bad] of L) await fdbDo('readwrite',(s)=>s.put({id,who:profile,t,sp:11,blob:bad?'깨짐':blob,lat:null,lon:null,acc:null,zone:null,send:true,sent:0,sheet,tag:profile,label:''})); }"""
def t5(b):
    c = new_ctx(b); pg = page(c, who="산양"); sent.clear(); net.update(mode="ok", dead=(SID,), refuse=("no1",))
    pg.evaluate(PUT, [["old1", SID, 1], ["old2", SID, 2], ["broken", SID2, 3, 1], ["no1", SID2, 4], ["new1", SID2, 5], ["new2", SID2, 6]])
    pg.evaluate("()=>fieldFlush()"); assert [r for s, r in sent] == ["old1", "no1", "new1", "new2"], sent
    sent.clear(); pg.evaluate("()=>fieldFlush()"); assert sent == [], "실패한 사진을 곧바로 또 보냄"
    net.update(dead=(), refuse=()); pg.evaluate("()=>{for(const w of Object.values(fieldQ.bad)) w.until=Date.now()-1; return fieldFlush()}"); assert sorted(r for s, r in sent) == ["no1", "old1", "old2"], sent
    assert pg.evaluate("()=>fieldQ.left") == 1
    # 인터넷이 아예 없음: 사진 12장이어도 시트 두 곳까지만 해 보고 멈춤
    net.update(mode="down"); pg.evaluate(PUT, [[f"d{i}", [SID, SID2, SID3][i % 3], 10 + i] for i in range(12)]); sent.clear(); pg.evaluate("()=>fieldFlush()"); assert len(sent) == 2, sent
    net.update(mode="ok"); sent.clear(); pg.evaluate("()=>{dispatchEvent(new Event('online'))}"); pg.wait_for_timeout(1500); assert len(sent) == 12, len(sent); c.close()

def t6(b):
    c = new_ctx(b, permissions=["geolocation"], geolocation={"latitude": 37.0, "longitude": 126.0}); net.update(mode="ok", dead=(), refuse=()); sent.clear()
    pg = page(c, cls("k6", SID), who="연어"); pg.click("#menuBtn"); pg.click("[data-act='field']"); assert "선생님 구글 시트" in pg.inner_text("#modalBox"); pg.click("#fieldYes"); pg.wait_for_timeout(200); assert pg.evaluate("()=>sendOn()&&field.on")
    pg.evaluate("()=>openWho(false)"); start(pg, "거북"); assert not pg.evaluate("()=>field.on||sendOn()"), "첫 학생의 선택을 그대로 씀"
    pg.evaluate("()=>fieldTest()"); pick(pg).set_files(JPG); pg.wait_for_selector(".fpick"); assert not pg.query_selector("#fpSend"); pg.click(".fpick [data-sp='11']"); pg.wait_for_timeout(600); pg.evaluate("()=>fieldStop()")
    pg.click("#menuBtn"); pg.click("[data-act='field']"); assert "선생님 구글 시트" in pg.inner_text("#modalBox"), "두 번째 학생에게 안내가 안 나옴"; pg.check("#sendOff"); pg.click("#fieldYes"); pg.wait_for_timeout(200); assert not pg.evaluate("()=>sendOn()"); assert sent == []
    # 나중에 바꾸기(내 현장 기록 안)
    pg.evaluate("()=>openFieldRecords()"); pg.screenshot(path=OUT + "/fix6.png"); pg.click("#frSet"); pg.uncheck("#sendOff"); pg.click("#fieldYes"); pg.wait_for_timeout(200); assert pg.evaluate("()=>sendOn()")
    # 보내지 않기로 바꾸면 줄 서 있던 사진도 안 보냄
    net.update(mode="down"); pg.evaluate("()=>{closeModal();fieldStop();fieldTest()}"); pick(pg).set_files(JPG); pg.wait_for_selector("#fpSend"); pg.click(".fpick [data-sp='1']"); pg.wait_for_timeout(700); assert len(sent) == 1
    pg.evaluate("()=>openFieldRecords()"); pg.click("#frSet"); pg.check("#sendOff"); pg.click("#fieldYes"); pg.wait_for_timeout(400); net.update(mode="ok"); pg.evaluate("()=>fieldFlush(true)"); assert len(sent) == 1, "거절한 뒤에 보냄"
    pg.evaluate("()=>useProfile('연어')"); assert pg.evaluate("()=>sendOn()"), "첫 학생의 선택이 바뀜"
    # 예전 기록(수업마다 하나)은 그 동물에게만
    pg.evaluate("()=>{localStorage.removeItem(SEND_KEY());localStorage.setItem(SEND_OLD(),JSON.stringify({on:true,tag:'연어'}))}"); assert pg.evaluate("()=>sendOn()"); pg.evaluate("()=>useProfile('삵')"); assert not pg.evaluate("()=>sendCfg()"); c.close()

def t7_8_9(b):
    c = new_ctx(b, permissions=["geolocation"], geolocation={"latitude": 37.0, "longitude": 126.0}); pg = page(c, who="독수리"); pg.evaluate("()=>fieldStart()"); pg.wait_for_timeout(300); pg.evaluate("()=>startTutorial()"); pg.wait_for_timeout(400)
    assert not pg.evaluate("()=>field.on||document.body.classList.contains('fieldgps')"); x = pg.evaluate("()=>player.x"); pg.click("#tutNext"); pg.keyboard.down("ArrowRight"); pg.wait_for_timeout(700); pg.keyboard.up("ArrowRight"); assert pg.evaluate("()=>player.x") != x
    pg.evaluate("()=>{endTutorial(true);fieldTest();openWho(false)}"); start(pg, "코알라", False); assert pg.evaluate("()=>!!tut&&!field.on&&!document.body.classList.contains('field')"), "처음 쓰는 동물로 바꿔도 현장 모드가 남음"
    # 8
    for mv in ("()=>{save.month=1;spawnAll()}", "()=>goZone(zoneIndex('jeongbal'),null,true)", "()=>goZone(0,null,true)"):
        pg.evaluate("()=>{tutGo(3)}"); pg.evaluate(mv); pg.wait_for_timeout(600); assert pg.evaluate("()=>!!tut.target&&creatures.includes(tut.target)"), "목표가 없음 " + mv
        pg.evaluate("()=>{const c=tut.target;pinned=null;for(let r=20;r<95;r+=3)for(let a=0;a<6.28;a+=.2){const x=c.x+Math.cos(a)*r,y=c.y+Math.sin(a)*r;if(canStand(x,y)){player.x=x;player.y=y;player.fx=(c.x-x)/r;player.fy=(c.y-y)/r;return}}}"); pg.wait_for_timeout(600); assert pg.evaluate("()=>tut.i") == 4, "화살표 단계가 안 끝남"
    pg.evaluate("()=>tutGo(7)"); pg.evaluate("()=>goZone(1,null,true)"); pg.wait_for_timeout(500); assert pg.evaluate("()=>tut.target.sp.cat") != "식물"; c.close()
    # 9
    c = new_ctx(b); pg = page(c); pg.dispatch_event(".places button:has-text('마상근린공원')", "click"); start(pg, "상괭이", False); assert pg.evaluate("()=>ZONES[ZI].tut&&!!tut")
    pg.reload(); pg.wait_for_timeout(700); assert pg.evaluate("()=>!!tut&&ZONES[ZI].tut"), "다시 열었더니 튜토리얼이 없음"; pg.evaluate("()=>startTutorial()"); pg.evaluate("()=>endTutorial(false)"); pg.wait_for_timeout(400)
    assert pg.evaluate("()=>ZONES[ZI].key") == "masang" and can_play(pg)
    pg.evaluate("()=>startTutorial()"); pg.reload(); pg.wait_for_timeout(600); assert pg.evaluate("()=>!tut&&ZONES[ZI].key") == "masang", "메뉴로 다시 본 튜토리얼을 닫으면 학교에 남음"; c.close()

def t7b(b):
    """튜토리얼 중에는 현장 모드를 켜는 길이 모두 막힘"""
    c = new_ctx(b, has_touch=True, is_mobile=True, permissions=["geolocation"], geolocation={"latitude": 37.0, "longitude": 126.0}); pg = page(c, cls("k7", SID), who="독수리"); pg.evaluate("()=>startTutorial()"); pg.wait_for_timeout(400)
    for go in ("()=>document.querySelector('[data-act=fieldtest]').click()", "()=>document.getElementById('fieldBtn').click()", "()=>fieldStart()", "()=>fieldTest()"):
        pg.evaluate("()=>{toastEl.textContent=''}"); pg.evaluate(go); pg.wait_for_timeout(150); assert not pg.evaluate("()=>field.on") and title(pg) == "" and "튜토리얼을 마친 뒤" in pg.inner_text("#toast"), go
    # 시험하기를 누른 채로도 '화살표 따라가기 → 사진 찍기'가 실제 순서대로 끝남(진짜 카메라가 열리면 안 됨)
    cam = []; pg.on("filechooser", lambda f: cam.append(1))
    pg.evaluate("()=>{tutGo(3);document.querySelector('[data-act=fieldtest]').click()}"); pg.evaluate("()=>{const c=tut.target;for(let r=20;r<95;r+=3)for(let a=0;a<6.28;a+=.2){const x=c.x+Math.cos(a)*r,y=c.y+Math.sin(a)*r;if(canStand(x,y)){player.x=x;player.y=y;player.fx=(c.x-x)/r;player.fy=(c.y-y)/r;pinned=c;return}}}"); pg.wait_for_timeout(700); assert pg.evaluate("()=>tut.i") == 4, "화살표 단계가 안 끝남"
    pg.evaluate("()=>menu.classList.remove('open')"); pg.tap("#shootBtn"); pg.wait_for_timeout(1500); pg.evaluate("()=>closeModal()"); pg.wait_for_timeout(600); assert not cam and pg.evaluate("()=>tut.i") == 5, "사진 단계가 안 끝남"
    pg.evaluate("()=>endTutorial(true)"); pg.wait_for_timeout(300); pg.evaluate("()=>fieldTest()"); assert pg.evaluate("()=>field.on"); c.close()

def t10(b):
    c = new_ctx(b); pg = page(c, cls("k10"), who="삵"); pg.wait_for_timeout(400); pg.evaluate(SHOT, {}); pg.evaluate("()=>{save.heroHat=2;save.audio=false;persist()}"); end = pg.evaluate("()=>session().endsAt")
    pg.evaluate("()=>openReset()"); pg.screenshot(path=OUT + "/fix10.png"); pg.click("#doReset"); pg.wait_for_timeout(500)
    r = pg.evaluate("()=>[Object.keys(save.dex).length,save.score,save.tutDone,save.heroHat,save.audio,session().endsAt,!!curMission()]"); assert r == [0, 100, True, 2, False, end, True], r; assert can_play(pg)
    x = pg.evaluate(SHOT, {}); assert pg.evaluate("()=>sessionResult().got.map(s=>s.id)") == [x]; c.close()
    c = new_ctx(b); pg = page(c, who="삵"); pg.evaluate("()=>resetExplore()"); pg.wait_for_timeout(400); assert can_play(pg); c.close()

def t11(b):
    """17곳 × 12달 × 3시간대: 실제로 생물을 놓아 보고, 나올 수 있는 모든 미션을 그 생물만으로 해낼 수 있는지"""
    c = new_ctx(b); pg = page(c, who="삵"); pg.evaluate("()=>{requestAnimationFrame=()=>0;missionUi=()=>{}}"); n = 0; bad = []
    keys = pg.evaluate("()=>ZONES.map(z=>z.far?[z.key]:null).filter(Boolean)") + [pg.evaluate("()=>ZONES.filter(z=>!z.far).map(z=>z.key)")]
    for ks in keys:
        got = {}
        for k in ks:
            for mt, ids in pg.evaluate("""(k)=>{ goZone(zoneIndex(k),null,true); const out={}, reach=reachMap();
              for(const m of [12,1,2,3,4,5,6,7,8,9,10,11]) for(const t of TODS){ save.month=m; save.tod=t; const ok=new Set();
                { spawnAll(); /* 한 번만 놓아 봄: 운이 나빠도 해낼 수 있어야 함 */ for(const c of creatures){ if(ok.has(c.sp.id)) continue; const R=Math.min(PHOTO_R,visR(c))-4, q=Math.ceil(R/T), cx=Math.floor(c.hx/T), cy=Math.floor(c.hy/T);
                  for(let y=cy-q;y<=cy+q&&!ok.has(c.sp.id);y++)for(let x=cx-q;x<=cx+q;x++) if(x>=0&&y>=0&&x<MW&&y<MH&&reach[y*MW+x]&&Math.hypot((x+.5)*T-c.hx,(y+.5)*T-c.hy)<R){ ok.add(c.sp.id); break; } } }
                out[m+"|"+t]=[...ok]; } return out; }""", k).items(): got.setdefault(mt, set()).update(ids)
        for mt, ids in got.items():
            m, t = mt.split("|")
            r = pg.evaluate("""([m,t,ids,zs])=>{ save.month=+m; save.tod=t; const S=SPECIES.filter(s=>ids.includes(s.id)), act=SPECIES.filter(s=>activeNow(s)&&(typeof placeLives==='function'?placeLives(s):true)), bad=[]; let n=0;
              const M={photos:S.map(s=>({id:s.id,stars:3,z:zs[0]})).concat(zs.map(z=>({id:S[0].id,stars:3,z}))),calm:ids,obs:S.filter(s=>s.quiz).length,beh:S.reduce((q,s)=>q+behSpecial(s).length,0)};
              for(const d of MISSION_DEFS){ for(let k=0;k<(d.id==='pair'?40:1);k++){ missionRand=()=>k/40; const it=d.make(act); if(!it) continue; n++; if(d.prog(M,it)<it.goal) bad.push(d.id+(it.arg||'')); } }
              const st=placeStar(); if(st){ n++; if(!ids.includes(st.id)) bad.push('place '+st.name); } return [n,[...new Set(bad)]]; }""", [m, t, list(ids), ks])
            n += r[0]; bad += [f"{ks[0]} {mt} {x}" for x in r[1]]
    # 걸어 들어갔을 때 나온 종은 모두 길에서 찍을 수 있는 자리에 한 마리 이상(못 걷는 곳이 많은 구역을 여러 번)
    bad += pg.evaluate("""()=>{const bad=[]; for(const k of ['daehwa','angok','wetland','flower']){ goZone(zoneIndex(k),null,true); const reach=reachMap();
      for(const m of [1,4,6,8,10])for(const t of TODS)for(let i=0;i<4;i++){ save.month=m;save.tod=t;spawnAll(); const ok={};
        for(const c of creatures){ const R=Math.min(PHOTO_R,visR(c))-4; let v=ok[c.sp.name]||false; for(let y=0;y<MH&&!v;y++){ if(Math.abs((y+.5)*T-c.hy)>R) continue; for(let x=0;x<MW;x++) if(reach[y*MW+x]&&Math.hypot((x+.5)*T-c.hx,(y+.5)*T-c.hy)<R){v=true;break;} } ok[c.sp.name]=v; }
        for(const s in ok) if(!ok[s]) bad.push(k+' 닿지 않음 '+s); } } return bad; }""")
    print("   미션", n, "개 확인, 해낼 수 없는 것", len(bad), bad[:12]); assert not bad; c.close()

def t12(b):
    c = new_ctx(b); pg = page(c, who="눈표범"); pg.evaluate("()=>soloStart(10)")
    r = pg.evaluate("""()=>{ const key=missionKey(), m=curMission(); m.done=m.done.map((v,i)=>i===0); save.misTotal=1; persist(); const a=soloScore().mis;
      goZone(zoneIndex('jeongbal'),null,true); missionEnsure(); const b=[soloScore().mis,curMission().done.some(Boolean)]; save.tod='저녁'; missionEnsure(); save.tod='낮'; goZone(0,null,true); missionEnsure(); return [a,b,missionKey()===key,curMission().done,soloScore().mis,resultPayload().mi,Object.keys(save.missions).length]; }"""); assert r[0] == 1 and r[1] == [1, False] and r[2] and r[3][0] is True and r[4] == 1 and r[5] == 1, r
    # 모두 끝낸 미션은 다녀와도 한 번만 셈
    r = pg.evaluate("""()=>{ const m=curMission(); m.items=[{id:'calm',text:'x',goal:0},{id:'calm',text:'y',goal:0}]; m.done=[false,false]; missionCheck(); const a=save.missionsDone; goZone(1,null,true); goZone(zoneIndex('masang'),null,true); missionEnsure(); goZone(0,null,true); missionCheck(); return [a,save.missionsDone]; }"""); assert r == [1, 1], r
    # 다른 장소에서 푼 질문은 여기 미션에 안 셈 + 지난 날짜는 정리
    r = pg.evaluate("""()=>{ save.missions['2026-1-1|5|낮|lake']={t:Date.now()-5*864e5,items:[],done:[true],photos:[],calm:[],obs:0,beh:0,all:true}; persist(); goZone(zoneIndex('sesol'),null,true); missionAdd('obs'); persist(); goZone(zoneIndex('angok'),null,true); missionEnsure(); const o=curMission().obs; goZone(zoneIndex('sesol'),null,true); return [o,curMission().obs,'2026-1-1|5|낮|lake' in JSON.parse(localStorage.getItem(saveKey())).missions]; }"""); assert r == [0, 1, False], r
    c.close(); c = new_ctx(b); pg = page(c, cls("k12"), who="삵"); pg.wait_for_timeout(400)
    r = pg.evaluate("()=>{ const m=missionEnsure(); m.done[0]=true; persist(); goZone(zoneIndex('masang'),null,true); missionEnsure(); session().endsAt=Date.now()-1; sessionTick(); return [box.innerText.includes('1 / '),resultPayload().mi]; }"); assert r == [True, 1], r; c.close()

def t13(b):
    c = new_ctx(b); pg = page(c, who="삵"); url = pg.evaluate("()=>resultURL()").split("#")[1]
    for h in ("#" + url, "#export=wetland&ani=%EC%82%B5"):
        q = c.new_page(); q.goto(URL + h); q.wait_for_timeout(900); assert title(q); q.locator("#modalBox .btnrow button:has-text('닫기')").click(); q.wait_for_timeout(300); assert q.is_visible(".anis"), "탐험가 고르기가 안 나옴"; start(q, "나비"); x = q.evaluate(SHOT, {}); assert str(x) in stored(q, "나비")["dex"]; q.close()
    c.close()

def t14(b):
    c = b.new_context(viewport={"width": 390, "height": 760}); pg = c.new_page(); pg.goto(URL); pg.wait_for_function("()=>window.__game"); start(pg, "삵"); pg.evaluate("()=>navigator.serviceWorker.ready"); pg.wait_for_timeout(500)
    cdp = c.new_cdp_session(pg); cdp.send("Storage.overrideQuotaForOrigin", {"origin": URL[:-1], "quotaSize": 6 * 1024 * 1024})
    pg.evaluate("()=>openOffline()"); pg.wait_for_selector("#offGo"); pg.click("#offGo"); pg.wait_for_function("()=>!document.querySelector('#offGo').disabled", timeout=90000); m = pg.inner_text("#offMsg"); print("   모자랄 때:", m, pg.inner_text("#offN")); assert "저장 공간이 모자라" in m
    cdp.send("Storage.overrideQuotaForOrigin", {"origin": URL[:-1]}); pg.click("#offGo"); pg.wait_for_function("()=>!document.querySelector('#offGo').disabled", timeout=90000); m = pg.inner_text("#offMsg"); print("   넉넉할 때:", m, pg.inner_text("#offN")); assert "준비 끝" in m
    c.set_offline(True); assert pg.evaluate("()=>fetch('stickers/ani/3.webp').then(r=>r.ok)"), "23: 동물 그림이 저장 안 됨"; c.close()

def t14b(b):
    """느린 인터넷: 큰 음악이 7초 넘게 조금씩 내려와도 '저장 공간이 모자라'가 아님. 멈춘 파일은 끝없이 기다리지 않음"""
    import http.server, threading, functools
    slow = {"hang": False}
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def copyfile(self, src, dst):
            try:
                if "/music/" not in self.path: return super().copyfile(src, dst)
                d = src.read(); n = len(d) // 8 + 1
                for i in range(0, len(d), n):
                    if slow["hang"] and i and "winter" in self.path: time.sleep(15); return
                    dst.write(d[i:i + n]); dst.flush(); time.sleep(1.2)
            except OSError: pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", PORT2), functools.partial(H, directory=ROOT)); s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        for hang in (False, True):
            slow["hang"] = hang; c = b.new_context(viewport={"width": 390, "height": 760}); pg = c.new_page()
            if hang: pg.route(f"http://127.0.0.1:{PORT2}/", lambda r: (lambda q: r.fulfill(response=q, body=q.text().replace("const OFF_STALL = 30000", "const OFF_STALL = 4000")))(r.fetch()))
            pg.goto(f"http://127.0.0.1:{PORT2}/"); pg.wait_for_function("()=>window.__game"); pg.evaluate("()=>{useProfile('삵');save.tutDone=true;save.music=false;closeModal()}"); pg.evaluate("()=>navigator.serviceWorker.ready"); pg.wait_for_timeout(500)
            t0 = time.time(); pg.evaluate("()=>openOffline()"); pg.wait_for_selector("#offGo"); pg.click("#offGo"); pg.wait_for_function("()=>!document.querySelector('#offGo').disabled", timeout=100000); m = pg.inner_text("#offMsg"); print("   멈춤:" if hang else "   느림:", m, f"{time.time() - t0:.0f}초")
            assert ("1개를 못 받았어요" if hang else "준비 끝") in m; c.close()
    finally: s.shutdown()

def t15(b):
    c = new_ctx(b); pg = page(c, who="삵"); pg.evaluate("()=>{fieldTest(); const p=IDBObjectStore.prototype.put; window.__p=p; IDBObjectStore.prototype.put=function(v){const r=p.call(this,v);this.transaction.abort();return r}}")
    pick(pg).set_files(JPG); pg.wait_for_selector(".fpick"); pg.click(".fpick [data-sp='11']"); pg.wait_for_timeout(500); assert "저장 공간이 부족" in pg.inner_text("#toast"), pg.inner_text("#toast"); assert "무엇을" in title(pg)
    pg.evaluate("()=>{IDBObjectStore.prototype.put=window.__p}"); pg.click(".fpick [data-sp='11']"); pg.wait_for_timeout(500); assert pg.evaluate("()=>field.pins.length") == 1; c.close()

def t17_18(b):
    c = new_ctx(b); pg = page(c, who="삵"); pg.evaluate("()=>{goZone(zoneIndex('jeongbal'),null,true);openWho(false)}"); on = "()=>document.querySelector('.places .on').innerText"
    for who, exp in (("나비", "일산호수공원"), ("삵", "정발산공원"), ("나비", "일산호수공원")): pg.click(f".anis button[data-a='{who}']"); assert exp in pg.evaluate(on), (who, pg.evaluate(on))
    start(pg, "나비"); assert pg.evaluate("()=>ZONES[ZI].key") == "wetland"
    pg.evaluate("()=>openWho(false)"); pg.dispatch_event(".places button:has-text('성라공원')", "click"); pg.click(".anis button[data-a='삵']"); assert "성라" in pg.evaluate(on), "고른 장소가 바뀜"; start(pg, "삵"); assert pg.evaluate("()=>ZONES[ZI].key") == "seongra"
    r = pg.evaluate("()=>{field.on=true;field.goal={x:5,y:5,t:-99};goZone(1,null,true);const p=[player.x,player.y];update(.016);field.on=false;return [field.goal,Math.hypot(player.x-p[0],player.y-p[1])]}"); assert r[0] is None and r[1] < 3, r; c.close()

def t19_20(b):
    c = new_ctx(b); pg = page(c); n = []; st = {"ok": False}
    pg.route("**/music/*", lambda r: (n.append(1), r.continue_() if st["ok"] else r.abort())); start(pg, "삵"); pg.mouse.click(200, 300); pg.wait_for_timeout(800); assert len(n) == 1, n
    st["ok"] = True; pg.evaluate("()=>{music.wait=Math.min(music.wait,Date.now()+300)}"); pg.wait_for_timeout(4500); v = pg.evaluate("()=>[!!music.el&&!music.el.paused,music.el&&music.el.volume]"); assert len(n) == 2 and v[0] and v[1] > .25, (n, v)
    pg.evaluate("()=>{openDex()}"); pg.wait_for_timeout(3000); w = pg.evaluate("()=>music.el.volume"); print("   음악 크기", round(v[1], 2), "→", round(w, 2)); assert w < .16
    pg.evaluate("()=>{closeModal();let q;for(let y=0;y<MH&&!q;y++)for(let x=0;x<MW;x++)if(WALK.has(ROWS[y][x])&&nearChars(x,y,'DWs',1)){q=[x,y];break}player.x=(q[0]+.5)*T;player.y=(q[1]+.5)*T}"); pg.wait_for_timeout(2500); g = pg.evaluate("()=>ambGain.gain.value"); pg.evaluate("()=>openRecord()"); pg.wait_for_timeout(2500); h = pg.evaluate("()=>ambGain.gain.value"); print("   물소리", round(g, 3), "→", round(h, 3)); assert g > .02 and h < g / 4; c.close()

def t21(b):
    c = new_ctx(b); pg = page(c, who="삵"); pg.wait_for_timeout(3000); pg.evaluate("()=>{window.__s=Storage.prototype.setItem;Storage.prototype.setItem=()=>{throw new Error('quota')};window.__t=[];const o=toast;toast=(m,w)=>{__t.push(m);o(m,w)}}")
    x = pg.evaluate(SHOT, {}); pg.wait_for_timeout(3500); pg.evaluate("()=>persist()"); pg.wait_for_timeout(3500); assert len([m for m in pg.evaluate("()=>__t") if "저장하지 못했어요" in m]) == 1
    pg.evaluate("()=>{Storage.prototype.setItem=__s}"); y = pg.evaluate(SHOT, {}); assert {str(x), str(y)} <= set(stored(pg, "삵")["dex"]), "저장이 다시 되는데 앞 사진이 빠짐"; c.close()

def t22(b):
    c = new_ctx(b); pg = page(c, who="삵")
    r = pg.evaluate("""()=>{ const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)), cnt=(n,m,h)=>{const s=spByName(n),c=smSpTree(s,m),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data,[r,g,b]=hex(h);let k=0;for(let i=0;i<d.length;i+=4)if(d[i+3]>250&&Math.abs(d[i]-r)+Math.abs(d[i+1]-g)+Math.abs(d[i+2]-b)<6)k++;return k>60;};
      const out={}; for(const [n,h] of [['양버즘나무','#7a5a3a'],['오리나무','#5a3a2a'],['팥배나무','#d8282a'],['감나무','#e8601a']]) out[n]=[12,1,2,3].filter(m=>cnt(n,m,h));
      const S=document.createElement('canvas');S.width=960;S.height=300;const g=S.getContext('2d');g.fillStyle='#e8eef0';g.fillRect(0,0,960,300);['양버즘나무','오리나무','팥배나무','감나무'].forEach((n,i)=>g.drawImage(smSpTree(spByName(n),12),i*240,0)); window.__sheet=S.toDataURL(); return out; }""")
    import base64; open(OUT + "/fix22.png", "wb").write(base64.b64decode(pg.evaluate("()=>__sheet").split(",")[1])); assert r == {"양버즘나무": [12, 1, 2, 3], "오리나무": [12, 1, 2, 3], "팥배나무": [12], "감나무": [12]}, r; c.close()

def t24(b):
    c = new_ctx(b); pg = page(c, who="삵")
    r = pg.evaluate("()=>{ const a=resultPayload(), D=864e5; inboxAdd(a); inboxAdd({...a,d:a.d+1,s:50}); inboxAdd({...a,d:a.d-D}); inboxAdd({...a,p:'나비'}); inboxAdd({...a,c:'x',d:1}); inboxAdd({...a,c:'x',d:2}); return inboxList().map(x=>[x.p,x.c,x.s]); }"); assert len(r) == 5 and ["삵", "", 50] in r, r; c.close()

def t24b(b):
    """같은 동물이어도 다른 기기는 두 줄, 같은 기기는 한 줄, 예전 QR(값 없음)도 읽힘"""
    c1, c2, t = new_ctx(b), new_ctx(b), new_ctx(b); A, B = page(c1, who="너구리"), page(c2, who="너구리"); T_ = page(t, who="삵")
    def scan(pg, url=None):
        url = url or pg.evaluate("()=>resultURL()"); q = t.new_page(); q.goto(URL + "#" + url.split("#")[1]); q.wait_for_timeout(500); assert "결과를 받았어요" in title(q), title(q); q.close(); return url
    rows = lambda: T_.evaluate("()=>inboxList().map(x=>x.p+x.k)")
    scan(A); A.evaluate(SHOT, {}); scan(A); assert len(rows()) == 1, rows()
    A.reload(); A.wait_for_timeout(500); scan(A); assert len(rows()) == 1, "새로 고침 뒤 기기 값이 바뀜"
    scan(B); assert len(rows()) == 2, rows()
    A.evaluate("()=>useProfile('나비')"); u = scan(A); assert len(rows()) == 3, rows()
    k = A.evaluate("()=>deviceKey()"); assert len(k) == 5 and len(u.split("#r=")[1]) - len(A.evaluate("()=>b64u(JSON.stringify({...resultPayload(),k:undefined}))")) < 20
    old = lambda pg: "#r=" + pg.evaluate("()=>{useProfile('너구리');const r=resultPayload();delete r.k;return b64u(JSON.stringify(r))}")
    o = old(A); scan(A, o); assert len(rows()) == 4, "예전 QR이 다른 학생 것을 지움"; scan(A, o); assert len(rows()) == 4, "똑같은 QR인데 두 줄"; scan(B, old(B)); assert len(rows()) == 5, rows(); scan(B); assert len(rows()) == 5
    for x in (c1, c2, t): x.close()

def t28(b):
    """'지금 보내기'가 끝날 때, 또 늦게 열리는 다른 창이 고르던 사진을 덮거나 없애지 않음"""
    c = new_ctx(b, permissions=["geolocation"], geolocation={"latitude": 37.0, "longitude": 126.0}); pg = page(c, cls("k28", SID), who="산양")
    pg.evaluate("()=>{lsSet(SEND_KEY(),JSON.stringify({on:true,tag:'산양'}));fieldPost=()=>new Promise(r=>{window.__go=()=>r('ok')});cmapFetch=()=>new Promise(r=>{window.__map=r});lsSet(CMAP_KEY,JSON.stringify({id:'x',key:'y'}))}")
    pg.evaluate(PUT, [["s1", SID, 1]]); pg.evaluate("()=>fieldLoad()"); pg.evaluate("()=>fieldTest()")
    # 창을 그대로 두면 다 보낸 뒤 새로 그림
    pg.evaluate("()=>openFieldRecords()"); pg.click("#frSend"); pg.wait_for_function("()=>window.__go"); pg.evaluate("()=>__go()"); pg.wait_for_timeout(400); assert "내 현장 기록" in title(pg) and not pg.query_selector("#frSend") and pg.evaluate("()=>field.pins.length===1&&!!field.pins[0].sent")
    # 닫고 새 사진을 고르는 중
    pg.evaluate("()=>{window.__go=null;closeModal()}"); pg.evaluate(PUT, [["s2", SID, 2]]); pg.evaluate("()=>fieldLoad()"); pg.evaluate("()=>openFieldRecords()"); pg.click("#frSend"); pg.wait_for_function("()=>window.__go"); pg.click(".mclose")
    ch = pick(pg); pg.evaluate("()=>__go()"); pg.wait_for_timeout(500); assert title(pg) == "", "카메라를 켠 중인데 창이 열림"
    pg.evaluate("()=>{window.__go=null}"); pg.evaluate(PUT, [["s3", SID, 3]]); ch.set_files(JPG); pg.wait_for_selector(".fpick"); pg.evaluate("()=>{window.__f=fieldFlush(true)}"); pg.wait_for_function("()=>window.__go")
    pg.fill("#fpSearch", "왜가리"); pg.evaluate("()=>__go()"); pg.wait_for_timeout(500); assert "무엇을" in title(pg) and pg.input_value("#fpSearch") == "왜가리", "고르기 창이 덮임"
    n = pg.evaluate("()=>fdbDo('readonly',(s)=>s.count())"); pg.evaluate("()=>{const b=document.querySelector(`.fpick [data-sp='11']`);b.click()}"); pg.wait_for_timeout(500); assert pg.evaluate("()=>fdbDo('readonly',(s)=>s.count())") == n + 1 and title(pg) == ""
    # 우리 반 지도를 불러오는 동안 닫고 사진을 고름
    pg.evaluate("()=>{openClassMap()}"); pg.click(".mclose"); pick(pg).set_files(JPG); pg.wait_for_selector(".fpick"); pg.evaluate("()=>__map()"); pg.wait_for_timeout(300); assert "무엇을" in title(pg), title(pg)
    # 마지막 안전장치: 어떤 창이 덮더라도 닫으면 같은 사진을 다시 고름
    pg.evaluate("()=>openHelp()"); pg.click("#modalBox .btnrow [data-close]"); pg.wait_for_timeout(200); assert "무엇을" in title(pg), "덮인 사진이 사라짐"
    pg.click(".fpick [data-sp='1']"); pg.wait_for_timeout(500); assert pg.evaluate("()=>fdbDo('readonly',(s)=>s.count())") == n + 2 and title(pg) == ""
    pick(pg).set_files(JPG); pg.wait_for_selector(".fpick"); pg.click("#fpCancel"); pg.click("#fpDrop"); pg.evaluate("()=>openHelp()"); pg.evaluate("()=>closeModal()"); pg.wait_for_timeout(200); assert title(pg) == "", "버린 사진이 다시 나옴"; c.close()

def t29(b):
    """실제 서비스 워커로 배포된 예전 판 → 지금 판 → 사진 하나만 바꾼 다음 판"""
    import hashlib, http.server, io, shutil, tarfile, tempfile, threading
    OLD_REV = "dbe4128" # 해시 목록이 없던 마지막 판
    S = {"dir": "", "log": []}
    class H(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path): self.directory = S["dir"]; return super().translate_path(path)
        def end_headers(self): self.send_header("Cache-Control", "max-age=600"); super().end_headers() # 깃허브 페이지와 같게
        def log_message(self, *a): pass
        def do_GET(self):
            u = self.path.split("?")[0].lstrip("/")
            if u.split("/")[0] in ("photos", "stickers", "music", "sounds"): S["log"].append(u)
            super().do_GET()
    srv2 = http.server.ThreadingHTTPServer(("127.0.0.1", PORT2), H); srv2.daemon_threads = True; threading.Thread(target=srv2.serve_forever, daemon=True).start()
    U = f"http://127.0.0.1:{PORT2}/"; sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    LIVE = "(u)=>fetch(u).then(r=>r.arrayBuffer()).then(b=>crypto.subtle.digest('SHA-256',b)).then(d=>[...new Uint8Array(d)].map(x=>x.toString(16).padStart(2,'0')).join(''))"
    VERS = "async()=>{const c=await caches.open('ilsan-assets-files'),r=await c.match('__ver');return [r?await r.text():'',(await caches.keys()).filter(k=>/^ilsan-assets-[0-9a-f]{10}$/.test(k)).length]}"
    def settle(pg, d):
        v = open(os.path.join(d, "sw.js"), encoding="utf-8").read().split('VER = "')[1][:10]
        for _ in range(150):
            if pg.evaluate(VERS) == [v, 0]: return
            pg.wait_for_timeout(200)
        raise AssertionError(f"새 판으로 안 옮겨짐 {pg.evaluate(VERS)} {v}")
    def prepare(pg):
        pg.evaluate("()=>openOffline()"); pg.wait_for_selector("#offGo"); pg.click("#offGo"); pg.wait_for_function("()=>!document.querySelector('#offGo').disabled", timeout=90000); m = pg.inner_text("#offMsg"); pg.evaluate("()=>closeModal()"); return m
    def toasts(pg): pg.add_init_script("window.__t=[];addEventListener('DOMContentLoaded',()=>{const e=document.getElementById('toast');if(e)new MutationObserver(()=>__t.push(e.textContent)).observe(e,{childList:true,characterData:true,subtree:true})})")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        old, nxt = os.path.join(tmp, "old"), os.path.join(tmp, "next")
        tarfile.open(fileobj=io.BytesIO(subprocess.run(["git", "archive", OLD_REV, "index.html", "sw.js", "photos", "stickers", "music"], cwd=ROOT, capture_output=True, check=True).stdout)).extractall(old, filter="data")
        shutil.copytree(ROOT, nxt, ignore=shutil.ignore_patterns(".git", ".claude", "tests", "__pycache__"))
        im = Image.open(os.path.join(nxt, "photos", "7.jpg")).convert("RGB"); im.putpixel((0, 0), (255, 0, 0)); im.save(os.path.join(nxt, "photos", "7.jpg"), quality=80)
        h = os.path.join(nxt, "src", "game.html"); s = open(h, encoding="utf-8").read(); open(h, "w", encoding="utf-8").write(s.replace("<head>", "<head><script>window.__next=1</script>", 1))
        subprocess.run([sys.executable, "-X", "utf8", "tools/build.py", "data/zones.json", "index.html"], cwd=nxt, check=True, capture_output=True)
        try:
            for short in (False, True): # short: 저장 공간이 거의 찬 기기
                S["dir"] = old; c = b.new_context(viewport={"width": 390, "height": 760}); pg = c.new_page(); toasts(pg); pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(U); pg.wait_for_function("()=>window.__game"); start(pg, "삵"); pg.evaluate("()=>{save.music=false;persist();return navigator.serviceWorker.ready}"); pg.wait_for_timeout(500); assert "준비 끝" in prepare(pg)
                # 예전 저장본 하나는 내용이 다른 파일(그사이 바뀐 사진 흉내), 다른 앱의 저장본도 있음
                pg.evaluate("async()=>{const k=(await caches.keys()).find(x=>/^ilsan-assets-[0-9a-f]{10}$/.test(x)),c=await caches.open(k);await c.put('photos/5.jpg',new Response('old!'));for(const n of ['anne-assets-80d985507e','ilsan-assets-other-app','eco-v3'])await(await caches.open(n)).put('x',new Response('y'))}")
                had = set(pg.evaluate("async()=>{const k=(await caches.keys()).find(x=>/^ilsan-assets-[0-9a-f]{10}$/.test(x));return (await(await caches.open(k)).keys()).map(r=>new URL(r.url).pathname.slice(1))}"))
                if short: use = pg.evaluate("()=>navigator.storage.estimate().then(e=>e.usage)"); c.new_cdp_session(pg).send("Storage.overrideQuotaForOrigin", {"origin": U[:-1], "quotaSize": use + 150000})
                S["dir"] = ROOT; S["log"].clear(); pg.reload(); pg.wait_for_function("()=>window.__game"); assert pg.evaluate("()=>typeof respawn==='function'"), "새 판이 먼저 안 나옴"
                if not short: # 옮기는 도중에 서비스 워커가 꺼짐
                    pg.wait_for_timeout(250); cdp = c.new_cdp_session(pg); cdp.send("ServiceWorker.enable"); cdp.send("ServiceWorker.stopAllWorkers"); print("   멈춘 때:", pg.evaluate(VERS)); pg.reload(); pg.wait_for_function("()=>window.__game")
                settle(pg, ROOT); again = (set(S["log"]) & had) - {"photos/5.jpg"}; left = pg.evaluate("()=>offlineHave(9000)")
                print("   공간 모자람:" if short else "   예전 → 지금:", "예전 저장본", len(had), "· 다시 받은 것", len(again), "· 남은 저장본", left)
                assert not again and {"anne-assets-80d985507e", "ilsan-assets-other-app", "eco-v3"} <= set(pg.evaluate("()=>caches.keys()")); assert left >= len(had - {""}) - 2 - (40 if short else 0), left
                assert pg.evaluate(LIVE, "photos/5.jpg") == sha(os.path.join(ROOT, "photos", "5.jpg")), "바뀐 파일의 예전 것이 남음"
                if short: c.close(); continue
                pg.wait_for_timeout(9000); n = [x for x in pg.evaluate("()=>__t") if "새 파일" in x]; assert len(set(n)) == 1, n; print("  ", n[0])
                S["log"].clear(); assert "준비 끝" in prepare(pg); assert not set(S["log"]) & had - {"photos/5.jpg"}
                # 다음 판: 사진 하나만 바뀜. 예전 저장본이 덜 옮겨진 상태도 흉내
                pg.evaluate("async()=>{const c=await caches.open('ilsan-assets-files'),r=await c.match('photos/9.jpg'),o=await caches.open('ilsan-assets-0123456789');await o.put('photos/9.jpg',new Response(await r.arrayBuffer(),{headers:{'Content-Type':'image/jpeg'}}));await c.delete('photos/9.jpg')}")
                S["dir"] = nxt; S["log"].clear(); pg.reload(); pg.wait_for_function("()=>window.__game"); assert pg.evaluate("()=>window.__next") == 1, "index.html이 새 판이 아님"
                settle(pg, nxt); assert set(S["log"]) <= {"photos/7.jpg"}, S["log"]; assert pg.evaluate("()=>offlineHave(9000)") == pg.evaluate("()=>offlineList().local.length-1") - 1
                assert pg.evaluate(LIVE, "photos/7.jpg") == sha(os.path.join(nxt, "photos", "7.jpg")) and set(S["log"]) == {"photos/7.jpg"}; print("   지금 → 다음: 다시 받은 것", sorted(set(S["log"])))
                pg.wait_for_timeout(500); c.set_offline(True); pg.reload(); pg.wait_for_function("()=>window.__game"); assert pg.evaluate(LIVE, "photos/7.jpg") == sha(os.path.join(nxt, "photos", "7.jpg")) and pg.evaluate(LIVE, "photos/9.jpg") == sha(os.path.join(ROOT, "photos", "9.jpg")); c.close()
        finally: srv2.shutdown()

def t30(b):
    """거의 다 기록한 학생에게도 끝낼 수 있는 미션만. 하던 중에 못 끝내게 되면 다른 미션으로"""
    c = new_ctx(b); pg = page(c, who="삵"); pg.evaluate("()=>{requestAnimationFrame=()=>0}")
    r = pg.evaluate("""()=>{ const all={}; for(const s of SPECIES) all[s.id]={n:1,stars:3,seasons:['봄'],obs:true,beh:behSpecial(s)}; const bad=[]; let n=0, few=9, swap=0;
      for(const z of ZONES){ goZone(ZONES.indexOf(z),null,true); for(let m=1;m<=12;m++)for(const t of TODS){ save.month=m;save.tod=t; const act=misAct();
        for(const left of [0,1,2,3]){ // 관찰 질문·행동이 left개만 남은 학생
          save.dex=JSON.parse(JSON.stringify(all)); act.filter(s=>s.quiz).slice(0,left).forEach(s=>{save.dex[s.id].obs=false}); let k=left; for(const s of act) for(const b of behSpecial(s)) if(k-->0) save.dex[s.id].beh=save.dex[s.id].beh.filter(x=>x!==b);
          for(let q=0;q<4;q++){ const M=missionMake('k'+q+missionKey()); n++; few=Math.min(few,M.items.length); for(const it of M.items) if(MIS_LEFT[it.id]&&MIS_LEFT[it.id](act)<it.goal) bad.push(z.key+m+t+it.id); if(new Set(M.items.map(x=>x.id)).size<M.items.length) bad.push('겹침'); }
          // 처음엔 가능했지만 다른 장소에서 먼저 기록해 남은 것이 모자라게 된 미션
          const M={t:1,items:[{id:'obs',text:'',goal:3},{id:'beh',text:'',goal:2},{id:'stars',text:'',goal:2}],done:[false,false,false],photos:[],calm:[],obs:1,beh:0,all:false}; if(missionFix(M)) swap++;
          M.items.forEach(it=>{ if(MIS_LEFT[it.id]&&missionProgress(M,it)+MIS_LEFT[it.id](act)<it.goal) bad.push('못 바꿈 '+z.key+m+t+it.id); }); if(M.items.length!==3||M.items.some(x=>!x.text&&x.id!=='stars'&&!MIS_LEFT[x.id])) bad.push('모양'); } } }
      return [n,few,swap,[...new Set(bad)].slice(0,9)]; }"""); print("   만든 미션", r[0], "· 가장 적은 칸", r[1], "· 바꾼 경우", r[2], r[3]); assert not r[3] and r[1] >= 2 and r[2] > 500; c.close()
    # 실제 흐름: 정발산에서 하던 관찰 미션 → 다른 장소에서 나머지 질문을 다 맞힘 → 돌아오면 바뀌어 있고, 두 탭·새로 고침에도 그대로, 이미 끝낸 칸은 유지
    c = new_ctx(b); A = page(c, who="너구리"); B = page(c); B.wait_for_timeout(400)
    A.evaluate("""()=>{ goZone(zoneIndex('jeongbal'),null,true); const m=missionEnsure(); m.items=[{id:'obs',icon:'❓',text:'관찰 질문 3개 맞히기',goal:3},{id:'stars',icon:'⭐',text:'별 3개 사진 2장 찍기',goal:2},{id:'beh',icon:'📸',text:'특별한 행동 하는 모습 2번 찍기',goal:2}]; m.done=[false,true,false]; m.obs=1; persist(); goZone(zoneIndex('masang'),null,true); for(const s of SPECIES){save.dex[s.id]={n:1,stars:3,month:5,seasons:['봄'],obs:true,beh:behSpecial(s)}} persist(); goZone(zoneIndex('jeongbal'),null,true); missionEnsure(); }"""); A.wait_for_timeout(600)
    g = "()=>{goZone(zoneIndex('jeongbal'),null,true);const m=missionEnsure();return [m.items.map(x=>x.id),m.done,m.sw]}"; x = A.evaluate(g); assert "obs" not in x[0] and "beh" not in x[0] and x[0][1] == "stars" and x[1][1] is True and x[2] == 2, x
    assert B.evaluate(g) == x; B.evaluate("()=>{save.mini=!save.mini;persist()}"); A.reload(); A.wait_for_timeout(500); assert A.evaluate(g) == x
    for i in range(3): A.evaluate("()=>{const m=curMission();m.items.forEach((it,i)=>{});m.photos=SPECIES.filter(s=>activeNow(s)).map(s=>({id:s.id,stars:3,z:'jeongbal'}));m.calm=m.photos.map(p=>p.id);persist();missionCheck()}")
    assert A.evaluate("()=>curMission().all"), A.evaluate("()=>JSON.stringify(curMission().items)"); c.close()

def t31(b):
    """놀라 사라진 생물이 다시 나올 때 길에서 찍을 수 있는 자리. 한 장면에 드는 시간도 잼"""
    c = new_ctx(b); pg = page(c, who="삵"); pg.evaluate("()=>{requestAnimationFrame=()=>0}"); tot = 0; slow = 0
    for k in pg.evaluate("()=>ZONES.map(z=>z.key)"):
        r = pg.evaluate("""(k)=>{ goZone(zoneIndex(k),null,true); let n=0,bad=[],mx=0; for(const m of [1,5,8,10]){ save.month=m; spawnAll(); reachMap();
          for(const c of creatures.filter(c=>!c.isTree&&c.sp.cat!=='식물'&&canReach(c))) for(let i=0;i<6;i++){ c.state='gone'; c.respawnAt=0; let w=0; while(c.state==='gone'&&w++<6){ const t=performance.now(); respawn(c); mx=Math.max(mx,performance.now()-t); } n++; if(c.state!=='idle'||!canReach(c)) bad.push(c.sp.name+c.state); if(w>3) bad.push('오래 기다림'); } } return [n,bad.slice(0,5),mx]; }""", k); tot += r[0]; slow = max(slow, r[2]); assert not r[1], (k, r)
    # 실제 움직임으로: 놀라게 → 사라짐 → 다시 나타남
    r = pg.evaluate("()=>{goZone(zoneIndex('daehwa'),null,true); const c=creatures.find(c=>c.sp.cat==='새'&&canReach(c)); scare(c); for(let i=0;i<60*40&&!(c.state==='idle'&&i>300);i++){now+=1/60;update(1/60)} return [c.state,canReach(c),c.alpha]}"); assert r == ["idle", True, 1], r
    print("   다시 놓은 횟수", tot, f"· 한 번에 가장 오래 걸린 시간 {slow:.1f} ms"); assert slow < 16; c.close()

T = {"28": t28, "29": t29, "30": t30, "31": t31, "1": t1, "1b": t1b, "2b": t2b, "7b": t7b, "14b": t14b, "24b": t24b, "2": t2, "3·4": t3_4, "5": t5, "6": t6, "7·8·9": t7_8_9, "10": t10, "11": t11, "12": t12, "13": t13, "14·23": t14, "15": t15, "17·18": t17_18, "19·20": t19_20, "21": t21, "22": t22, "24": t24}
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1.5)
bad = []
try:
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        for k, f in T.items():
            if sys.argv[1:] and not set(k.split("·")) & set(sys.argv[1:]): continue
            t0 = time.time()
            try: f(b); print("OK ", k, f"{time.time() - t0:.0f}초", flush=True)
            except Exception as e: bad.append(k); print("BAD", k, type(e).__name__, str(e)[:500], "| 줄", [x.lineno for x in traceback.extract_tb(e.__traceback__) if "t_fixes" in x.filename], flush=True)
        b.close()
finally: srv.terminate()
print("실패:", bad or "없음"); print("errors:", errs or "no errors")
