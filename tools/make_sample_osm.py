"""변환기 시험용 가짜 .osm 파일(실제 지도 아님)을 만든다."""
import math
import sys

lat0, lon0 = 37.6560, 126.7600
mx = 111320 * math.cos(math.radians(lat0)); my = 110540
nid = [0]
nodes, ways, rels = [], [], []


def node(xm, ym, tags=None):
    nid[0] += 1
    lat = lat0 + (300 - ym) / my; lon = lon0 + xm / mx
    t = "".join(f'<tag k="{k}" v="{v}"/>' for k, v in (tags or {}).items())
    nodes.append(f'<node id="{nid[0]}" lat="{lat:.7f}" lon="{lon:.7f}">{t}</node>')
    return nid[0]


def ellipse(cx, cy, rx, ry, n=36):
    ids = [node(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]
    return ids + [ids[0]]


def way(wid, nds, tags):
    t = "".join(f'<tag k="{k}" v="{v}"/>' for k, v in tags.items())
    ways.append(f'<way id="{wid}">' + "".join(f'<nd ref="{i}"/>' for i in nds) + t + "</way>")


way(1, ellipse(150, 150, 150, 150, 8), {"leisure": "park", "name": "일산호수공원"})
way(2, ellipse(190, 70, 90, 55), {})
way(3, ellipse(175, 70, 18, 12), {})
rels.append('<relation id="1"><member type="way" ref="2" role="outer"/><member type="way" ref="3" role="inner"/>'
            '<tag k="type" v="multipolygon"/><tag k="natural" v="water"/><tag k="name" v="일산호수"/></relation>')
way(4, ellipse(95, 185, 45, 30), {"natural": "water", "name": "자연학습원 연못"})
way(5, ellipse(60, 200, 18, 14), {"natural": "wetland", "wetland": "reedbed"})
way(6, ellipse(30, 70, 30, 50), {"natural": "wood"})
loop = ellipse(95, 185, 62, 44, 40)
way(7, loop, {"highway": "footway"})
way(8, [node(175, 95), node(175, 82)], {"highway": "footway", "bridge": "yes"})
way(9, [node(95, 229), node(95, 200)], {"highway": "footway", "bridge": "boardwalk"})
way(10, [node(5, 290), node(60, 240), node(95, 229)], {"highway": "footway"})
b = [node(20, 260), node(36, 260), node(36, 272), node(20, 272)]
way(11, b + [b[0]], {"building": "yes", "name": "자연학습원"})
g = [node(40, 280), node(70, 280), node(70, 292), node(40, 292)]
way(12, g + [g[0]], {"leisure": "garden"})
way(13, [node(160, 128), node(240, 128)], {"highway": "cycleway"})
node(130, 140, {"natural": "tree"})

xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<osm version="0.6">'
       f'<bounds minlat="{lat0:.7f}" minlon="{lon0:.7f}" maxlat="{lat0 + 300 / my:.7f}" maxlon="{lon0 + 300 / mx:.7f}"/>'
       + "".join(nodes) + "".join(ways) + "".join(rels) + "</osm>")
open(sys.argv[1] if len(sys.argv) > 1 else "sample.osm", "w", encoding="utf-8").write(xml)
