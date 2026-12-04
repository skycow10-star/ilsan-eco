#!/bin/sh
# 일산호수공원 광장·꽃밭·숲 구역 지도를 만든다 (map.osm 필요)
set -e
OSM=${1:-real/map.osm}
python3 tools/osm_to_tilemap.py "$OSM" data/zone_plaza.json --cell 5 --bbox 37.6545,126.7600,37.6592,126.7692 --park 일산호수공원 --reed-shore 0.12 --seed 21
python3 tools/osm_to_tilemap.py "$OSM" data/zone_flower.json --cell 5 --bbox 37.6503,126.7615,37.6555,126.7697 --park 일산호수공원 --reed-shore 0.12 --seed 22
python3 tools/osm_to_tilemap.py "$OSM" data/zone_forest.json --cell 5 --bbox 37.6488,126.7655,37.6546,126.7727 --park 일산호수공원 --reed-shore 0.15 --seed 23
python3 tools/zone_post.py data/zone_plaza.json tools/zone_plaza.cfg.json
python3 tools/zone_post.py data/zone_flower.json tools/zone_flower.cfg.json
python3 tools/zone_post.py data/zone_forest.json tools/zone_forest.cfg.json
