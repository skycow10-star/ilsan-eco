"""장소마다 전체 땅 그림과 휴대폰 화면 사진. 사용: python -X utf8 tools/shots_smooth.py 나올폴더 [html] [달] [key ...]"""
import base64
import os
import sys
from playwright.sync_api import sync_playwright

O = sys.argv[1]
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
F = sys.argv[2] if len(sys.argv) > 2 else "index.html"
M = int(sys.argv[3]) if len(sys.argv) > 3 else 5
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
    e = []
    pg.on("pageerror", lambda x: e.append(str(x) + (x.stack or "")[:300]))
    pg.goto("file:///" + os.path.join(R, F).replace("\\", "/")); pg.wait_for_timeout(1500)
    pg.click(".anis button[data-a='삵']"); pg.click("#whoGo"); pg.wait_for_timeout(300)
    pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(400); pg.evaluate("()=>closeModal()"); pg.wait_for_timeout(500)
    pg.evaluate(f"()=>{{save.month={M}}}")
    for k in sys.argv[4:] or pg.evaluate("()=>ZONES.map(z=>z.key)"):
        t = pg.evaluate(f"()=>{{const a=performance.now();goZone(zoneIndex('{k}'),null,true);render();return Math.round(performance.now()-a)}}"); pg.wait_for_timeout(700)
        pg.screenshot(path=f"{O}/p_{k}.png")
        c = pg.evaluate("""()=>{const a=performance.now();SM.chunks.clear();smChunk(Math.floor(player.x/SM_C),Math.floor(player.y/SM_C)).getContext('2d').getImageData(0,0,1,1);return Math.round(performance.now()-a)}""")
        d = pg.evaluate("()=>{const s=1400/Math.max(MW,MH)/T,c=document.createElement('canvas');c.width=MW*T*s;c.height=MH*T*s;const g=c.getContext('2d');smMini(g,T*s);return c.toDataURL('image/png')}")
        open(f"{O}/w_{k}.png", "wb").write(base64.b64decode(d.split(",")[1]))
        print(k, "옮기는 시간", t, "ms, 조각 하나", c, "ms", flush=True)
    print("errors:", e or "none")
    b.close()
