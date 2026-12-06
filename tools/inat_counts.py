"""아이내추럴리스트(iNaturalist)에서 일산호수공원 지도 범위의 관찰 기록 수를 센다.

사용: python -X utf8 tools/inat_counts.py   (data/species.json 을 먼저 만들어 둘 것)
결과: data/inat_counts.json  {"date": "...", "bbox": [...], "counts": {"학명": {"taxon": id, "n": 건수}}}
- 학생 기록은 보내지 않는다. 공개 API에 학명만 묻는다.
- 학명이 바뀐 생물도 아이내추럴리스트가 찾아 준 분류군(taxon) 번호로 센다.
"""
import json, sys, time, datetime, urllib.request, urllib.parse

BBOX = {"swlat": 37.6453, "swlng": 126.74459, "nelat": 37.66704, "nelng": 126.78476}  # real/map.osm 범위
API = "https://api.inaturalist.org/v1/"
# 아이내추럴리스트가 다른 학명으로 묶어 둔 생물 (게임 학명 → 아이내추럴리스트 학명)
INAT_NAME = {"Cyprinus carpio": "Cyprinus rubrofuscus", "Trachemys scripta elegans": "Trachemys scripta",
             "Buxus sinica var. koreana": "Buxus sinica", "Syringa oblata var. dilatata": "Syringa oblata"}
UA = {"User-Agent": "ilsan-eco-classroom-game/1.0"}


def get(path, **q):
    url = API + path + "?" + urllib.parse.urlencode(q)
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.load(r)
        except Exception as e:
            print("  다시 시도", k + 1, e)
            time.sleep(5 * (k + 1))
    raise SystemExit("API 응답 없음: " + url)


def taxon_of(sci):
    sci = INAT_NAME.get(sci, sci)
    d = get("taxa", q=sci, per_page=10)
    res = d.get("results", [])
    for t in res:  # 정확히 같은 이름 먼저
        if t.get("name", "").lower() == sci.lower():
            return t["id"]
    for t in res:  # 이전 학명(동의어)으로 찾은 경우
        if sci.lower() in [n.lower() for n in t.get("matched_term", "").split("|")]:
            return t["id"]
    return res[0]["id"] if res else None


def main():
    sp = json.load(open("data/species.json", encoding="utf-8"))
    out = {"date": datetime.date.today().isoformat(), "bbox": BBOX, "counts": {}}
    try:
        old = json.load(open("data/inat_counts.json", encoding="utf-8"))["counts"]
    except Exception:
        old = {}
    for s in sp:
        sci = s["sci"]
        tid = (None if sci in INAT_NAME else (old.get(sci) or {}).get("taxon")) or taxon_of(sci)
        time.sleep(1)
        if not tid:
            print("못 찾음", s["name"], sci)
            continue
        n = get("observations", taxon_id=tid, verifiable="true", per_page=0, **BBOX)["total_results"]
        time.sleep(1)
        out["counts"][sci] = {"taxon": tid, "n": n}
        print(s["id"], s["name"], tid, n)
    json.dump(out, open("data/inat_counts.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("저장:", len(out["counts"]), "종")


if __name__ == "__main__":
    main()
