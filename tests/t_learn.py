# 배움 더하기(2026-12-15): 내 사진·눈 질문·먹이 잇기·일지·주제 수업·쉬운 탐험·작은 고칠 점
from playwright.sync_api import sync_playwright
import os, shutil, json
GAME = os.environ.get("GAME") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "index.html"))
URL = "file:///" + GAME.replace("\\", "/").lstrip("/")
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
OUT = os.environ.get("OUT", "/tmp")
SP = {s["name"]: s for s in json.load(open(os.path.join(os.path.dirname(GAME), "data", "species.json"), encoding="utf-8"))}
LQ = json.load(open(os.path.join(os.path.dirname(GAME), "data", "look_quiz.json"), encoding="utf-8"))
errs = []
GO = """(cat)=>{const g=window.__game;const c=g.creatures().filter(c=>c.state==='idle'&&!g.save.dex[c.sp.id]&&(!cat||c.sp.cat===cat)).sort((a,b)=>Math.hypot(a.x-g.player.x,a.y-g.player.y)-Math.hypot(b.x-g.player.x,b.y-g.player.y))[0];
  for(let r=26;r<200;r+=3)for(let a=0;a<6.28;a+=0.2){const x=c.x+Math.cos(a)*r,y=c.y+Math.sin(a)*r;if(g.canStand(x,y)){g.player.x=x;g.player.y=y;const d=Math.hypot(c.x-x,c.y-y);g.player.fx=(c.x-x)/d;g.player.fy=(c.y-y)/d;g.player.lastMove=-9;return c.sp.name;}}}"""
