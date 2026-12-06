"""위키백과 대표 사진(위키미디어 공용, 자유 라이선스)을 받아 photos/ 에 저장한다.

- photos/<생물 번호>.jpg 와 photos/credits.json 을 만든다.
- credits.json 에서 source 가 "teacher" 인 사진(선생님 사진)은 건드리지 않는다.
- 이미 받은 사진은 다시 받지 않는다(--force 로 다시 받기).
GitHub Actions(.github/workflows/photos.yml)에서 실행된다.
"""
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
PHOTOS = ROOT / "photos"
UA = "ilsan-eco/1.0 (school ecology education game; https://github.com/skycow10-star/ilsan-eco)"
WIDTH = 640

# 위키백과 대표 사진이 맞지 않는 종은 위키미디어 공용 파일 이름을 직접 정한다 (생물 번호: 파일 이름)
FILES = {
    5: "Ischnura asiatica (male).jpg",        # 아시아실잠자리: 대표 사진 없음
    41: "A squirrel in South Korea.jpg",      # 청설모: 유럽 붉은다람쥐 대신 한국 청설모
    43: "Cryptotympana atrata.jpg",           # 말매미: 옛 도감 그림 대신 사진
    61: "Paardenbloem (Taraxacum officinale) 06.JPG",  # 민들레: 그림 대신 사진
    71: "Cornus officinalis 6.jpg",           # 산수유: 그림 대신 사진
    79: "Cercidiphyllum japonicum 6zz.jpg",   # 계수나무: 하트 모양 잎
    84: "Plantago asiatica-IMG 20180411 123151.jpg",  # 질경이
    87: "98662700 Nezara antennata.png",      # 풀색노린재
    90: "Japanese tiger beetle (Cicindela chinensis ssp. japonica) (20712070849).jpg",  # 길앞잡이
    93: "Aegithalos caudatus magnus, Hongneung Arboretum, Seoul, South Korea 1.jpg",  # 오목눈이: 한국 아종
    96: "Graphosoma rubrolineatum 070708a.JPG",  # 홍줄노린재
    98: "Teleogryllus emma Hyogo.jpg",        # 왕귀뚜라미
    138: "Syringa oblata ssp. dilatata, Arnold Arboretum - IMG 5986.JPG",  # 수수꽃다리: 꽃 핀 모습
    139: "Cornus-controversa-habitus.jpg",   # 층층나무: 원예 품종 대신 층층 모양 전체
}


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def strip(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html or "")).strip()


def page_images(host, titles):
    q = urllib.parse.urlencode({"action": "query", "format": "json", "redirects": 1, "prop": "pageimages",
                                "piprop": "name", "pilimit": 50, "titles": "|".join(titles)})
    j = get_json(f"https://{host}/w/api.php?{q}")["query"]
    back = {t: t for t in titles}
    for n in j.get("normalized", []):
        back[n["to"]] = back.get(n["from"], n["from"])
    for r in j.get("redirects", []):
        back[r["to"]] = back.get(r["from"], r["from"])
    return {back.get(p["title"], p["title"]): p["pageimage"] for p in j.get("pages", {}).values() if "pageimage" in p}


def main():
    force = "--force" in sys.argv
    # --only 5,41 : 이 번호들만 다시 받는다
    only = None
    if "--only" in sys.argv:
        only = {int(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")}
    species = json.loads((ROOT / "data" / "species.json").read_text(encoding="utf-8"))
    PHOTOS.mkdir(exist_ok=True)
    cpath = PHOTOS / "credits.json"
    credits = json.loads(cpath.read_text(encoding="utf-8")) if cpath.exists() else {}

    # 글자로만 적힌 항목은 선생님이 직접 적은 것(선생님 사진)으로 본다
    def is_teacher(i):
        c = credits.get(str(i))
        return isinstance(c, str) or (isinstance(c, dict) and c.get("source") == "teacher")

    todo = [s for s in species
            if not is_teacher(s["id"])
            and (only is None or s["id"] in only)
            and (force or only or not (PHOTOS / f"{s['id']}.jpg").exists())]
    if not todo:
        print("받을 사진이 없습니다."); return

    files = {s["id"]: FILES[s["id"]] for s in todo if s["id"] in FILES}
    en = page_images("en.wikipedia.org", [s["sci"] for s in todo])
    for s in todo:
        if s["id"] not in files and s["sci"] in en:
            files[s["id"]] = en[s["sci"]]
    miss = [s for s in todo if s["id"] not in files]
    if miss:
        ko = page_images("ko.wikipedia.org", [s["name"] for s in miss])
        for s in miss:
            if s["name"] in ko:
                files[s["id"]] = ko[s["name"]]

    names = sorted(set(files.values()))
    meta = {}
    for i in range(0, len(names), 40):
        part = ["File:" + n for n in names[i:i + 40]]
        q = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "imageinfo",
                                    "iiprop": "url|extmetadata", "iiurlwidth": WIDTH,
                                    "iiextmetadatafilter": "Artist|LicenseShortName|LicenseUrl", "titles": "|".join(part)})
        j = get_json(f"https://commons.wikimedia.org/w/api.php?{q}")["query"]
        back = {n["to"]: n["from"] for n in j.get("normalized", [])}
        for p in j.get("pages", {}).values():
            if "missing" in p or not p.get("imageinfo"):
                continue  # 위키미디어 공용에 없는 파일(자유 라이선스가 아닐 수 있음)은 쓰지 않는다
            ii = p["imageinfo"][0]; em = ii.get("extmetadata", {})
            meta[back.get(p["title"], p["title"]).replace("File:", "")] = {
                "url": ii.get("thumburl") or ii["url"], "page": ii["descriptionurl"],
                "artist": strip(em.get("Artist", {}).get("value")) or "작자 미상",
                "license": strip(em.get("LicenseShortName", {}).get("value")) or "자유 라이선스",
            }

    for s in todo:
        m = meta.get(files.get(s["id"], ""))
        if not m:
            print(f"{s['id']:>2} {s['name']}: 사진 없음"); continue
        req = urllib.request.Request(m["url"], headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            (PHOTOS / f"{s['id']}.jpg").write_bytes(r.read())
        credits[str(s["id"])] = {"credit": f"{m['artist']} · {m['license']} · 위키미디어 공용", "page": m["page"],
                                 "file": files[s["id"]], "source": "wikimedia"}
        print(f"{s['id']:>2} {s['name']}: {files[s['id']]} ({m['license']})")
        time.sleep(0.5)

    cpath.write_text(json.dumps(credits, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
