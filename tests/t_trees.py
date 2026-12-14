"""지도 나무 그림: 30종 × 12달 모두 그림이 있고, 배경 나무가 이 장소의 관찰 나무와 겹치지 않으며, 그림을 못 받아도 게임이 된다."""
import os
from playwright.sync_api import sync_playwright
U = "file:///" + os.path.abspath("index.html").replace("\\", "/")
def start(pg):
    pg.goto(U); pg.wait_for_timeout(1200); pg.click(".anis button[data-a='개구리']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(400); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(1500)
with sync_playwright() as p:
    b = p.chromium.launch(args=["--allow-file-access-from-files"]); E = []
    pg = b.new_context(viewport={"width": 390, "height": 800}).new_page(); pg.on("pageerror", lambda x: E.append(str(x))); pg.on("requestfailed", lambda r: E.append("못 받음 " + r.url[-50:])); start(pg)
    r = pg.evaluate("""async()=>{const T=SPECIES.filter(isTreeSp),bad=[];for(const s of T)for(let m=1;m<=12;m++){const k=trState(s,m);if(!k)bad.push(s.name+m);const fl=TREE_STYLE[s.name].flower;if(fl&&fl.m.includes(m)&&k!=='f')bad.push(s.name+m+'꽃')}
      for(const s of T)for(const m of [1,4,5,6,9,11]){for(let i=0;i<80&&!trSp(s,m);i++)await new Promise(o=>setTimeout(o,50));if(!trSp(s,m))bad.push(s.name+m+'안 나옴')}
      const z0=ZI,bg=[];ZONES.forEach((z,i)=>{setZone(i);trBgPick().n.forEach((s,k)=>{if(k!==1&&livesHere(s))bg.push(i+s.name)})});setZone(z0);return {n:T.length,bad,bg,files:offlineList().local.filter(x=>x.startsWith('stickers/tree/')).length}}""")
    assert r["n"] == 30 and not r["bad"], r; assert not r["bg"], ("배경 나무가 관찰 나무와 같은 종", r["bg"]); assert r["files"] == 133, r["files"]
    for m in range(1, 13): pg.evaluate("m=>{save.month=m;spawnAll();updateHud()}", m); pg.wait_for_timeout(250)
    assert not E, E
    c = b.new_context(viewport={"width": 390, "height": 800}); pg = c.new_page(); X = []; pg.on("pageerror", lambda x: X.append(str(x))); c.route("**/stickers/tree/**", lambda q: q.abort()); start(pg)
    assert pg.evaluate("()=>{const s=SPECIES.find(isTreeSp);return !trSp(s)&&!!smSpTree(s)&&!!smTreeImg({vi:0})}") and not X, X
    b.close()
print("나무 그림 시험 통과")
