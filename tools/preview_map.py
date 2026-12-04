"""타일맵 JSON을 색 그림(PNG)으로 미리 본다."""
import json, sys
from PIL import Image
COL = {"g": (106,168,79), "t": (47,107,52), "p": (220,201,154), "k": (200,195,185), "b": (167,116,74),
       "l": (200,90,140), "D": (58,120,184), "W": (74,144,196), "s": (106,174,212), "r": (150,160,90), "B": (154,90,58), "X": (20,50,30)}
m = json.load(open(sys.argv[1], encoding="utf-8"))
sc = int(sys.argv[3]) if len(sys.argv) > 3 else 3
im = Image.new("RGB", (m["w"], m["h"]))
im.putdata([COL.get(c, (255, 0, 255)) for row in m["rows"] for c in row])
im = im.resize((m["w"] * sc, m["h"] * sc), Image.NEAREST)
im.save(sys.argv[2]); print(m["w"], m["h"], m["labels"], m["waterLabels"], m["start"])
