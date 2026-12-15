from playwright.sync_api import sync_playwright
import os, shutil
GAME = os.environ.get("GAME") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "index.html"))
URL = "file://" + GAME
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
OUT = os.environ.get("OUT", "/tmp")
errs=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME,args=["--no-sandbox"])
    pg=b.new_page(viewport={"width":1280,"height":760})
    pg.on("pageerror",lambda e: errs.append(str(e)))
    # 1) 선생님: 링크 만들기
    pg.goto(URL); pg.wait_for_timeout(500)
    pg.click(".anis button[data-a='너구리']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(300); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(300)
    pg.evaluate("()=>window.__game.openTeacher()"); pg.wait_for_timeout(200)
    pg.fill("#tLabel","5학년 3반"); pg.select_option("#tMonth","7"); pg.select_option("#tTod","아침"); pg.click("#tMake"); pg.wait_for_timeout(500)
    url=pg.inner_text(".linkbox"); print("link:", url)
    pg.screenshot(path=f"{OUT}/c_teacher.png")
    q=url.split("?",1)[1]
    # 2) 학생: 수업 링크로 입장
    pg2=b.new_page(viewport={"width":1280,"height":760}); pg2.on("pageerror",lambda e: errs.append(str(e)))
    pg2.goto(URL+"?"+q); pg2.wait_for_timeout(500)
    pg2.click(".anis button[data-a='뻐꾸기']"); pg2.dispatch_event("#whoGo", "click"); pg2.wait_for_timeout(400)
    pg2.click("#tutSkip"); pg2.click("#tutSkip"); pg2.wait_for_timeout(800)
    print("hud:", pg2.inner_text("#hud").replace("\n"," | ")); print("chips:", pg2.inner_text("#chips"))
    # 사진 찍고 관찰 질문 풀기
    pg2.evaluate("""()=>{const g=window.__game;const c=g.creatures().find(c=>c.sp.cat==='식물')||g.creatures()[0];
      for(let r=30;r<200;r+=4)for(let a=0;a<6.28;a+=0.2){const x=c.x+Math.cos(a)*r,y=c.y+Math.sin(a)*r;if(g.canStand(x,y)){g.player.x=x;g.player.y=y;const d=Math.hypot(c.x-x,c.y-y);g.player.fx=(c.x-x)/d;g.player.fy=(c.y-y)/d;g.player.lastMove=-9;return;}}}""")
    pg2.wait_for_timeout(500); pg2.keyboard.press("Space"); pg2.wait_for_timeout(700)
    pg2.screenshot(path=f"{OUT}/c_quiz.png")
    name=pg2.inner_text("#modalBox .spname"); print("photo of:", name)
    ans=pg2.evaluate("(n)=>{return null}", name)
    # 오답 하나 누르고 정답 누르기
    opts=pg2.query_selector_all("button.opt")
    texts=[o.inner_text() for o in opts]
    import json
    sp=[s for s in json.load(open(os.path.join(os.path.dirname(GAME),'data','species.json'),encoding='utf-8')) if s['name']==name][0]
    sp['quiz'][1]=json.load(open(os.path.join(os.path.dirname(GAME),'data','look_quiz.json'),encoding='utf-8'))[str(sp['id'])]['o'][0][0]  # 눈으로 푸는 질문(2026-12-15)
    texts=[x.strip() for x in texts]
    wrong=[o for o,t in zip(opts,texts) if t!=sp['quiz'][1]][0]; wrong.click(); pg2.wait_for_timeout(300)
    print("wrong msg:", pg2.inner_text(".quiz .msg")[:40])
    [o for o,t in zip(opts,texts) if t==sp['quiz'][1]][0].click(); pg2.wait_for_timeout(1900)
    print("after correct:", pg2.inner_text(".quiz")[:30])
    pg2.click("[data-close]"); pg2.wait_for_timeout(300)
    # 시간 끝내기
    pg2.evaluate("()=>{const g=window.__game;const s=g.save.sessions[g.CLASS.code];s.endsAt=Date.now()+1500;}")
    pg2.wait_for_timeout(2500)
    pg2.screenshot(path=f"{OUT}/c_result.png")
    print("result title:", pg2.inner_text("#modalBox h2"))
    b.close()
print(errs or "no errors")