def start(pg, url, ani):
    pg.goto(url); pg.wait_for_timeout(1200)
    pg.click(f".anis button[data-a='{ani}']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(500)
    if pg.is_visible("#tutSkip"): pg.click("#tutSkip"); pg.click("#tutSkip")
    pg.wait_for_timeout(1500)
def shoot(pg, cat=None):
    n = pg.evaluate(GO, cat); pg.wait_for_timeout(400); pg.evaluate("()=>window.__game.shoot()"); pg.wait_for_timeout(900); return n
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox", "--allow-file-access-from-files"])
    ctx = b.new_context(viewport={"width": 390, "height": 800}, has_touch=True, is_mobile=True, device_scale_factor=2, accept_downloads=True)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    start(pg, URL, "개구리")
    assert pg.evaluate("()=>window.__game.save.tutDone")
    # 1) 찍으면 내 사진이 카드에 · 2) 눈 질문
    name = shoot(pg, "새") or shoot(pg)
    title = pg.inner_text("#modalBox .spname"); print("찍은 생물:", title)
    assert pg.is_visible("#modalBox .ph .minebig img"), "내 사진이 크게 나와야 함"
    pg.screenshot(path=f"{OUT}/l_card.png")
    opts = pg.query_selector_all("#quiz button.opt"); assert len(opts) == 3, len(opts)
    ans = LQ[str(SP[title]["id"])]["o"][0][0]
    wrong = [o for o in opts if o.inner_text().strip() != ans][0]; wrong.click(); pg.wait_for_timeout(500)
    assert not pg.evaluate("()=>document.querySelector('#modalBox .ph').classList.contains('showmine')"), "틀리면 진짜 사진으로"
    pg.evaluate("()=>document.querySelector('#quiz').scrollIntoView()"); pg.wait_for_timeout(300)
    pg.screenshot(path=f"{OUT}/l_quiz.png")
    assert pg.evaluate("()=>{const b=document.querySelector('#modalBox');b.scrollTop=400;b.dispatchEvent(new Event('scroll'));return b.scrollTop<=140||document.querySelector('.mclose').classList.contains('away')}"), "내리면 ✕ 숨김"
    assert not pg.is_visible("#modalBox .says.later"), "맞히기 전엔 설명을 접어 둠"
    [o for o in opts if o.inner_text().strip() == ans][0].click(); pg.wait_for_timeout(300)
    assert pg.evaluate("(id)=>!!window.__game.save.dex[id].obs", SP[title]["id"])
    assert pg.is_visible("#modalBox .spcard > .says"), "맞히면 설명이 보임"
    # '더 보기'에 설명이 다시 나오지 않음
    pg.click("[data-more]"); pg.wait_for_timeout(200)
    assert pg.evaluate("()=>document.querySelectorAll('#modalBox .more .says').length") == 0
    pg.click("#modalBox .btnrow [data-close]"); pg.wait_for_timeout(400)
    for _ in range(3):
        shoot(pg)
        if pg.is_visible("#modalBox [data-close]"): pg.click("#modalBox .btnrow [data-close]")
        pg.wait_for_timeout(300)
    pg.wait_for_timeout(500)
    n = len(pg.evaluate("async()=>await window.__game.albumAll()")); print("사진첩:", n); assert n >= 2
    pg.evaluate("()=>window.__game.openAlbum()"); pg.wait_for_timeout(500); pg.screenshot(path=f"{OUT}/l_album.png")
    assert len(pg.query_selector_all(".pola")) == n
    # 3) 먹이 잇기
    pg.evaluate("()=>window.__game.openFood()"); pg.wait_for_timeout(300); pg.screenshot(path=f"{OUT}/l_food.png")
    for _ in range(5):
        if not pg.query_selector("[data-f]"): break
        ok = pg.evaluate("""()=>{const q=document.querySelector('.fq').textContent;return [...document.querySelectorAll('[data-f]')].map(b=>+b.dataset.f)}""")
        clicked = False
        for f in ok:
            pg.click(f"[data-f='{f}']"); pg.wait_for_timeout(200)
            if not pg.query_selector(f"[data-f='{f}']") or pg.query_selector(".fsay"): clicked = True; break
        assert clicked
    assert pg.query_selector(".fsay"); print("먹이 사슬:", pg.inner_text(".fsay p").strip()); pg.screenshot(path=f"{OUT}/l_food2.png")
    assert len(pg.evaluate("()=>window.__game.save.food")) == 1
    # 4) 일지
    pg.evaluate("()=>window.__game.openJournal()"); pg.wait_for_timeout(500)
    pg.click(".jph [data-p='1']"); pg.wait_for_timeout(200); pg.click(".jwhy button >> nth=1"); pg.wait_for_timeout(200)
    print("일지:", pg.inner_text(".jsay").replace("\n", " ")); pg.screenshot(path=f"{OUT}/l_journal.png")
    with pg.expect_download() as dl: pg.click("[data-save]")
    dl.value.save_as(f"{OUT}/l_journal_card.png"); print("일지 그림:", os.path.getsize(f"{OUT}/l_journal_card.png"))
    pg.click("#modalBox [data-back]") if pg.is_visible("#modalBox [data-back]") else None
    # 5) 주제 수업 + 6) 쉬운 탐험 링크
    pg.evaluate("()=>window.__game.openTeacher()"); pg.wait_for_timeout(200)
    pg.select_option("#tMonth", "5"); pg.select_option("#tTh", "wbird"); pg.wait_for_timeout(200)
    k = len(pg.query_selector_all(".thpick span")); print("주제 생물:", pg.inner_text(".thpick").replace("\n", " ")); assert k == 5
    pg.check("#tEasy"); pg.click("#tMake"); pg.wait_for_timeout(400); url = pg.inner_text(".linkbox"); print(url)
    assert "th=" in url and "e=1" in url
    pg.evaluate("()=>document.querySelector('#tThPick').scrollIntoView()"); pg.screenshot(path=f"{OUT}/l_teacher.png")
    pg2 = ctx.new_page(); pg2.on("pageerror", lambda e: errs.append(str(e)))
    start(pg2, URL + "?" + url.split("?", 1)[1], "나비")
    print("tut steps:", pg2.evaluate("()=>document.querySelectorAll('#tutStep i').length"))
    assert pg2.evaluate("()=>window.__game.EASY")
    assert not pg2.is_visible("#runBtn") and not pg2.is_visible("#sneakBtn") and not pg2.is_visible("#mini")
    m = pg2.evaluate("()=>{const g=window.__game,k=Object.keys(g.save.missions||{}).find(k=>k.startsWith('class:'));return k&&g.save.missions[k].items}")
    print("주제 미션:", m); assert m and m[0]["id"] == "theme" and m[0]["goal"] == 5
    pg2.screenshot(path=f"{OUT}/l_easy.png")
    shoot(pg2); pg2.wait_for_timeout(400)
    if pg2.is_visible("#modalBox .says"): print("쉬운 설명 문장 수:", len(pg2.query_selector_all("#modalBox .spcard > .says p"))); assert len(pg2.query_selector_all("#modalBox .spcard > .says p")) == 1
    pg2.screenshot(path=f"{OUT}/l_easycard.png")
    b.close()
print(errs or "no errors"); assert not errs
