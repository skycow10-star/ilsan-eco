"""게임 템플릿에 맵과 생물 데이터를 넣어 하나의 HTML 파일로 만든다.

사용법: python3 tools/build.py [맵.json] [출력.html]
"""
import json
import pathlib
import sys

root = pathlib.Path(__file__).resolve().parent.parent
map_path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else root / "data" / "zones.json"
out_path = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else root / "dist" / "index.html"

tpl = (root / "src" / "game.html").read_text(encoding="utf-8")
tpl = tpl.replace("/*__SMOOTH__*/", (root / "src" / "smooth.js").read_text(encoding="utf-8"))  # 부드러운 지도 그리기
tpl = tpl.replace("/*__LEARN__*/", (root / "src" / "learn.js").read_text(encoding="utf-8"))  # 사진첩·눈 질문·먹이 잇기·일지·주제·쉬운 탐험
tpl = tpl.replace("/*__MOVE__*/", (root / "src" / "move.js").read_text(encoding="utf-8"))  # 동물의 움직임
tpl = tpl.replace("/*__LOOK__*/", (root / "src" / "look.css").read_text(encoding="utf-8"))  # 밝은 창 모습
tpl = tpl.replace("/*__HERO__*/", (root / "src" / "hero.js").read_text(encoding="utf-8"))  # 탐험가·동물 옷·안내 친구 그림
m = json.loads(map_path.read_text(encoding="utf-8"))
if isinstance(m, dict):  # 지도 하나만 줬을 때: 구역 목록(data/zones.json)이 있으면 그걸 쓴다
    zl = root / "data" / "zones.json"
    m = json.loads(zl.read_text(encoding="utf-8")) if zl.exists() else [{"key": "main", "label": "습지", "icon": "🌾", "map": m}]
    map_path = zl
zones = []
for z in m:
    mp = z["map"] if isinstance(z["map"], dict) else json.loads((map_path.parent / z["map"]).read_text(encoding="utf-8"))
    assert len(mp["rows"]) == mp["h"] and all(len(r) == mp["w"] for r in mp["rows"]), "map size " + z["key"]
    zones.append(dict(z, map=mp))
sp = json.loads((root / "data" / "species.json").read_text(encoding="utf-8"))

# 아이내추럴리스트 공원 관찰 기록 수 (tools/inat_counts.py 가 만든 것)
inat = {}
ic = root / "data" / "inat_counts.json"
if ic.exists():
    d = json.loads(ic.read_text(encoding="utf-8"))
    inat = {"date": d["date"], "bbox": d["bbox"]}
    for s in sp:
        c = d["counts"].get(s["sci"])
        if c:
            s["inat"] = [c["n"], c["taxon"]]

# 생태 사이트(eco-tamgu)에서 넘겨받은 글: 찾는 법·알고 있었니·우리 동네 장소·관련 차시 (선생님 확인 전 표시)
ec = root / "data" / "eco_species.json"
if ec.exists():
    eco = json.loads(ec.read_text(encoding="utf-8"))
    for s in sp:
        if str(s["id"]) in eco:
            s["eco"] = eco[str(s["id"])]
# 눈으로 푸는 관찰 질문(tools/look_quiz.py 가 만든 것): 사진을 봐야 답할 수 있게, 보기는 색·그림으로
lq = root / "data" / "look_quiz.json"
if lq.exists():
    L = json.loads(lq.read_text(encoding="utf-8"))
    for s in sp:
        if str(s["id"]) in L:
            s["lq"] = L[str(s["id"])]
# 도감 카드 그림(AI 스티커, 사진 자리에는 쓰지 않음): stickers/<번호>.webp
import shutil as _sh
st_dir = root / "stickers"
if st_dir.is_dir():
    (out_path.parent / "stickers").mkdir(parents=True, exist_ok=True)
    for f in st_dir.glob("*.webp"):
        if f.stem.isdigit():
            if f.resolve() != (out_path.parent / "stickers" / f.name).resolve():
                _sh.copy(f, out_path.parent / "stickers" / f.name)
            for s in sp:
                if s["id"] == int(f.stem):
                    s["stk"] = 1

# 지도 나무 그림(제미나이, tools/make_trees.py): stickers/tree/<번호>_<모습>.webp → {번호: "모습들"}
trees = {}
if (st_dir / "tree").is_dir():
    (out_path.parent / "stickers" / "tree").mkdir(parents=True, exist_ok=True)
    for f in sorted((st_dir / "tree").glob("*_?.webp")):
        if f.resolve() != (out_path.parent / "stickers" / "tree" / f.name).resolve():
            _sh.copy(f, out_path.parent / "stickers" / "tree" / f.name)
        k, v = f.stem.split("_"); trees[k] = trees.get(k, "") + v

# 헤엄치는 모습 등 따로 그린 자세(tools/make_poses.py): stickers/pose/<번호>_swim.webp
poses = {}
if (st_dir / "pose").is_dir():
    (out_path.parent / "stickers" / "pose").mkdir(parents=True, exist_ok=True)
    for f in sorted((st_dir / "pose").glob("*_*.webp")):
        if f.resolve() != (out_path.parent / "stickers" / "pose" / f.name).resolve():
            _sh.copy(f, out_path.parent / "stickers" / "pose" / f.name)
        k, v = f.stem.split("_"); poses[k] = v

