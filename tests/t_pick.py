"""여러 마리가 겹칠 때 뒤쪽 생물 고르기: 톡 누르기·E 키로 테두리 옮기고 그 생물이 찍히는지."""
import os
from playwright.sync_api import sync_playwright
OUT=os.environ.get("OUT","/tmp"); U="file:///"+os.path.abspath(os.path.join(os.path.dirname(__file__),"..","index.html")).replace("\\","/")
with sync_playwright() as p:
    b=p.chromium.launch(); e=[]
    for touch in (True, False):
        vp={"width":844,"height":390} if touch else {"width":1280,"height":760}
        pg=b.new_page(viewport=vp,has_touch=touch,is_mobile=touch,device_scale_factor=2 if touch else 1); pg.on("pageerror",lambda x:e.append(str(x.stack)[:600]))
        pg.goto(U); pg.wait_for_timeout(800); pg.click(".anis button[data-a='삵']"); pg.dispatch_event("#whoGo", "click"); pg.wait_for_timeout(300); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(500)
        pg.evaluate("()=>closeModal()")
        # 앞뒤로 두 마리 세우기: 바로 앞(가까운 것)과 그 뒤(조금 먼 것)
        r=pg.evaluate("""()=>{ const real=creatures.filter(c=>!c.isTree&&c.sp.cat==='새'); const a=real[0].sp, b=real.find(c=>c.sp!==a).sp; const ra=real[0], rb=real.find(c=>c.sp!==a);
          creatures=creatures.filter(c=>c.isTree); player.fx=1; player.fy=0;
          const mk=(rc,dx)=>{ const c={...rc, x:player.x+dx, y:player.y, state:'idle'}; for(const k in c) if(typeof c[k]==='number'&&k!=='x'&&k!=='y'&&/^(tx|ty|hx|hy|homeX|homeY)$/.test(k)) c[k]=k[1]==='x'||k==='homeX'?c.x:c.y; creatures.push(c); return c; };
          window.__a=mk(ra,2*T); window.__b=mk(rb,4.2*T); return [a.name,b.name, findTarget().sp.name]; }""")
        print("touch" if touch else "pc", "front/back/auto:", r)
        # 뒤쪽 생물 누르기 (화면 좌표로)
        xy=pg.evaluate("""()=>{ const c=window.__b, bx=creatureBox(c), r=cv.getBoundingClientRect();
          return [r.left+((bx[0]+bx[2])/2-camX)*Z*r.width/cv.width, r.top+((bx[1]+bx[3])/2-camY)*Z*r.height/cv.height]; }""")
        if touch: pg.touchscreen.tap(xy[0],xy[1])
        else: pg.mouse.click(xy[0],xy[1])
        pg.wait_for_timeout(200); print("  after tap:", pg.evaluate("()=>findTarget().sp.name"))
        pg.keyboard.press("e"); pg.wait_for_timeout(100); print("  after E:", pg.evaluate("()=>findTarget().sp.name"))
        pg.keyboard.press("e"); pg.wait_for_timeout(100); print("  after E again:", pg.evaluate("()=>findTarget().sp.name"))
        pg.mouse.click(xy[0],xy[1]) if not touch else pg.touchscreen.tap(xy[0],xy[1]); pg.wait_for_timeout(200)
        pg.evaluate("()=>{ window.__a.state='idle'; window.__b.state='idle'; now=999; }")
        pg.keyboard.press(" "); pg.wait_for_timeout(900)
        print("  shot dex has back:", pg.evaluate("()=>!!save.dex[window.__b.sp.id]"), "front:", pg.evaluate("()=>!!save.dex[window.__a.sp.id]"))
        pg.screenshot(path=f"{OUT}/pick_{touch}.png")
    print("errors:", e or "none")
