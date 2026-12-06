# 인수인계: 일산호수공원 생태 탐험 게임

이 파일은 다음 작업자(다른 계정의 Claude Code 포함)를 위한 인수인계 문서입니다. 작업을 시작하기 전에 끝까지 읽어 주세요.
사용자는 초등학교 선생님이고 한국어로 대화합니다. 코드 설명보다 결과와 수업에서 쓰는 방법을 쉬운 말로 알려 주세요.

## 1. 무엇을 만드는가
- 학생들이 일산호수공원 현장체험을 **가기 전에** 해 보는 픽셀아트 생태 탐험 게임입니다. 수업은 **2027년(내년)**에 합니다.
- 실제 지도(OpenStreetMap)로 만든 공원을 걸으며 계절·시간대별 동식물·곤충을 찾아 사진을 찍고 도감을 채웁니다.
- 처음 참고한 것은 '어청도 탐조 사진 게임' 스크린샷입니다. 주제를 탐조에서 환경체험·생태교육으로 바꿨습니다.
- 학생은 주로 **휴대폰**으로 하고, 크롬북·PC(키보드)도 지원합니다.
- 배포 주소: https://skycow10-star.github.io/ilsan-eco/ (GitHub Pages, main 브랜치 루트)

## 2. 지금 상태 (2026-12-06 기준)
- 구역 4개: 🌾 습지(시작) · 🏛️ 광장 · 🌷 꽃밭 · 🌲 숲. 지도 끝까지 걸어가거나 전체 지도의 구역 탭을 눌러 이동합니다.
- 생물 132종: 습지 42, 숲 35, 꽃밭 28, 광장 27. 목록은 `data/species_list.csv`에 있습니다. 2026-12-06에 노린재·귀뚜라미 같은 우리나라 곤충, 들풀, 새, 가로수 29종을 더했고(74–102번), 이어서 아이내추럴리스트에 일산호수공원 관찰 기록이 있는 22종(맹꽁이·꾀꼬리·황조롱이·후투티·수양버들 등, 103–124번), 관찰 나무 8종(목련·칠엽수·대왕참나무·백합나무·자작나무·산딸나무·모과나무·감나무, 125–132번)을 더했습니다.
- 공원 관찰 기록: `python -X utf8 tools/inat_counts.py`가 아이내추럴리스트 공개 API에 학명만 물어 지도 범위(`real/map.osm`)의 관찰 건수를 세어 `data/inat_counts.json`에 씁니다. build.py가 이를 `sp.inat=[건수, 분류군 번호]`로 넣고, 도감·사진 화면에 '🔎 진짜 공원 기록 N건 · 사진 보기' 줄(`inatRow`)이 나옵니다. 학기마다 한 번 다시 돌리면 됩니다.
- **그림 방식(2026-12-06부터 새 방식이 기본, 옛 그림은 주소 끝 `?classic`):** `STYLE2`. 나무는 잎 덩어리마다 빛·그림자를 주는 `paintClumps`로 그린다(보통 나무 `makeTree2`: `TREE_KINDS` 14가지 = 둥근·기둥형·넓은·달걀·원뿔 바늘잎·작은·두 갈래 줄기 × 색 기울기, 좌우 뒤집기 `p.fl`, 바늘잎·소나무는 겨울에도 잎+눈, 관찰 나무 `spTreeImg2`: 원래 `CROWN` 모양·꽃·열매·단풍 그대로 1.2배). 공원 밖 숲은 `canopy2`, 풀밭 햇빛 얼룩은 `dapple2`, 나무 그림자는 땅 그림에 미리 굽는다. 화면 위 옅은 공기·햇살·가장자리 그늘은 CSS 층 `#atm`(캔버스로 그리면 휴대폰에서 느림). 나무 뒤에 탐험가나 못 찍은 생물이 있으면 그 나무를 반투명하게(`behindTree`).
- **속도:** 땅 바탕 무늬는 칸마다 그리지 않고 `noiseTile` 6가지를 찍고, 숲 지붕은 타일 한 줄씩 픽셀 버퍼로 붙인다. 구역 이동은 컴퓨터에서 0.2~0.3초, 4배 느린 휴대폰 조건에서 약 1.1초, 화면은 36~42프레임(옛 그림 46).
- 새가 놀라 날아갈 때는 날개 편 그림 두 장(`FLY_ROWS`, `flySpr`)을 번갈아 그려 파닥입니다.
- 도감 실제 사진 132/132 (118 대벌레는 Commons에 우리 대벌레(Ramulus mikado) 사진이 없어 가까운 종 사진). 도감 사진은 잘리지 않게 통째로 보여 줍니다(`object-fit: contain`).
- 들어간 기능
  - 탐험가 프로필: 반·번호나 모둠 이름으로 기기 안에 사람별 저장
  - 튜토리얼 9단계: 물총새 박사 '반짝이'가 안내
  - 수업 모드: 교사가 링크와 QR을 만들고, 제한 시간이 끝나면 결과 카드
  - 관찰 퀴즈, 닮은꼴 비교(15쌍), 오늘의 미션
  - 행동 기록: 찍을 때 생물이 하던 행동을 게임이 알려 주고 자동으로 기록합니다. 픽셀 그림으로는 행동을 구별하기 어려워서 '행동 맞히기' 퀴즈는 뺐습니다(선생님 요청).
  - 관찰 나무 22종(은행·왕벚·메타세쿼이아·소나무·상수리·느티·이팝·양버즘·회화·단풍·배롱·아까시·계수·수양버들(`weep`)·목련·칠엽수·대왕참·백합·자작(`birch` 흰 껍질)·산딸·모과·감). 새 그림에서는 1.5배 크게(`spTreeImg2`, 겨울엔 새로 그린 가지·겨울눈·까치밥), 종마다 2×DENSITY 그루. 맞는 서식지 자리가 모자라면 그 구역의 다른 빈 나무 자리에 심음: 지도의 나무 한 그루를 그 종의 큰 나무 그림으로 바꿉니다. 달마다 잎 색·꽃·열매가 바뀌고, 찍기 전엔 발밑이 빛나고, 찍으면 이름표가 붙습니다. 보통 나무는 일부러 차분한 색(분홍 꽃·빨간 단풍 없음)으로 그립니다.
  - 계절 풍경, 합성 효과음, 미니맵과 전체 지도
