"""생태 사이트 보고서 ← 게임 현장 사진 불러오기(두 사이트를 진짜 주소로 흉내 내서 postMessage까지). ecology-lessons 폴더가 옆에 있어야 함."""
import os, mimetypes
from playwright.sync_api import sync_playwright
OUT=os.environ.get("OUT","/tmp"); G=os.path.abspath(os.path.join(os.path.dirname(__file__),"..")); E=os.path.abspath(os.path.join(G,"..","ecology-lessons"))
def serve(root, prefix, index):
    def h(route):
        u=route.request.url.split("#")[0].split("?")[0]; rel=u[len(prefix):] or index
        f=os.path.join(root, rel)
        if not os.path.isfile(f): return route.fulfill(status=404, body="")
        route.fulfill(status=200, body=open(f,"rb").read(), content_type=mimetypes.guess_type(f)[0] or "application/octet-stream")
    return h
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={"width":390,"height":844},device_scale_factor=2); errs=[]
    ctx.route("https://skycow10-star.github.io/ilsan-eco/**", serve(G,"https://skycow10-star.github.io/ilsan-eco/","index.html"))
    ctx.route("https://eco-tamgu.pages.dev/**", serve(E,"https://eco-tamgu.pages.dev/","ecology-lessons.html"))
    # 1) 게임: 너구리 현장 사진 3장 넣기 (대화천 2장, 다른 곳 1장)
    g=ctx.new_page(); g.on("pageerror",lambda x:errs.append("game:"+str(x)))
    g.goto("https://skycow10-star.github.io/ilsan-eco/"); g.wait_for_timeout(1200)
    g.evaluate("""async()=>{ const mk=(c)=>new Promise(ok=>{const cv=document.createElement('canvas');cv.width=1600;cv.height=1200;const x=cv.getContext('2d');x.fillStyle=c;x.fillRect(0,0,1600,1200);cv.toBlob(ok,'image/jpeg',0.9)});
      const sp=(n)=>SPECIES.find(s=>s.name===n).id; const now=Date.now();
      const recs=[{id:'a1',who:'너구리',t:now-1000,sp:sp('말똥게'),blob:await mk('#c84'),zone:'daehwa',lat:null,lon:null},
                  {id:'a2',who:'너구리',t:now-2000,sp:sp('갈대'),blob:await mk('#8a4'),zone:'daehwa',lat:null,lon:null},
                  {id:'a3',who:'너구리',t:now-86400000*3,sp:null,unk:'all',blob:await mk('#48c'),zone:'angok',lat:null,lon:null},
                  {id:'b1',who:'삵',t:now,sp:sp('왜가리'),blob:await mk('#888'),zone:'daehwa',lat:null,lon:null}];
      for(const r of recs) await fdbDo('readwrite',st=>st.put(r)); }""")
    g.close()
    # 2) 생태 사이트: 너구리로 대화천 보고서
    e=ctx.new_page(); e.on("pageerror",lambda x:errs.append("eco:"+str(x)))
    e.add_init_script("localStorage.setItem('eco_animal','너구리'); sessionStorage.setItem('eco_login','1');")
    e.goto("https://eco-tamgu.pages.dev/#p-daehwa"); e.wait_for_timeout(2000)
    e.evaluate("()=>openTrip('report')"); e.wait_for_timeout(500)
    btn=e.locator("text=🎮 게임에서 사진 불러오기"); print("button visible:", btn.is_visible())
    with ctx.expect_page() as pi: btn.click()
    pop=pi.value; pop.on("pageerror",lambda x:errs.append("pop:"+str(x))); pop.wait_for_timeout(1800)
    print("popup selected:", pop.eval_on_selector_all(".exgrid button","bs=>bs.map(b=>b.textContent+(b.classList.contains('on')?' [on]':''))"))
    pop.screenshot(path=OUT+"/exp_pick.png")
    pop.click("#exGo"); e.wait_for_timeout(3000)
    print("popup closed:", pop.is_closed())
    e.wait_for_timeout(500)
    print("eco photos:", e.eval_on_selector_all(".tphotos figcaption","fs=>fs.map(f=>f.textContent)"), "| note:", e.inner_text("#tNote"))
    print("found ✓:", e.eval_on_selector_all("[data-found][aria-pressed=true]","bs=>bs.map(b=>b.textContent)"), "extra:", e.evaluate("()=>tp.d.extra"))
    print("img size:", e.evaluate("()=>new Promise(ok=>{const i=new Image();i.onload=()=>ok([i.width,i.height,tp.d.game[0].src.length]);i.src=tp.d.game[0].src})"))
    e.locator(".tgame").scroll_into_view_if_needed(); e.screenshot(path=OUT+"/exp_report.png")
    # 다시 열어도 남아 있나
    e.reload(); e.wait_for_timeout(1500); e.evaluate("()=>{openPlace('daehwa'); openTrip('report')}"); e.wait_for_timeout(500)
    print("after reload:", len(e.evaluate("()=>tp.d.game")))
    # 사진 없는 동물(거북)
    e2=ctx.new_page(); e2.goto("https://skycow10-star.github.io/ilsan-eco/#export=daehwa&ani=%EA%B1%B0%EB%B6%81"); e2.wait_for_timeout(1500); print("empty:", "없어요" in e2.inner_text("#modalBox"))
    print("errors:", errs or "none")
