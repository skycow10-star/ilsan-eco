"""바탕화면 앱 아이콘 만들기: 게임 속 물총새 픽셀 그림 + 호수·갈대 + 카메라 초점 테두리.
python -X utf8 tools/make_icon.py  →  icons/icon-192.png, icon-512.png, maskable-512.png, apple-180.png, favicon-32.png"""
from playwright.sync_api import sync_playwright
import os, base64, shutil
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
JS = r"""(opt)=>{
const N=64, c=document.createElement('canvas'); c.width=c.height=N; const g=c.getContext('2d'); g.imageSmoothingEnabled=false;
const px=(x,y,w,h,col)=>{g.fillStyle=col;g.fillRect(x,y,w,h);};
// 하늘(층층 픽셀 그라데이션)
const sky=['#9fd8f0','#a9dcf0','#b5e1ef','#c3e6ec','#d2eae4','#e0eddb'];
for(let i=0;i<6;i++) px(0,i*7,N,7,sky[i]);
// 먼 숲 언덕
const hill=[3,2,2,1,1,1,2,2,3,3,2,1,0,0,1,2,2,3,4,4,3,2,2,1,1,2,3,3,2,1,1,2];
for(let x=0;x<N;x+=2){const h=8+hill[x/2]; px(x,40-h,2,h,'#5f9e5a'); px(x,40-h,2,2,'#78b569');}
// 호수
const wa=['#4f9fd0','#4893c6','#4187bb','#3b7cb0'];
for(let i=0;i<4;i++) px(0,40+i*6,N,6,wa[i]);
for(const [x,y,w] of [[6,44,6],[44,47,8],[20,53,5],[50,57,6],[4,58,4]]) px(x,y,w,1,'#9fd3ef');
// 연잎
px(10,50,7,3,'#4e9a44'); px(11,49,5,1,'#5fb04f'); px(13,50,1,2,'#3b7cb0');
// 갈대(양쪽)
for(const [x,h,t] of [[2,22,1],[5,26,0],[8,18,1],[55,24,0],[58,28,1],[61,20,0]]){px(x,62-h,1,h,'#6f8f3a'); if(t){px(x-1,62-h-4,3,5,'#8a5a2b');} else px(x+1,62-h+3,2,1,'#86a845');}
// 물가 횃대(나뭇가지)
px(20,39,26,2,'#6b4a2e'); px(20,39,26,1,'#8a6440'); px(44,37,2,2,'#6b4a2e');
// 물총새(게임 속 픽셀 그림)
const s=SPR[opt.id], k=opt.k; const w=s.width*k, h=s.height*k;
g.drawImage(s, Math.round(32-w/2), 39-h+opt.dy, w, h);
// 카메라 초점 테두리(흰색 + 그림자)
const b=[14,8,50,44], L=5;
for(const [col,o] of [['rgba(0,0,0,.35)',1],['#ffffff',0]]){ g.fillStyle=col;
  const [x0,y0,x1,y1]=b.map(v=>v+o);
  g.fillRect(x0,y0,L,2); g.fillRect(x0,y0,2,L); g.fillRect(x1-L,y0,L,2); g.fillRect(x1-2,y0,2,L);
  g.fillRect(x0,y1-2,L,2); g.fillRect(x0,y1-L,2,L); g.fillRect(x1-L,y1-2,L,2); g.fillRect(x1-2,y1-L,2,L); }
// 크게 키우기
const out=(size,pad,round)=>{const o=document.createElement('canvas'); o.width=o.height=size; const q=o.getContext('2d'); q.imageSmoothingEnabled=false;
  if(round){q.beginPath(); q.roundRect(0,0,size,size,size*0.22); q.clip();}
  q.fillStyle='#3b7cb0'; q.fillRect(0,0,size,size);
  if(pad){ // 마스크용: 가장자리까지 그림을 늘려 채움(안전 영역 80%)
    q.drawImage(c,-size*0.1,-size*0.1,size*1.2,size*1.2); }
  else q.drawImage(c,0,0,size,size);
  return o.toDataURL('image/png');};
return {i512:out(512,0,1), i192:out(192,0,1), m512:out(512,1,0), a180:out(180,0,0), f32:out(32,0,1), m192:out(192,1,0)};
}"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
    pg = b.new_page(); pg.goto("file://" + os.path.join(ROOT, "index.html")); pg.wait_for_timeout(500)
    sz = pg.evaluate("()=>[SPR[12].width,SPR[12].height]"); print("sprite", sz)
    k = max(1, min(34 // sz[0], 30 // sz[1]))
    r = pg.evaluate(JS, {"id": 12, "k": k, "dy": 1})
    os.makedirs(os.path.join(ROOT, "icons"), exist_ok=True)
    for key, name in [("i512", "icon-512.png"), ("i192", "icon-192.png"), ("m512", "maskable-512.png"), ("m192", "maskable-192.png"), ("a180", "apple-180.png"), ("f32", "favicon-32.png")]:
        open(os.path.join(ROOT, "icons", name), "wb").write(base64.b64decode(r[key].split(",")[1]))
    b.close()
print("ok")