# 스프라이트 모양 폭 검사
import re
shapes = re.search(r"const SHAPES = \{(.*?)\n\};", tpl, re.S).group(1)
for name, body in re.findall(r"(\w+): \[(.*?)\]", shapes):
    rows = re.findall(r'"([^"]*)"', body)
    widths = {len(r) for r in rows}
    assert len(widths) == 1, f"shape {name} widths {widths}"

html = tpl.replace("/*__ZONES__*/[]", json.dumps(zones, ensure_ascii=False))
html = html.replace("/*__SPECIES__*/[]", json.dumps(sp, ensure_ascii=False))
html = html.replace("/*__INAT__*/{}", json.dumps(inat))

# 소리: sounds/<생물 번호>.mp3 파일이 있으면 함께 넣는다
import shutil
sounds = {}
snd_dir = root / "sounds"
if snd_dir.is_dir():
    (out_path.parent / "sounds").mkdir(parents=True, exist_ok=True)
    for f in sorted(snd_dir.glob("*.mp3")):
        if f.stem.isdigit():
            if f.resolve() != (out_path.parent / "sounds" / f.name).resolve():
                shutil.copy(f, out_path.parent / "sounds" / f.name)
            sounds[int(f.stem)] = "sounds/" + f.name
html = html.replace("/*__SOUNDS__*/{}", json.dumps(sounds))

# 배경 음악: music/<spring|summer|autumn|winter|evening|bgm>.mp3 (수노 등으로 선생님이 만든 곡). 출처는 music/credits.txt에 적기
music = {}
mu_dir = root / "music"
if mu_dir.is_dir():
    (out_path.parent / "music").mkdir(parents=True, exist_ok=True)
    for f in sorted(mu_dir.glob("*.mp3")):
        if f.stem in ("spring", "summer", "autumn", "winter", "evening", "bgm"):
            if f.resolve() != (out_path.parent / "music" / f.name).resolve():
                shutil.copy(f, out_path.parent / "music" / f.name)
            music[f.stem] = "music/" + f.name
html = html.replace("/*__MUSIC__*/{}", json.dumps(music))
print("music:", music)

# 선생님 사진: photos/<생물 번호>.jpg(.png/.webp) 와 photos/credits.json {"번호": "찍은 사람·날짜"}
photos = {}
ph_dir = root / "photos"
if ph_dir.is_dir():
    credits = {}
    if (ph_dir / "credits.json").exists():
        credits = json.loads((ph_dir / "credits.json").read_text(encoding="utf-8"))
    (out_path.parent / "photos").mkdir(parents=True, exist_ok=True)
    for f in sorted(ph_dir.iterdir()):
        if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and f.stem.isdigit():
            if f.resolve() != (out_path.parent / "photos" / f.name).resolve():
                shutil.copy(f, out_path.parent / "photos" / f.name)
            c = credits.get(f.stem, "선생님 촬영")
            if isinstance(c, str):
                c = {"credit": c}
            photos[int(f.stem)] = {"src": "photos/" + f.name, "credit": c.get("credit", "선생님 촬영"), "page": c.get("page")}
html = html.replace("/*__TREES__*/{}", json.dumps(trees, separators=(",", ":")))
html = html.replace("/*__POSES__*/{}", json.dumps(poses, separators=(",", ":")))
html = html.replace("/*__PHOTOS__*/{}", json.dumps(photos, ensure_ascii=False))
_mb = sum(f.stat().st_size for d in ("photos", "stickers", "stickers/tree", "stickers/pose", "sounds", "music") if (out_path.parent / d).is_dir() for f in (out_path.parent / d).glob("*") if f.suffix != ".json")
html = html.replace("/*__OFFLINE_MB__*/0", str(max(1, round(_mb / 1048576))))
print("photos:", len(photos))
print("sounds:", sounds)
out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(html, encoding="utf-8")
# 인터넷 없이 쓰기: 파일마다 내용 해시 목록을 sw.js에 넣음(새 판이 나와도 안 바뀐 파일은 다시 받지 않게). 판 번호는 그 목록으로 만듦
import hashlib
sw = root / "src" / "sw.js"
if sw.exists():
    assets = {}
    for d in ("photos", "stickers", "stickers/ani", "stickers/tree", "stickers/pose", "sounds", "music"):
        for f in sorted(x for x in (out_path.parent / d).glob("*") if x.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".mp3", ".ogg", ".wav", ".m4a")):
            assets[f"{d}/{f.name}"] = hashlib.sha256(f.read_bytes()).hexdigest()[:10]
    listed = json.dumps(assets, separators=(",", ":"))
    (out_path.parent / "sw.js").write_text(sw.read_text(encoding="utf-8").replace('"__ASSETS_VER__"', json.dumps(hashlib.sha256(listed.encode()).hexdigest()[:10])).replace("/*__ASSETS__*/{}", listed), encoding="utf-8")
print("wrote", out_path, len(html), "bytes")
