"""Rankings: Oricon weekly comics, BookWalker, AniList season anime (+ weekly airing schedule), bilibili pre-registration."""
from __future__ import annotations

import html
import re
from datetime import datetime, timedelta, timezone

import requests

JST = timezone(timedelta(hours=9))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36"}


def _t(s: str) -> str:
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or ""))).strip()


def oricon_comics() -> list[dict]:
    out = []
    pages = ["https://www.oricon.co.jp/rank/obc/w/"]
    for url in pages:
        try:
            raw = requests.get(url, headers=UA, timeout=25).content
        except Exception:
            break
        h = raw.decode("cp932", errors="ignore")
        if len(pages) == 1:
            more = sorted(set(re.findall(r'href="(/rank/obc/w/\d{4}-\d{2}-\d{2}/p/[23]/)"', h)))
            pages += ["https://www.oricon.co.jp" + m for m in more]
        if not out:
            m = re.search(r'<h2 class="ttl-b">([^<]+)</h2>', h)
            period = _t(m.group(1)) if m else ""
        for sec in re.findall(r'<section class="box-rank-entry".*?</section>', h, re.S):
            num = re.search(r'<p class="num[^"]*">\s*(\d+)', sec)
            title = re.search(r'<h2 class="title"[^>]*>(.*?)</h2>', sec, re.S)
            if not (num and title):
                continue
            img = re.search(r'<img src="([^"]+)"', sec)
            li = [_t(x) for x in re.findall(r"<li>(.*?)</li>", sec, re.S)]
            info = {k: v for k, _, v in (x.partition("：") for x in li)}
            link = re.search(r'href="(https://www.oricon.co.jp/book/[^"]+)"', sec)
            out.append({"rank": int(num.group(1)), "title": _t(title.group(1)), "author": _t((re.search(r'<p class="name">(.*?)</p>', sec, re.S) or [None, ""])[1]),
                        "publisher": info.get("出版社", ""), "sales": info.get("推定売上部数", ""),
                        "image": re.sub(r"\._SL\d+_", "._SL500_", img.group(1)) if img else "", "url": link.group(1) if link else "https://www.oricon.co.jp/rank/obc/w/",
                        "period": period})
    print("oricon comics", len(out))
    return out[:30]


def bookwalker() -> list[dict]:
    try:
        h = requests.get("https://bookwalker.jp/rank/", headers=UA, timeout=25).text
    except Exception:
        return []
    out = []
    for blk in re.findall(r'<li class="m-tile[^"]*".*?</li>', h, re.S)[:30]:
        title = re.search(r'<p class="[^"]*title[^"]*"[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', blk, re.S)
        img = re.search(r'data-original="([^"]+)"|<img[^>]+src="([^"]+)"', blk)
        if title:
            out.append({"rank": len(out) + 1, "title": _t(title.group(2)), "url": title.group(1),
                        "image": (img.group(1) or img.group(2)) if img else ""})
    print("bookwalker", len(out))
    return out


ANI_FIELDS = "id title{native romaji} coverImage{extraLarge} format studios(isMain:true){nodes{name}} averageScore popularity trending siteUrl nextAiringEpisode{airingAt episode}"


