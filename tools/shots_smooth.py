"""부드러운 지도 시험판 화면 사진. 사용: python -X utf8 tools/shots_smooth.py 나올폴더"""
import base64
import os
import sys
from playwright.sync_api import sync_playwright

O = sys.argv[1]
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
    e = []
    pg.on("pageerror", lambda x: e.append(str(x)))
    pg.goto("file:///" + os.path.join(R, "smooth.html").replace("\\", "/")); pg.wait_for_timeout(1500)
    pg.click(".anis button[data-a='삵']"); pg.click("#whoGo"); pg.wait_for_timeout(300)
    pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(400); pg.evaluate("()=>closeModal()"); pg.wait_for_timeout(3000)
    for n, x, y in [("gate", 22.5, 45.5), ("front", 28, 30.5), ("field", 25, 38), ("court", 23, 21.5), ("behind", 24.2, 20.5), ("under", 26.6, 31)]:
        pg.evaluate(f"()=>{{player.x={x}*T;player.y={y}*T;}}"); pg.wait_for_timeout(500)
        pg.screenshot(path=f"{O}/s_{n}.png")
    d = pg.evaluate("()=>{const c=document.createElement('canvas');c.width=1300;c.height=1550;c.getContext('2d').drawImage(ground,0,0,1300,1550);return c.toDataURL()}")
    open(f"{O}/whole.png", "wb").write(base64.b64decode(d.split(",")[1]))
    print("errors:", e or "none")
    b.close()
