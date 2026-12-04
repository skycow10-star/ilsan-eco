# 일산호수공원 생태 탐험 · 습지 구역

학생들이 현장체험을 가기 전에 해보는 생태 탐험 게임입니다.
일산호수공원 습지 구역(자연학습장 ~ 약초섬 ~ 달맞이섬)을 실제 지도(OpenStreetMap) 그대로 걸으며,
계절마다 나타나는 새·곤충·식물을 찾아 사진을 찍고 도감을 채웁니다.

- 플레이: https://skycow10-star.github.io/ilsan-eco/
- 휴대폰·태블릿(조이스틱), 크롬북·PC(키보드) 모두 지원
- 기록은 각 학생 기기의 브라우저에만 저장되며, 어디로도 전송되지 않습니다.

## 생태탐험 다섯 가지 약속
1. 길로만 다녀요 (꽃밭에 들어가면 −2점)
2. 조용히, 천천히 움직여요 (달리다 동물을 놀라게 하면 −3점)
3. 알맞은 거리에서 지켜봐요 (너무 가까이 가서 놀라게 하면 −3점)
4. 눈과 사진으로만 담아요
5. 계절마다 다시 찾아와요 (계절 도장)

## 폴더 구성
| 경로 | 내용 |
|---|---|
| `index.html` | 완성된 게임(이 파일 하나로 실행) |
| `src/game.html` | 게임 원본(지도·생물 데이터가 들어가기 전) |
| `data/species.json` | 습지 생물 33종 데이터 |
| `data/real_wetland.json` | 실제 지도로 만든 습지 구역 타일맵(5m 단위) |
| `data/temp_map.json` | 처음에 쓰던 임시 맵 |
| `tools/` | 지도 변환기, 생물 데이터, 빌드 도구 |

## 다시 만들기
```bash
python3 tools/species.py data/species.json
python3 tools/osm_to_tilemap.py map.osm data/real_wetland.json --cell 5 \
    --bbox 37.6573,126.7574,37.66405,126.7660 --park 일산호수공원
python3 tools/build.py data/real_wetland.json index.html
```
`map.osm`은 openstreetmap.org에서 일산호수공원을 띄운 뒤 '내보내기(Export)'로 받습니다.

## 출처
- 지도: © OpenStreetMap 기여자, ODbL 라이선스 (https://www.openstreetmap.org/copyright)
- 생물 정보: 교사 검토 자료(습지 생물 목록)
