"""제미나이로 그린 나무 그림(한 장에 8그루)을 오려 stickers/tree/<번호>_<모습>.webp 로 만든다.
쓰는 법: python -X utf8 tools/make_trees.py <원본 폴더>   (원본: C:/Users/김준환/gemini-ref/sheets, 용량이 커서 저장소에는 넣지 않음)
모습: p 새잎(4~5월) s 여름(6~9월) a 단풍(10~11월) w 겨울(12~3월) f 꽃. 전나무(배경용)는 번호 대신 fir.
그림 높이 = 지도에서의 높이×4 (지도는 0.25배로 그림)"""
import sys, json, pathlib
import numpy as np
from PIL import Image, ImageEnhance as E
from scipy import ndimage as N
SET = {1: "상수리나무 소나무 은행나무 왕벚나무 느티나무 자작나무 단풍나무 감나무", 2: "이팝나무 양버즘나무 회화나무 계수나무 아까시나무 배롱나무 수양버들 목련",
       3: "메타세쿼이아 칠엽수 대왕참나무 백합나무 산딸나무 모과나무 낙우송 버드나무", 4: "오리나무 물푸레나무 매실나무 수수꽃다리 층층나무 팥배나무 배롱나무 전나무",
       5: "왕벚나무 목련 매실나무 모과나무 이팝나무 아까시나무 칠엽수 백합나무", 6: "산딸나무 수수꽃다리 층층나무 팥배나무 회화나무 버드나무 수양버들 느티나무"}
SMALL = {"매실나무": 56, "수수꽃다리": 52, "배롱나무": 60, "산딸나무": 62, "모과나무": 62, "단풍나무": 64, "감나무": 66, "전나무": 74, "메타세쿼이아": 82, "낙우송": 80, "양버즘나무": 78, "백합나무": 78}
EVER = {"소나무", "전나무"}
BLUE = np.array([60., 127., 218.])
root = pathlib.Path(__file__).resolve().parent.parent; src = pathlib.Path(sys.argv[1]); out = root / "stickers" / "tree"; out.mkdir(parents=True, exist_ok=True)
ids = {s["name"]: s["id"] for s in json.load(open(root / "data" / "species.json", encoding="utf-8"))}

def cut(f, names, blue, bare=False):
    a = np.asarray(Image.open(f).convert("RGB")).astype(float); m = a.min(2); H = a.shape[0]
    if blue:
        sp = a[..., 2] - np.maximum(a[..., 0], a[..., 1]); AL = np.clip(1 - (sp - 28) / 50, 0, 1); AG = np.clip(1 - (sp - 2) / 30, 0, 1); ink = AL > .6
    else: ink = m < 225
    ob, k = N.label(N.binary_dilation(ink, iterations=9)); s = N.sum(ink, ob, range(1, k + 1)); bo = N.find_objects(ob)
    big = sorted(np.argsort(-s)[:8], key=lambda i: (bo[i][0].stop > H * .6, bo[i][1].start + bo[i][1].stop)); own = {i: [i] for i in big}
    for i in range(k): # 무릎 뿌리처럼 떨어진 조각은 가까운 나무에
        if i in own or s[i] < 150: continue
        cy, cx = [(q.start + q.stop) / 2 for q in bo[i]]
        for b in big:
            y, x = bo[b]
            if y.start - 10 < cy < y.stop + 15 and x.start - 60 < cx < x.stop + 30: own[b].append(i); break
    res = {}
    for nm, b in zip(names, big):
        reg = np.isin(ob, [i + 1 for i in own[b]]); ys, xs = np.where(reg); sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1)); c = a[sl]; r = reg[sl]
        if blue:
            red = c[..., 0] > c[..., 1] + 4; A = np.where(red, AL[sl], AG[sl]) * r; A3 = np.maximum(A, .05)[..., None]; rgb = np.clip((c - (1 - A3) * BLUE) / A3, 0, 255); rgb[..., 2] = np.minimum(rgb[..., 2], np.maximum(rgb[..., 0], rgb[..., 1]) + np.where(red, 26, -4)); cy = np.minimum(rgb[..., 1], rgb[..., 2]) - rgb[..., 0] > 8; rgb[..., 2] = np.where(cy, rgb[..., 0] * .85, rgb[..., 2]); rgb[..., 0] = np.where(cy, rgb[..., 0] + (rgb[..., 1] - rgb[..., 0]) * .4, rgb[..., 0]) # 푸른 기가 밴 잎을 초록으로
        else:
            cm = c.min(2); l, n = N.label(cm > 234); sz = N.sum(np.ones_like(l), l, range(n + 1)); h, w = cm.shape
            kill = set(np.unique(np.r_[l[0], l[-1], l[:, 0], l[:, -1], l[~r]])) - {0}; cen = N.center_of_mass(l > 0, l, range(1, n + 1)) if n else []
            for j in range(1, n + 1):
                if j in kill or sz[j] <= 8: continue
                if nm == "자작나무" and (w * .455 if bare else w * .38) < cen[j - 1][1] < (w * .545 if bare else w * .62) and cen[j - 1][0] > h * (.5 if bare else .25): continue # 흰 줄기
                kill.add(j)
            bg = np.isin(l, list(kill)) | ~r; A = np.where(bg, 0, 1.); e = N.binary_dilation(bg, iterations=2) & ~bg; A[e] = np.minimum(A[e], np.clip((252 - cm) / 110, 0, 1)[e])
            if nm != "자작나무": A = np.minimum(A, np.clip(((226 if bare else 250) - cm) / 38, 0, 1)) # 잎 사이 옅은 흰 안개
            A3 = np.maximum(A, .02)[..., None]; rgb = np.where(e[..., None], np.clip((c - 255 * (1 - A3)) / A3, 0, 255), c)
        q = Image.fromarray(rgb.astype(np.uint8)); q.putalpha(Image.fromarray((A * 255).astype(np.uint8))); res[nm] = q.crop(q.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox())
    return res