def anilist_season() -> dict:
    now = datetime.now(JST)
    season = ["WINTER", "WINTER", "WINTER", "SPRING", "SPRING", "SPRING", "SUMMER", "SUMMER", "SUMMER", "FALL", "FALL", "FALL"][now.month - 1]
    q = """query($s:MediaSeason,$y:Int){
      trend: Page(perPage:20){media(type:ANIME,season:$s,seasonYear:$y,sort:TRENDING_DESC,isAdult:false){%s}}
      air: Page(perPage:50){media(type:ANIME,status:RELEASING,sort:POPULARITY_DESC,isAdult:false,countryOfOrigin:"JP"){%s}}
    }""" % (ANI_FIELDS, ANI_FIELDS)
    try:
        d = requests.post("https://graphql.anilist.co", json={"query": q, "variables": {"s": season, "y": now.year}}, headers=UA, timeout=30).json()["data"]
    except Exception as ex:
        print("anilist season fail", type(ex).__name__)
        return {"season": [], "week": []}

    def row(m):
        nxt = m.get("nextAiringEpisode") or {}
        at = datetime.fromtimestamp(nxt["airingAt"], JST) if nxt.get("airingAt") else None
        return {"title": m["title"]["native"] or m["title"]["romaji"], "image": (m.get("coverImage") or {}).get("extraLarge", ""),
                "studio": ", ".join(s["name"] for s in (m.get("studios") or {}).get("nodes", [])), "score": m.get("averageScore") or 0,
                "url": m.get("siteUrl", ""), "format": m.get("format") or "", "weekday": at.weekday() if at else None,
                "time": at.strftime("%H:%M") if at else "", "next_ep": nxt.get("episode"), "next_at": at.strftime("%Y-%m-%d %H:%M") if at else ""}

    season_rows = [dict(row(m), rank=i + 1) for i, m in enumerate(d["trend"]["media"])]
    week = [row(m) for m in d["air"]["media"] if m.get("nextAiringEpisode")]
    print("anilist season", len(season_rows), "week", len(week))
    return {"season": season_rows, "week": week, "season_name": f"{now.year} {season}"}


BILI_TAGS = {"二次元", "美少女", "乙女", "偶像", "国漫", "少前", "养成", "动漫", "日系", "卡牌", "漫改"}


def bilibili_reserve(pages: int = 5) -> list[dict]:
    out = []
    for p in range(1, pages + 1):
        try:
            d = requests.get("https://le3-api.game.bilibili.com/pc/game/ranking/page_ranking_list",
                             params={"ranking_type": 5, "page_num": p, "page_size": 20}, headers=UA, timeout=20).json()["data"]
        except Exception:
            break
        for g in d.get("order_list") or []:
            tags = [t.get("name") if isinstance(t, dict) else t for t in (g.get("tag_list") or g.get("tag_names") or [])]
            img = g.get("pc_background") or g.get("icon") or ""
            out.append({"rank": len(out) + 1, "title": g.get("title") or g.get("game_name", ""), "tags": [t for t in tags if t][:5],
                        "dev": g.get("developer_name", ""), "icon": ("https:" + g["icon"]) if (g.get("icon") or "").startswith("//") else g.get("icon", ""),
                        "image": ("https:" + img) if img.startswith("//") else img,
                        "url": f"https://www.biligame.com/detail/?id={g.get('game_base_id')}", "desc": re.sub(r"\s+", " ", g.get("game_desc") or "")[:120],
                        "sub": bool(set(tags) & BILI_TAGS)})
        if not d.get("order_list"):
            break
    print("bilibili reserve", len(out))
    return out


def filmarks_trend(n: int = 20) -> list[dict]:
    """Japan-based anime popularity: Filmarks 'trending anime' (recent marks/clips by Japanese users)."""
    from bs4 import BeautifulSoup
    r = requests.get("https://filmarks.com/list-anime/trend", headers={"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148"}, timeout=20)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")
    rows = []
    for blk in soup.select("div.js-block-link[data-href]"):
        t = blk.select_one(".p-content-cassette__title")
        if not t:
            continue
        im = blk.select_one(".p-content-cassette__jacket img")
        info = [li.get_text(strip=True) for li in blk.select(".p-content-cassette__other-info-list li")]
        score = blk.select_one(".c-rating__score")
        clip = blk.select_one(".p-content-cassette__action--clip span")
        img = im.get("src", "") if im else ""
        img = re.sub(r"/fitpad/\d+/\d+/", "/fitpad/400/560/", img)
        rows.append({"rank": len(rows) + 1, "title": t.get_text(strip=True), "image": img, "url": "https://filmarks.com" + blk["data-href"],
                     "studio": " · ".join(x for x in info if not re.search(r"公開|分$|話", x))[:40], "date": next((x for x in info if "公開" in x), ""),
                     "score": score.get_text(strip=True) if score else "", "clips": clip.get_text(strip=True) if clip else ""})
        if len(rows) >= n:
            break
    return rows