- 생태탐험 다섯 가지 약속: 길로만, 조용히·천천히, 알맞은 거리, 눈과 사진으로만, 계절마다 다시. 어기면 지킴이 점수가 깎입니다.
- 자동 테스트(`tests/`) 5개 모두 오류 없이 통과했습니다. **실제 휴대폰 확인은 아직 안 했습니다.**

## 3. 꼭 지킬 것
- **학생 개인정보:** 기록은 학생 기기의 localStorage에만 저장하고 서버로 보내지 않습니다. 이름은 반·번호나 모둠명만 받습니다. 위치(GPS)는 학교 방침과 동의 없이는 수집하지 않습니다.
- **생물 정보:** 1–22번은 선생님이 확인했습니다. 23–124번은 선생님이 "임의로 넣어도 된다, 우리나라 생물 위주로"라고 맡겨서 Claude가 정했습니다(2026-12-06). 새 종도 우리나라에서 흔히 볼 수 있는 종으로 고르고, 넣은 종은 선생님께 알려 주세요.
- **소리:** 유튜브 소리는 쓰지 않기로 했습니다. 실제 울음소리는 xeno-canto(CC 라이선스, 출처 표기)나 선생님 녹음만 씁니다. 지금은 효과음을 WebAudio로 합성해서 씁니다.
- **사진:** 위키미디어 공용(자유 라이선스) 사진만 씁니다. 저작자와 라이선스는 `photos/credits.json`에 있고 도감에 표시됩니다. 선생님 사진이 있으면 그것을 먼저 씁니다.
- **외부 라이브러리:** 쓰지 않습니다. 예외는 QR 코드(qrcodejs, cdnjs에서 필요할 때만 불러옴) 하나입니다.
- **수정 위치:** `index.html`은 빌드 결과물입니다. 직접 고치지 말고 `src/game.html`을 고친 뒤 빌드하세요.
- **커밋:** 메시지는 한국어로 짧게 씁니다(예: "구역 확장: …").