def tone(q, col, con=1.06, br=1.0):
    al = q.getchannel("A"); q = E.Brightness(E.Contrast(E.Color(q.convert("RGB")).enhance(col)).enhance(con)).enhance(br); q.putalpha(al); return q
def young(q): # 여름 잎을 새잎 빛깔(밝은 연두)로
    a = np.asarray(q).astype(float); r, g, b = a[..., 0], a[..., 1], a[..., 2]; w = np.clip((g - np.maximum(r * .97, b)) / 18, 0, 1)[..., None]
    n = np.stack([r * .86 + 40, g * .86 + 44, b * .82 + 14], -1); a[..., :3] = np.clip(a[..., :3] * (1 - w) + n * w, 0, 255); return Image.fromarray(a.astype(np.uint8), "RGBA")
def save(q, h, nm, st):
    o = q.resize((max(1, round(q.width * h / q.height)), round(h)), Image.LANCZOS); o.save(out / f"{ids.get(nm, 'fir')}_{st}.webp", quality=80, alpha_quality=85, method=6)

H4 = {}
for k in (1, 2, 3, 4):
    N8 = SET[k].split(); S, A, W = (cut(src / f"{k}_{t}.png", N8, False, t == "겨울") for t in ("여름", "가을", "겨울"))
    for nm in N8:
        q = S[nm]
        if nm == "배롱나무" and k == 2: save(tone(q, 1.45), SMALL[nm] * 4, nm, "f"); continue # 이 장의 배롱나무는 꽃 핀 모습
        h = min(SMALL.get(nm, 74), 76 * q.height / q.width); H4[nm] = h * 4; per = h * 4 / q.height # 옆으로 넓은 나무는 길을 덜 가리게 폭 76까지
        save(tone(q, 1.45), H4[nm], nm, "s")
        if nm in EVER: continue
        save(tone(young(q), 1.18), H4[nm], nm, "p"); save(tone(A[nm], 1.4), A[nm].height * per, nm, "a"); save(tone(W[nm], 1.15, 1.12, .92), W[nm].height * per, nm, "w")
for k in (5, 6):
    for nm, q in cut(src / f"{k}_꽃.png", SET[k].split(), True).items(): save(tone(q, 1.2), H4[nm], nm, "p" if nm in ("수양버들", "느티나무") else "f")
L = list(out.glob("*.webp")); print(len(L), "장", round(sum(f.stat().st_size for f in L) / 1048576, 1), "MB")
W = Image.new("RGB", (31 * 100, 5 * 100), "#7ab45c")
for i, t in enumerate([*sorted(int(v) for v in {f.stem.split("_")[0] for f in L} - {"fir"}), "fir"]):
    for j, s in enumerate("pfsaw"):
        f = out / f"{t}_{s}.webp"
        if f.exists(): q = Image.open(f); q = q.resize((int(q.width * .29), int(q.height * .29)), Image.LANCZOS); W.paste(q, (i * 100 + 50 - q.width // 2, j * 100 + 98 - q.height), q)
a, b = W.crop((0, 0, 1600, 500)), W.crop((1600, 0, 3100, 500)); V = Image.new("RGB", (1600, 1000), "#7ab45c"); V.paste(a, (0, 0)); V.paste(b, (0, 500)); V.save(src.parent / "trees_all.png")
