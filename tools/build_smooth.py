"""부드러운 지도 시험판 smooth.html 만들기. 본 게임(index.html)과 기록(localStorage·IndexedDB)이 섞이지 않게 이름을 바꿔 둔다.
사용법: python -X utf8 tools/build_smooth.py"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
zones = [{"key": "seongsago", "label": "성사고등학교", "icon": "🏫", "map": "smooth_seongsago.json", "homes": ["광장", "꽃밭"], "far": True}]
zp = ROOT / "data/_smooth_zones.json"
zp.write_text(json.dumps(zones, ensure_ascii=False), encoding="utf-8")
try:
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/build.py"), str(zp), str(ROOT / "smooth.html")], check=True, stdout=subprocess.DEVNULL)
finally:
    zp.unlink()
f = ROOT / "smooth.html"
t = f.read_text(encoding="utf-8")
for a, b in (('"ilsan-wetland-v2"', '"ilsan-smooth-trial"'), ('"ilsan-eco-field"', '"ilsan-smooth-field"'), ('"ilsan-eco:', '"ilsan-smooth:')):
    assert a in t, a
    t = t.replace(a, b)
f.write_text(t, encoding="utf-8")
print("smooth.html", len(t))