## 4. 폴더 구성
| 경로 | 내용 |
|---|---|
| `index.html` | 완성된 게임. 이 파일 하나로 실행되며 GitHub Pages가 이 파일을 띄웁니다 |
| `src/game.html` | 게임 원본(약 2,100줄, 바닐라 JS + canvas). 자리표시 `/*__ZONES__*/[]`, `/*__SPECIES__*/[]`, `/*__SOUNDS__*/{}`, `/*__PHOTOS__*/{}`에 빌드 때 데이터가 들어갑니다 |
| `tools/species.py` | **생물 데이터의 원본.** 실행하면 `data/species.json`을 만듭니다 |
| `tools/osm_to_tilemap.py` | `.osm`을 5m 타일맵으로 바꾸는 변환기 |
| `tools/zone_post.py`, `tools/zone_*.cfg.json`, `tools/make_zones.sh` | 광장·꽃밭·숲 구역 생성. 꽃밭(화단), 나무, 이름표, 시작 위치를 덧붙입니다 |
| `tools/build.py` | 데이터, 사진, 소리를 `src/game.html`에 넣어 `index.html`을 만듭니다 |
| `tools/fetch_photos.py` | 위키미디어에서 생물 사진을 받습니다(GitHub Actions에서 실행) |
| `tools/check.py`, `tools/preview_map.py` | 데이터 검사, 지도 미리보기 이미지 |
| `tools/make_temp_map.py`, `tools/make_sample_osm.py` | 초기 임시 맵용(지금은 안 씀) |
| `data/zones.json` | 구역 목록: 습지 `real_wetland.json`, 광장 `zone_plaza.json`, 꽃밭 `zone_flower.json`, 숲 `zone_forest.json` |
| `data/species.json`, `data/species_list.csv` | 생물 데이터, 선생님 확인용 표 |
| `photos/N.jpg`, `photos/credits.json` | 도감 사진(N = 생물 번호)과 출처 |
| `real/map.osm` | 선생님이 openstreetmap.org에서 받은 원본 지도 |
| `tests/` | Playwright 자동 테스트 |
| `.github/workflows/photos.yml` | 아래 6장 참고 |

## 5. 빌드와 테스트
```bash
python3 tools/species.py data/species.json        # 생물을 고쳤을 때
bash tools/make_zones.sh real/map.osm             # 광장·꽃밭·숲 지도를 다시 만들 때
python3 tools/build.py data/zones.json index.html # 항상 마지막에

pip install playwright && playwright install chromium   # 처음 한 번
python3 tests/t_zone.py         # 구역 4개, 구역별 생물, 걸어서 구역 넘기
python3 tests/t_tut.py touch    # 튜토리얼(휴대폰 화면)
python3 tests/t_tut2.py         # 튜토리얼 세부
python3 tests/t_class.py        # 수업 링크, 퀴즈, 결과 카드
python3 tests/t_all.py touch    # 계절, 행동, 비교, 미션
```
- 테스트는 기본으로 저장소의 `index.html`을 엽니다. 다른 파일은 `GAME=경로`, 스크린샷 폴더는 `OUT=폴더`, 크롬 경로는 `CHROME=경로`로 바꿉니다.
- 모두 마지막 줄에 `no errors`가 나와야 합니다.
- 스크린샷을 직접 열어 화면을 꼭 확인하세요. 버튼 겹침, 휴대폰에서 글자 줄바꿈 같은 문제는 오류로 안 잡힙니다.
- 습지 지도는 `make_zones.sh`에 없습니다. 다시 만들려면 README의 `osm_to_tilemap.py` 명령에 `--tree-density`를 지금(나무 1,776그루)에 맞게 조정해서 실행하세요. 웬만하면 `data/real_wetland.json`을 그대로 쓰세요.

## 6. 사진 자동 받기 (GitHub Actions)
- `data/species.json`이나 `tools/fetch_photos.py`를 main에 푸시하면 워크플로가 돕니다.
- 하는 일: 새 생물 사진을 위키미디어에서 받아 `photos/`에 저장하고, `index.html`을 다시 빌드해서 커밋합니다.
- 그러니 푸시한 뒤에는 **`git pull`부터** 하세요. 안 하면 충돌이 납니다.
- 받은 사진은 꼭 눈으로 확인하세요(밀착 인화지처럼 모아 보기 권장).
- 위키백과 대표 사진이 맞지 않으면 `tools/fetch_photos.py`의 `FILES`에 `번호: "공용 파일 이름"`을 적고 `python3 tools/fetch_photos.py --only 번호`로 다시 받습니다. 2026-12-06에 아시아실잠자리·청설모(한국 청설모)·말매미·민들레·산수유를 이렇게 바꿨습니다.

## 7. 코드 지도 (`src/game.html`)
줄 번호는 대략입니다. 함수 이름으로 찾으세요.

**지도와 구역**
- 타일 문자
  - 땅: g 풀, p 길, k 광장, b 다리·데크, l 화단, t 나무, B 건물
  - 물: D 깊은 물, W 잔잔한 물, s 얕은 물, r 갈대
  - X 공원 밖
