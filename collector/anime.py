"""Anime / manga new releases.

- Syobocal (しょぼいカレンダー, Japan): first-episode broadcasts of new TV anime in the next 40 days (exact dates)
- AniList: upcoming popular anime (movies, streaming), new manga, and cover images
"""
from __future__ import annotations

import re
import time
from datetime import datetime, timedelta, timezone

import requests

JST = timezone(timedelta(hours=9))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130 Safari/537.36"}
ANILIST = "https://graphql.anilist.co"


def _tag(block: str, name: str) -> str:
    m = re.search(f"<{name}>(.*?)</{name}>", block, re.S)
    return m.group(1).strip() if m else ""


def syobocal_premieres(days: int = 40) -> list[dict]:
    now = datetime.now(JST)
    rng = f"{now:%Y%m%d}_000000-{(now + timedelta(days=days)):%Y%m%d}_235959"
    try:
        x = requests.get("https://cal.syoboi.jp/db.php", params={"Command": "ProgLookup", "Range": rng}, headers=UA, timeout=40).text
    except Exception as ex:
        print("syobocal fail", type(ex).__name__)
        return []
    first: dict[str, dict] = {}
    for it in re.findall(r"<ProgItem [^>]*>(.*?)</ProgItem>", x, re.S):
        flag = int(_tag(it, "Flag") or 0)
        if _tag(it, "Count") != "1" or not flag & 2 or flag & 8:  # 2 = new series, 8 = rerun
            continue
        tid, st = _tag(it, "TID"), _tag(it, "StTime")
        if tid and (tid not in first or st < first[tid]["st"]):
            first[tid] = {"tid": tid, "st": st}
    if not first:
        return []
    out = []
    tids = list(first)
    for i in range(0, len(tids), 40):
        try:
            t = requests.get("https://cal.syoboi.jp/db.php", params={"Command": "TitleLookup", "TID": ",".join(tids[i:i + 40])},
                             headers=UA, timeout=40).text
        except Exception:
            continue
        for blk in re.findall(r"<TitleItem [^>]*>(.*?)</TitleItem>", t, re.S):
            tid, cat = _tag(blk, "TID"), _tag(blk, "Cat")
            if tid not in first or cat not in ("1", "7"):  # 1 = anime, 7 = OVA
                continue
            st = first[tid]["st"]
            out.append({"key": f"syobo{tid}", "title": _tag(blk, "Title"), "kind": "TV 애니", "date": st[:10], "time": st[11:16],
                        "studio": "", "image": "", "url": f"https://cal.syoboi.jp/tid/{tid}", "src": "しょぼいカレンダー", "type": "anime"})
        time.sleep(1)
    print("syobocal premieres", len(out))
    return out


def _gql(query: str, variables: dict | None = None) -> dict:
    r = requests.post(ANILIST, json={"query": query, "variables": variables or {}}, headers=UA, timeout=30)
    r.raise_for_status()
    return r.json()["data"]


FIELDS = "id title{native romaji english} startDate{year month day} format status studios(isMain:true){nodes{name}} coverImage{extraLarge large} bannerImage siteUrl popularity"


def _date(sd: dict) -> str:
    if not sd or not sd.get("year"):
        return ""
    if sd.get("month") and sd.get("day"):
        return f"{sd['year']:04d}-{sd['month']:02d}-{sd['day']:02d}"
    if sd.get("month"):
        return f"{sd['year']:04d}-{sd['month']:02d}"
    return f"{sd['year']:04d}"


FMT = {"TV": "TV 애니", "TV_SHORT": "TV 애니(단편)", "MOVIE": "극장판", "ONA": "웹 애니", "OVA": "OVA", "SPECIAL": "특별편",
       "MANGA": "만화", "ONE_SHOT": "단편 만화", "NOVEL": "라이트노벨"}


