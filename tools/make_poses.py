"""도감 스티커가 '앉은 모습'뿐이라 헤엄치면 어색한 종의 헤엄 자세를 그려 stickers/pose/<번호>_swim.webp로 저장(2026-12-15).
왼쪽을 본다. 같은 이름의 더 좋은 그림(예: 제미나이)이 생기면 파일만 바꾸면 된다. 사용: python -X utf8 tools/make_poses.py"""
import io, os
from PIL import Image, ImageFilter
from playwright.sync_api import sync_playwright
def feathers():
    o = ""
    for r in range(4):
        for i in range(8 - r):
            x, y = 222 + i * 27 + r * 14, 196 + r * 14
            o += f'<path d="M{x} {y}q14 -7 27 3q-9 13 -25 9Z" fill="url(#bz)" stroke="#15110f" stroke-width="2.6"/>'
    return o
S = {20: f'''<defs><linearGradient id="bd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a3f4a"/><stop offset=".45" stop-color="#20242c"/><stop offset="1" stop-color="#111319"/></linearGradient>
<linearGradient id="nk" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#161920"/><stop offset=".5" stop-color="#3d4653"/><stop offset="1" stop-color="#14161c"/></linearGradient>
<linearGradient id="bz" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7a6248"/><stop offset="1" stop-color="#3d3128"/></linearGradient></defs>
<path d="M438 214C486 206 520 214 548 232C520 246 480 250 440 246Z" fill="#191b21" stroke="#0d0e12" stroke-width="5" stroke-linejoin="round"/><path d="M460 222q40 -2 76 10M460 234q34 2 66 0" stroke="#3a3f49" stroke-width="3" fill="none"/>
<path d="M150 236C150 196 214 168 300 168C392 168 452 196 470 228C452 268 360 284 280 280C204 276 150 268 150 236Z" fill="url(#bd)" stroke="#0d0e12" stroke-width="5"/>
{feathers()}<path d="M236 184C296 170 372 176 424 200" stroke="#5d6675" stroke-width="5" fill="none" stroke-linecap="round" opacity=".7"/>
<path d="M152 244C126 206 132 168 152 136C166 112 164 92 146 78C136 52 170 34 194 50C222 70 214 114 198 146C184 176 190 196 232 212C230 246 180 264 152 244Z" fill="url(#nk)" stroke="#0d0e12" stroke-width="5" stroke-linejoin="round"/>
<path d="M176 128C160 156 154 184 166 214M190 104C196 88 194 76 186 66" stroke="#6b7788" stroke-width="4" fill="none" stroke-linecap="round" opacity=".6"/>
<path d="M140 88C150 100 168 98 178 84C172 74 156 70 142 72Z" fill="#f6f1e2" stroke="#cfc6ad" stroke-width="2"/><path d="M134 66C138 84 150 90 158 82C156 70 148 62 138 60Z" fill="#f0b53a" stroke="#8a5d12" stroke-width="2.5"/>
<path d="M140 58C112 56 84 58 62 62C54 64 54 74 62 80C66 76 70 73 76 73L138 76Z" fill="#a9a596" stroke="#2a2620" stroke-width="4" stroke-linejoin="round"/><path d="M76 73C100 76 120 80 140 80L138 72Z" fill="#d8cfae" stroke="#2a2620" stroke-width="3"/>
<circle cx="158" cy="62" r="7.5" fill="#2fa58e" stroke="#0d0e12" stroke-width="3"/><circle cx="158" cy="62" r="3.4" fill="#0a0a0a"/><circle cx="155.6" cy="59.5" r="1.8" fill="#fff"/>
<path d="M176 42q10 -8 20 -6q-2 8 -6 14" fill="#191b21" stroke="#0d0e12" stroke-width="3"/>'''}
out = os.path.join(os.path.dirname(__file__), "..", "stickers", "pose"); os.makedirs(out, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 620, "height": 320})
    for k, s in S.items():
        pg.set_content(f'<body style="margin:0;background:transparent"><svg width="620" height="320" viewBox="0 0 620 320">{s}</svg>')
        im = Image.open(io.BytesIO(pg.screenshot(omit_background=True))).convert("RGBA"); a = im.getchannel("A")
        edge = a.filter(ImageFilter.MaxFilter(17)).filter(ImageFilter.GaussianBlur(1.5)); w = Image.new("RGBA", im.size, (255, 255, 255, 0)); w.putalpha(edge); w.alpha_composite(im)
        w = w.crop(w.getbbox()); w.thumbnail((300, 300), Image.LANCZOS); w.save(os.path.join(out, f"{k}_swim.webp"), quality=90, method=6); print(k, w.size)
    b.close()
