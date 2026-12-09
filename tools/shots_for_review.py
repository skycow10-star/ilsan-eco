"""제미나이 등 외부 검토용 휴대폰 크기 화면 사진(docs/gemini/*.png). 사용: python -X utf8 tools/shots_for_review.py"""
import os
from playwright.sync_api import sync_playwright
R=os.path.abspath(os.path.join(os.path.dirname(__file__),".."))
U="file:///"+os.path.join(R,"index.html").replace("\\","/"); O=os.path.join(R,"docs","gemini")
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":390,"height":844},device_scale_factor=2,has_touch=True,is_mobile=True)
    s=lambda n: pg.screenshot(path=os.path.join(O,n))
    pg.goto(U); pg.wait_for_timeout(1500); s("01_start_animal.png")
    pg.click(".anis button[data-a='삵']"); pg.click("#whoGo"); pg.wait_for_timeout(300); pg.click("#tutSkip"); pg.click("#tutSkip"); pg.wait_for_timeout(400); pg.evaluate("()=>closeModal()")
    for i,(z,mv) in enumerate([("lake",None),("seongsacheon",None),("jeongbalsan",None)]):
        pg.evaluate(f"()=>goZone(zoneIndex('{z}'),null,true)"); pg.wait_for_timeout(1500); s(f"0{i+2}_play_{z}.png")
    pg.evaluate("()=>{const R=ROWS;let best=null;for(let y=4;y<MH-4;y++)for(let x=4;x<MW-4;x++){if(R[y][x]==='p'&&R[y+1][x+1]==='p'&&R[y][x+1]!=='p'&&R[y+1][x]==='p'&&R[y+2][x+2]==='p'){best=[x,y];break;}if(best)break;}if(best){player.x=(best[0]+.5)*T;player.y=(best[1]+1)*T-1;}}")
    pg.wait_for_timeout(800); s("05_diagonal_path.png")
    pg.click("#menuBtn"); pg.wait_for_timeout(400); s("06_menu.png"); pg.click("#menuBtn")
    pg.evaluate("()=>openDex()"); pg.wait_for_timeout(800); s("07_dex.png"); pg.evaluate("()=>closeModal()")
    pg.evaluate("()=>{const c=creatures[0];openPhoto(c.sp,3,true,20,null)}"); pg.wait_for_timeout(800); s("08_photo_result.png")
    b.close()
print("ok")