def _row(m: dict, typ: str) -> dict:
    return {"key": f"anilist{m['id']}", "title": m["title"]["native"] or m["title"]["romaji"], "title_en": m["title"]["english"] or m["title"]["romaji"],
            "kind": FMT.get(m.get("format") or "", m.get("format") or ""), "date": _date(m.get("startDate")), "time": "",
            "studio": ", ".join(s["name"] for s in (m.get("studios") or {}).get("nodes", [])),
            "image": m.get("bannerImage") or (m.get("coverImage") or {}).get("extraLarge") or "",
            "cover": (m.get("coverImage") or {}).get("extraLarge") or "", "url": m.get("siteUrl", ""), "src": "AniList",
            "popularity": m.get("popularity") or 0, "type": typ}


def anilist_lists() -> dict:
    today = datetime.now(JST)
    since = int((today - timedelta(days=45)).strftime("%Y%m%d"))
    q = """query($since:FuzzyDateInt){
      up: Page(perPage:40){media(type:ANIME,status:NOT_YET_RELEASED,sort:POPULARITY_DESC,isAdult:false){%s}}
      air: Page(perPage:30){media(type:ANIME,status:RELEASING,startDate_greater:$since,sort:POPULARITY_DESC,isAdult:false){%s}}
      manga: Page(perPage:30){media(type:MANGA,status:RELEASING,startDate_greater:$since,sort:POPULARITY_DESC,isAdult:false,countryOfOrigin:"JP"){%s}}
      mup: Page(perPage:15){media(type:MANGA,status:NOT_YET_RELEASED,sort:POPULARITY_DESC,isAdult:false){%s}}
    }""" % (FIELDS, FIELDS, FIELDS, FIELDS)
    try:
        d = _gql(q, {"since": since})
    except Exception as ex:
        print("anilist fail", type(ex).__name__)
        return {"upcoming": [], "airing": [], "manga": []}
    return {
        "upcoming": [_row(m, "anime") for m in d["up"]["media"]],
        "airing": [_row(m, "anime") for m in d["air"]["media"]],
        "manga": [r for r in (_row(m, "manga") for m in d["manga"]["media"]) if r["date"] >= (today - timedelta(days=45)).strftime("%Y-%m")] + [r for r in (_row(m, "manga") for m in d["mup"]["media"]) if not r["date"] or r["date"] >= today.strftime("%Y")],
    }


def anilist_covers(titles: list[str]) -> dict:
    """Look up cover/banner/studio for Syobocal titles (one GraphQL call with aliases)."""
    found = {}
    for i in range(0, len(titles), 5):  # small batches: AniList rejects complex queries
        part = titles[i:i + 5]
        q = "query{" + " ".join(
            f'a{k}: Media(search:{_json_str(t)},type:ANIME){{{FIELDS}}}' for k, t in enumerate(part)) + "}"
        try:
            resp = requests.post(ANILIST, json={"query": q}, headers=UA, timeout=30).json()
            r = resp.get("data") or {}
            if not r and resp.get("errors"):
                print("anilist cover error", str(resp["errors"])[:150])
        except Exception:
            continue
        for k, t in enumerate(part):
            m = r.get(f"a{k}")
            if m:
                found[t] = _row(m, "anime")
        time.sleep(1)
    return found


def _json_str(s: str) -> str:
    import json
    return json.dumps(s, ensure_ascii=False)


def collect() -> list[dict]:
    tv = syobocal_premieres()
    al = anilist_lists()
    covers = anilist_covers([x["title"] for x in tv]) if tv else {}
    for x in tv:
        c = covers.get(x["title"])
        if c:
            x.update({"image": c["image"], "cover": c["cover"], "studio": c["studio"], "title_en": c["title_en"], "popularity": c["popularity"]})
    seen = {x["title"] for x in tv}
    rows = tv + [x for x in al["upcoming"] + al["airing"] if x["title"] not in seen] + al["manga"]
    print("anime rows", len(rows))
    return rows
