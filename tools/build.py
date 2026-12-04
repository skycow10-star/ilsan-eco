"""게임 템플릿에 맵과 생물 데이터를 넣어 하나의 HTML 파일로 만든다.

사용법: python3 tools/build.py [맵.json] [출력.html]
"""
import json
import pathlib
import sys

root = pathlib.Path(__file__).resolve().parent.parent
map_path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else root / "data" / "temp_map.json"
out_path = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else root / "dist" / "index.html"

tpl = (root / "src" / "game.html").read_text(encoding="utf-8")
m = json.loads(map_path.read_text(encoding="utf-8"))
sp = json.loads((root / "data" / "species.json").read_text(encoding="utf-8"))

# 스프라이트 모양 폭 검사
import re
shapes = re.search(r"const SHAPES = \{(.*?)\n\};", tpl, re.S).group(1)
for name, body in re.findall(r"(\w+): \[(.*?)\]", shapes):
    rows = re.findall(r'"([^"]*)"', body)
    widths = {len(r) for r in rows}
    assert len(widths) == 1, f"shape {name} widths {widths}"

assert len(m["rows"]) == m["h"] and all(len(r) == m["w"] for r in m["rows"]), "map size"

html = tpl.replace("/*__MAP__*/null", json.dumps(m, ensure_ascii=False))
html = html.replace("/*__SPECIES__*/[]", json.dumps(sp, ensure_ascii=False))

# 소리: sounds/<생물 번호>.mp3 파일이 있으면 함께 넣는다
import shutil
sounds = {}
snd_dir = root / "sounds"
if snd_dir.is_dir():
    (out_path.parent / "sounds").mkdir(parents=True, exist_ok=True)
    for f in sorted(snd_dir.glob("*.mp3")):
        if f.stem.isdigit():
            shutil.copy(f, out_path.parent / "sounds" / f.name)
            sounds[int(f.stem)] = "sounds/" + f.name
html = html.replace("/*__SOUNDS__*/{}", json.dumps(sounds))
print("sounds:", sounds)
out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(html, encoding="utf-8")
print("wrote", out_path, len(html), "bytes")