- 서식지 `HAB`(`computeHab`): deep, pond, shallow, reed, grassNear, shoreTree, air, forestTree, parkTree, forestGround, lawn, flower, plaza, shrub
- 구역 관련 함수: `setZone(i)`, `goZone(i, where, quiet)`, `edgeCheck()`(지도 끝에서 위·경도로 옆 구역 찾기), `zoneHas`
- 구역마다 사는 생물: `isHome`, `livesHere`, `WIDE`
  - 생물은 자기 `zone`에서 주로 나옵니다.
  - `WIDE`에 든 흔한 종만 다른 구역에도 35% 정도 나옵니다.
- 생물 배치: `spawnAll`, `placeCreature`

**생물 그림과 행동**
- 그림: `SHAPES`(픽셀 모양, 한 모양 안의 줄 길이는 모두 같아야 함), `FLYERS`, `TRUNK`
- 행동: `BEH`(행동 종류와 그림), `SP_BEH`(종별 행동), `behTick`, 사진 화면의 행동 기록 `behNote`

**계절과 효과음**
- 계절: `applySeason`, `drawGround(season)`, `makeTree`, 파티클(꽃잎, 낙엽, 눈, 반딧불)
- 관찰 나무: `TREE_STYLE`(종별 모양·색·꽃·열매), `spTreeImg`, `treeDraw`, `treePlate`. `placeCreature`가 지도 나무(props)에 `p.sp`를 달아 바꿔 그립니다.
- 시간대: `todsOf`, `activeNow`
- 화면 확대: `resize()`. 휴대폰(짧은 쪽 600px 미만)은 짧은 쪽에 타일 11칸쯤, 컴퓨터는 22×13칸이 보이게 `Z`를 정합니다.
- 효과음: `SFX` 객체

**화면과 수업**
- 튜토리얼: `TUT_STEPS`, `tutSpawn`, `tutPick`
  - 튜토리얼 동물은 달릴 때만 도망갑니다.
  - 건너뛰기는 두 번 눌러야 합니다.
- 수업 모드: `CLASS`, `startSession`, `openTeacher`, `openClassResult`
  - URL 파라미터: `?c=반&m=월&t=시간대&min=제한분&n=…&z=구역`
- 도감 사진: `photoBlock`(로컬 사진이 먼저, 없으면 위키백과에서 바로 불러옴)
- 비교·미션: `PAIRS`, `MISSION_DEFS`, `missionEnsure`
- 저장: localStorage 키 `ilsan-wetland-v2:p:<탐험가이름>`

**테스트용**
- `window.__game`으로 테스트 스크립트가 게임 안을 들여다봅니다. 함수를 지우거나 이름을 바꿀 때 같이 고치세요.

## 8. 남은 일 (우선순위 순)
1. **실제 휴대폰 확인:** 선생님이 해 보고 말해 주기로 했습니다.
2. **생태 사이트 자료 넣기:** 생태 사이트 폴더의 `export/for-ilsan-eco` 자료(우리 동네 장소, 차시 연결, 밖 활동)를 도감에 넣는 방안을 제안했고 선생님 답을 기다립니다. 부들→12·13차시 연결은 잘못된 것이라 빼야 합니다.
3. **사진 정리:** 끝났습니다(2026-12-06). 선생님 사진이 생기면 그것으로 바꿉니다.
4. **실제 울음소리:** 빌드가 `sounds/N.mp3`를 넣는 기능은 이미 있습니다. 파일만 넣으면 됩니다.
5. **구역 사이 이동 점검:** 지금 확인한 것은 습지에서 광장으로 넘어가는 것 하나뿐입니다. 다른 방향도 확인해 주세요.
6. **나중에 할 것(선생님과 아직 상의 중):**
   - '내가 찍은 사진' 칸, 관찰 기록지 출력
   - 현장 모드: GPS로 내 위치 표시, 교사가 "여기로 모이세요" 핀 찍기. 개인정보 때문에 시범 수업 뒤에 정하기로 했습니다.
   - 결과 모으기, 성사체육공원 지도 추가

## 9. 이전 작업 환경에 관한 메모
- 이전 작업자(Claude, 다른 계정)는 OSM·위키미디어에 직접 접속할 수 없어서 사진을 GitHub Actions로 받았습니다. 새 환경에서 인터넷이 되면 `python3 tools/fetch_photos.py`를 직접 돌려도 됩니다.
- 이전 계정의 claude.ai 아티팩트(게임 사본, 생물 표)는 그 계정에만 있습니다. 공식 배포본은 GitHub Pages 하나로 보세요.
- GitHub Pages 설정은 선생님이 저장소 Settings에서 직접 켰습니다(main, 루트).
