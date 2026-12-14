"""Collect subculture news, summarize with Claude Haiku, write docs/data/feed.json, send push.

Run: python collector/collect.py            (needs ANTHROPIC_API_KEY for summaries)
     python collector/collect.py --no-ai    (keeps everything, no translation; for testing)
"""
from __future__ import annotations

import base64
import collections
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Literal
from urllib.parse import urljoin

import feedparser
import requests
from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).parent))
from sources import FAMITSU, FEEDS, GNEWS, TAPTAP_LISTS, TAPTAP_TAGS, YOUTUBE  # noqa: E402
import rules  # noqa: E402
from games import EXCL_GAME_RX, EXCL_RX, GAMES  # noqa: E402
import anime  # noqa: E402
import rankings  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DATA = DOCS / "data"
ICONS = DOCS / "icons" / "src"
STATE_FILE = ROOT / "collector" / "state.json"
SETTINGS_FILE = ROOT / "collector" / "settings.json"
SUB_FILE = ROOT / "collector" / "subscription.enc"

KST = timezone(timedelta(hours=9))
NOW = datetime.now(timezone.utc)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
HTTP = requests.Session()
HTTP.headers.update({"User-Agent": UA, "Accept-Language": "ko,ja;q=0.9,en;q=0.8,zh;q=0.7"})

MODEL = "claude-haiku-5-5"
MAX_NEW_PER_RUN = 600
KEEP_DAYS = 10
BACKFILL = os.environ.get("BACKFILL") == "1"  # one-time catch-up: 30-day windows, ignore "seen"
NO_AI = "--no-ai" in sys.argv or not os.environ.get("ANTHROPIC_API_KEY")


def log(*a):
    print(f"[{datetime.now(KST):%H:%M:%S}]", *a, flush=True)


def load_json(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def hid(s: str) -> str:
    return hashlib.sha1(s.encode()).hexdigest()[:12]


def clean(s: str, n: int = 700) -> str:
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s or "", flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(re.sub(r"\s+", " ", s)).strip()
    return s[:n]


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


# ---------------------------------------------------------------- fetchers

def img_from_entry(e) -> str:
    for key in ("media_content", "media_thumbnail"):
        for m in e.get(key, []) or []:
            if m.get("url"):
                return m["url"]
    for l in e.get("links", []) or []:
        if l.get("type", "").startswith("image") and l.get("href"):
            return l["href"]
    body = (e.get("content") or [{}])[0].get("value", "") if e.get("content") else e.get("summary", "")
    m = re.search(r'<img[^>]+src=["\']([^"\']+)', body or "")
    return m.group(1) if m else ""


def fetch_feed(src: dict) -> list[dict]:
    fp = None
    for attempt in range(2):  # one retry for slow sites
        try:
            r = HTTP.get(src["url"], timeout=30)
            r.raise_for_status()
            fp = feedparser.parse(r.content)
            break
        except Exception as ex:
            log("feed fail", src["name"], src["url"], type(ex).__name__, "(retrying)" if attempt == 0 else "")
    if fp is None:
        return []
    out = []
    for e in fp.entries[:60]:
        link = e.get("link") or ""
        if not link:
            continue
        t = e.get("published_parsed") or e.get("updated_parsed")
        pub = datetime(*t[:6], tzinfo=timezone.utc) if t else NOW
        body = (e.get("content") or [{}])[0].get("value", "") if e.get("content") else e.get("summary", "")
        out.append({
            "id": hid(link), "url": link, "title": clean(e.get("title", ""), 200), "text": clean(body),
            "image": img_from_entry(e), "published": iso(min(pub, NOW)), "src": src["name"],
            "domain": src["domain"], "region": src["region"], "kind": src.get("kind", "news"), "feed_url": src["url"],
        })
    log("feed ok", src["name"], len(out))
    return out


def fetch_famitsu() -> list[dict]:
    try:
        h = HTTP.get(FAMITSU["url"], timeout=20).text
        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', h, re.S)
        data = json.loads(m.group(1))
    except Exception as ex:
        log("famitsu fail", type(ex).__name__)
        return []
    found: dict[str, dict] = {}

    def walk(o):
        if isinstance(o, dict):
            if "title" in o and "publishedAt" in o and "id" in o:
                found[str(o["id"])] = o
                return
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(data)
    out = []
    for a in found.values():
        if a.get("isPr"):
            continue
        try:
            pub = datetime.fromisoformat(a["publishedAt"])
        except Exception:
            continue
        url = a.get("redirectUrl") or f"https://www.famitsu.com/article/{pub:%Y%m}/{a['id']}"
        cats = [(a.get("mainCategory") or {}).get("nameJa", "")] + [(c or {}).get("nameJa", "") for c in (a.get("subCategories") or [])]
        out.append({
            "id": hid(url), "url": url, "title": clean(a["title"], 200),
            "text": clean((a.get("description") or "") + " [" + ", ".join(c for c in cats if c) + "]"),
            "image": a.get("thumbnailUrl") or a.get("ogpImageUrl") or "", "published": iso(min(pub, NOW)),
            "src": FAMITSU["name"], "domain": FAMITSU["domain"], "region": "JP", "kind": "news",
        })
    log("famitsu ok", len(out))
    return out


TAPTAP_XUA = "V%3D1%26PN%3DWebApp%26LANG%3Dzh_CN%26VN_CODE%3D102%26LOC%3DCN%26PLT%3DPC%26DS%3DAndroid%26UID%3Dotaku%26OS%3DWindows%26OSV%3D10%26DT%3DPC"


def fetch_taptap() -> list[dict]:
    """Return subculture games from TapTap ranking lists (deduped by app id)."""
    games: dict[int, dict] = {}
    for lst in TAPTAP_LISTS:
        rows = []
        for start in range(0, 150 if lst == "reserve" else 60, 10):  # API allows at most 10 per page
            url = f"https://www.taptap.cn/webapiv2/app-top/v2/hits?type_name={lst}&from={start}&limit=10&X-UA={TAPTAP_XUA}"
            try:
                rows += HTTP.get(url, timeout=20).json()["data"]["list"]
            except Exception as ex:
                log("taptap fail", lst, start, type(ex).__name__)
                break
        for rank, row in enumerate(rows, 1):
            a = row.get("app") or {}
            tags = {t.get("value") for t in a.get("tags", []) if isinstance(t, dict)}
            if not tags & TAPTAP_TAGS or not a.get("id"):
                continue
            g = games.setdefault(a["id"], {
                "app_id": a["id"], "title": a.get("title", ""), "rec": a.get("rec_text") or "",
                "tags": sorted(tags)[:5], "icon": (a.get("icon") or {}).get("url", ""),
                "banner": (a.get("banner") or {}).get("url", "") or (a.get("cover") or {}).get("url", ""),
                "reserve": (a.get("stat") or {}).get("reserve_count") or 0,
                "url": f"https://www.taptap.cn/app/{a['id']}", "ranks": {},
            })
            g["ranks"][lst] = rank
    log("taptap ok", len(games))
    return list(games.values())


TAPTAP_EVENT_KO = {"首发": "출시", "上线": "출시", "测试": "테스트", "删档测试": "테스트", "不删档测试": "테스트", "预约": "사전예약", "开启预约": "사전예약",
                   "版本更新": "업데이트", "新版本更新": "업데이트", "更新": "업데이트", "公测": "정식 오픈", "内测": "테스트", "付费测试": "테스트",
                   "预下载": "사전 다운로드", "开放下载": "다운로드 오픈", "首曝": "최초 공개", "定档": "출시일 확정", "直播": "생방송", "前瞻": "사전 방송"}


def fetch_taptap_calendar(days: int = 30) -> list[dict]:
    """TapTap game calendar (launch / test / pre-registration events) for the next `days` days."""
    import time
    out = []
    cst = timezone(timedelta(hours=8))
    start = datetime.now(cst).replace(hour=0, minute=0, second=0, microsecond=0)
    for d in range(days):
        day = start + timedelta(days=d)
        url = f"https://www.taptap.cn/webapiv2/calendar/v1/event-list?day={int(day.timestamp())}&X-UA={TAPTAP_XUA}"
        try:
            data = HTTP.get(url, timeout=15).json()["data"]
        except Exception:
            continue
        for key in ("list_a", "list_b", "list_c"):
            for e in data.get(key) or []:
                a = e.get("app_card_info") or {}
                tags = {t.get("value") for t in a.get("tags", []) if isinstance(t, dict)}
                out.append({"event_id": e.get("id"), "app_id": a.get("id"), "title": a.get("title", ""), "type": e.get("sub_event_type_title") or "",
                            "date": day.strftime("%Y-%m-%d"), "tags": sorted(tags)[:5], "rec": a.get("rec_text") or "",
                            "banner": ((e.get("banner") or {}).get("url") or (a.get("banner") or {}).get("url") or (a.get("icon") or {}).get("url", "")),
                            "icon": (a.get("icon") or {}).get("url", ""), "url": f"https://www.taptap.cn/app/{a.get('id')}",
                            "sub": bool(tags & TAPTAP_TAGS)})
        time.sleep(0.3)
    log("taptap calendar ok", len(out), "events,", sum(1 for x in out if x["sub"]), "subculture")
    return out


_TR_CACHE = None


def _num(v) -> int:
    try:
        return int(float(str(v).replace(",", "").replace("￥", "").replace("¥", "").strip()))
    except (TypeError, ValueError):
        return 0


def _cn_price(text: str) -> int:
    m = re.search(r"(?:售价|定价|价格|到手价|¥|￥)\s*[:：]?\s*(\d{2,5}(?:\.\d+)?)\s*元?|(\d{2,5})\s*元", text or "")
    return _num(m[1] or m[2]) if m else 0


def fx_rates(old: dict | None) -> dict:
    """Won per 1 unit of JPY / USD / CNY for price conversion in the goods catalog."""
    try:
        r = HTTP.get("https://open.er-api.com/v6/latest/KRW", timeout=15).json()["rates"]
        return {c: round(1 / r[c], 3) for c in ("JPY", "USD", "CNY") if r.get(c)} | {"KRW": 1}
    except Exception:  # noqa: BLE001
        return old or {"JPY": 9.2, "USD": 1400, "CNY": 195, "KRW": 1}


def fetch_amiami(n: int = 50) -> list[dict]:
    """AmiAmi: newly opened pre-orders (figures, goods). Cloudflare may refuse datacenter IPs; then nothing is added."""
    out = []
    try:
        hd = {"X-User-Key": "amiami_dev", "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
              "Accept": "application/json", "Referer": "https://www.amiami.com/"}
        r = None
        for ps in ({"pagemax": n, "pagecnt": 1, "lang": "eng", "s_st_list_newitem_available": 1},
                   {"pagemax": n, "pagecnt": 1, "lang": "eng", "s_st_list_preorder_available": 1},
                   {"pagemax": n, "pagecnt": 1, "lang": "eng", "s_cate_tag": 1}):
            r = HTTP.get("https://api.amiami.com/api/v1.0/items", params=ps, headers=hd, timeout=20)
            if r.status_code == 200 and "json" in r.headers.get("content-type", ""):
                break
        if r is None or r.status_code != 200 or "json" not in r.headers.get("content-type", ""):
            log("amiami blocked", r.status_code if r is not None else 0, (r.text[:160] if r is not None else "").replace("\n", " "))
            return out
        rows = r.json().get("items") or []
    except Exception as ex:  # noqa: BLE001
        log("amiami fail", type(ex).__name__)
        return out
    for it in rows:
        name = (it.get("gname") or "").strip()
        if not name or re.search(rules.GOODS_NONSUB, name, re.I):
            continue
        url = f"https://www.amiami.com/eng/detail/?gcode={it.get('gcode')}"
        thumb = it.get("thumb_url") or ""
        rel = (it.get("releasedate") or "")[:10]
        out.append({"id": hid(url), "url": url, "title": name, "text": f"{it.get('maker_name') or ''} · 발매 {rel}".strip(" ·"),
                    "image": ("https://img.amiami.com" + thumb) if thumb.startswith("/") else thumb, "published": iso(NOW),
                    "src": "아미아미", "domain": "amiami.com", "region": "GL", "kind": "news", "_ami": rel,
                    "price": _num(it.get("c_price_taxed") or it.get("min_price")), "cur": "JPY",
                    "status": "예약 중" if it.get("preorderitem") else "판매 중" if it.get("instock_flg") else "주문 마감",
                    "maker": it.get("maker_name") or ""})
    log("amiami ok", len(out))
    return out


# Major subculture games searched on AmiAmi by name (newest listings first), one card per product line
AMI_GAMES = [("원신", "Genshin Impact"), ("붕괴: 스타레일", "Honkai: Star Rail"), ("젠레스 존 제로", "Zenless Zone Zero"),
             ("명조", "Wuthering Waves"), ("블루 아카이브", "Blue Archive"), ("명일방주", "Arknights"), ("승리의 여신: 니케", "NIKKE"),
             ("페이트 그랜드 오더", "Fate/Grand Order"), ("우마무스메", "Umamusume"), ("프로젝트 세카이", "Colorful Stage"),
             ("벽람항로", "Azur Lane"), ("학원 아이돌마스터", "Gakuen iDOLM@STER"), ("퍼니싱: 그레이 레이븐", "Punishing: Gray Raven"),
             ("리버스: 1999", "Reverse: 1999"), ("림버스 컴퍼니", "Limbus Company"), ("홀로라이브", "hololive"), ("니지산지", "Nijisanji"),
             ("헤븐 번즈 레드", "Heaven Burns Red"), ("명일방주: 엔드필드", "Endfield"), ("붕괴3rd", "Honkai Impact 3rd")]


def fetch_amiami_games(per_game: int = 6) -> list[dict]:
    out = []
    hd = {"X-User-Key": "amiami_dev", "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
          "Accept": "application/json", "Referer": "https://www.amiami.com/"}
    for ko, kw in AMI_GAMES:
        try:
            r = HTTP.get("https://api.amiami.com/api/v1.0/items", params={"pagemax": 40, "pagecnt": 1, "lang": "eng", "s_keywords": kw, "s_sortkey": "regtimed"},
                         headers=hd, timeout=20)
            rows = (r.json().get("items") or []) if r.status_code == 200 and "json" in r.headers.get("content-type", "") else []
        except Exception:  # noqa: BLE001
            continue
        series: dict = {}
        for it in rows:
            name = (it.get("gname") or "").strip()
            if not name or not (it.get("preorderitem") or it.get("instock_flg")):
                continue
            if kw.lower().split(":")[0] not in name.lower():
                continue
            key = re.split(r"\s+-\s+|\(Single|\(\d+pcs|\s\[", re.sub(r"^\[[^\]]*\]\s*", "", name))[0].strip() or name
            pr_ = _num(it.get("c_price_taxed") or it.get("min_price"))
            if key in series:
                sr = series[key]
                sr["_more"] = sr.get("_more", 0) + 1
                if pr_ and pr_ != sr["price"]:
                    sr["price_from"], sr["price"] = True, min(sr["price"] or pr_, pr_)
                continue
            if len(series) >= per_game:
                continue
            url = f"https://www.amiami.com/eng/detail/?gcode={it.get('gcode')}"
            thumb = it.get("thumb_url") or ""
            rel = (it.get("releasedate") or "")[:10]
            series[key] = {"id": hid(url), "url": url, "title": key, "text": f"{it.get('maker_name') or ''} · 발매 {rel}".strip(" ·"),
                           "image": ("https://img.amiami.com" + thumb) if thumb.startswith("/") else thumb, "published": iso(NOW),
                           "src": "아미아미", "domain": "amiami.com", "region": "GL", "kind": "news", "_ami": rel, "_ip": ko,
                           "price": pr_, "cur": "JPY", "status": "예약 중" if it.get("preorderitem") else "판매 중", "maker": it.get("maker_name") or ""}
        for sr in series.values():
            if sr.get("_more"):
                sr["title"] += f" 외 {sr.pop('_more')}종"
            out.append(sr)
    log("amiami games", len(out))
    return out


def fetch_goodsmile() -> list[dict]:
    """Good Smile Company: products open for pre-order / shop exclusives listed on the official top page."""
    from bs4 import BeautifulSoup
    out = []
    try:
        r = HTTP.get("https://www.goodsmile.com/ja", timeout=20)
        soup = BeautifulSoup(r.text, "lxml")
    except Exception as ex:  # noqa: BLE001
        log("goodsmile fail", type(ex).__name__)
        return out
    seen: dict = {}
    for a in soup.find_all("a", href=re.compile(r"/ja/product/\d+")):
        pid = re.search(r"product/(\d+)", a["href"]).group(1)
        txt = " ".join(a.get_text(" ", strip=True).split())
        im = a.find("img")
        d = seen.setdefault(pid, {"t": "", "img": ""})
        if len(txt) > len(d["t"]):
            d["t"] = txt
        if im and not d["img"] and "/product/image/" in (im.get("src") or ""):
            d["img"] = im["src"]
    for pid, d in seen.items():
        m = re.match(r"(.*?)\s*(￥[\d,]+)\s*(.*)$", re.sub(r"^(グッドスマイルカンパニー|マックスファクトリー|グッドスマイルアーツ上海|GOODSMILE ONLINE SHOP)\s*", "", d["t"]))
        if not m or not m.group(1):
            continue
        name, price, extra = m.group(1), m.group(2), m.group(3)
        url = f"https://www.goodsmile.com/ja/product/{pid}"
        img_ = d["img"]
        out.append({"id": hid(url), "url": url, "title": name, "text": f"굿스마일컴퍼니 · {price}" + (f" · {extra}" if extra else ""),
                    "image": ("https://www.goodsmile.com" + img_) if img_.startswith("/") else img_, "published": iso(NOW),
                    "src": "굿스마일", "domain": "goodsmile.com", "region": "JP", "kind": "news", "_ami": "",
                    "price": _num(price), "cur": "JPY", "status": "예약 중" if re.search(r"予約|受注", extra) else "", "maker": "굿스마일컴퍼니"})
    log("goodsmile ok", len(out))
    return out


# multi-title shops: keep only goods of games / major IPs the app tracks (official game shops keep everything)
GENERAL_SHOPS = {"무빅", "아트플렉스", "굿스마일", "부시로드 공식샵", "알터", "제일복권", "애니플렉스+", "코토부키야"}
SHOP_SRC = {"굿스마일", "알터", "제일복권", "애니플렉스+", "코토부키야", "아미아미", "홀로라이브 공식샵", "니지산지 공식샵", "요스타 공식샵", "호요버스 공식 굿즈", "요스타 공식샵(일본)", "부시로드 공식샵", "쿠로 공식 굿즈", "그리프라인 공식샵", "하이퍼그리프 공식 굿즈", "TapTap 공식 굿즈", "아트플렉스", "무빅"}
SHOP_UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}


def _og(url: str) -> tuple[str, str]:
    from bs4 import BeautifulSoup
    try:
        r = HTTP.get(url, headers=SHOP_UA, timeout=15)
        r.encoding = r.apparent_encoding if "charset" not in r.headers.get("content-type", "") else r.encoding
        s_ = BeautifulSoup(r.text, "lxml")
    except Exception:  # noqa: BLE001
        return "", ""
    t = s_.find("meta", property="og:title")
    i = s_.find("meta", property="og:image")
    title = (t.get("content") if t else (s_.title.get_text() if s_.title else "")) or ""
    _OG_PRICE[url] = _num((re.search(r"(?:[￥¥]\s*([\d,]{3,9}))|(?:([\d,]{3,9})\s*円)", s_.get_text(" ")) or [None, None, None])[1]
                          or (re.search(r"([\d,]{3,9})\s*円", s_.get_text(" ")) or [None, "0"])[1])
    return re.split(r"\s*[|｜]\s*", title.strip())[0], (i.get("content") if i else "") or ""


_OG_PRICE: dict = {}


def fetch_shops() -> list[dict]:
    """Big figure / goods makers' own sites: newest products (Alter, Ichiban Kuji, Aniplex+, Kotobukiya)."""
    from bs4 import BeautifulSoup
    out = []

    def page(url):
        r = HTTP.get(url, headers=SHOP_UA, timeout=20)
        if r.status_code != 200:
            raise RuntimeError(f"HTTP {r.status_code}")
        r.encoding = r.apparent_encoding if "charset" not in r.headers.get("content-type", "") else r.encoding
        return BeautifulSoup(r.text, "lxml")

    def add(src, dom, url, title, img, text="", date=""):
        title = " ".join((title or "").split())
        if not title or re.search(rules.GOODS_NONSUB, title, re.I):
            return
        out.append({"id": hid(url), "url": url, "title": title, "text": text or src, "image": img, "published": iso(NOW),
                    "src": src, "domain": dom, "region": "JP", "kind": "news", "_ami": date, "price": _OG_PRICE.get(url, 0), "cur": "JPY"})

    # Alter: product pages linked from the top page
    try:
        s_ = page("https://www.alter-web.jp/")
        links = list(dict.fromkeys(re.findall(r"/products/\d+/", " ".join(a["href"] for a in s_.find_all("a", href=True)))))[:8]
        for l_ in links:
            t_, i_ = _og("https://www.alter-web.jp" + l_)
            add("알터", "alter-web.jp", "https://www.alter-web.jp" + l_, t_, i_, "알터 신상품")
    except Exception as ex:  # noqa: BLE001
        log("shop fail alter", type(ex).__name__, ex)
    # Ichiban Kuji (Bandai Spirits)
    try:
        s_ = page("https://1kuji.com/products")
        seen = set()
        for a in s_.find_all("a", href=re.compile(r"^/products/[a-z0-9_]+$")):
            h = a["href"]
            txt = " ".join(a.get_text(" ", strip=True).split())
            if h in seen or "一番くじ" not in txt:
                continue
            seen.add(h)
            im = a.find("img")
            name = "一番くじ " + txt.split("一番くじ", 1)[1].strip()
            m = re.search(r"(\d{4})年(\d{2})月(\d{2})日", txt)
            pm = re.search(r"([\d,]{3,5})\s*円", txt)
            if pm:
                _OG_PRICE["https://1kuji.com" + h] = _num(pm[1])
            add("제일복권", "1kuji.com", "https://1kuji.com" + h, name, (im.get("src") if im else "") or "",
                "반다이 스피리츠 제일복권", f"{m[1]}-{m[2]}-{m[3]}" if m else "")
    except Exception as ex:  # noqa: BLE001
        log("shop fail 1kuji", type(ex).__name__, ex)
    # Aniplex+
    try:
        s_ = page("https://www.aniplexplus.com/")
        for a in s_.find_all("a", href=re.compile(r"/item[A-Za-z0-9]+\.html")):
            txt = " ".join(a.get_text(" ", strip=True).split())
            im = a.find("img")
            if len(txt) < 8:
                continue
            name = re.sub(r"\s*¥\s*[\d,]+.*$", "", txt).replace("期間限定 ", "")
            src_ = (im.get("src") or im.get("data-src") or "") if im else ""
            add("애니플렉스+", "aniplexplus.com", "https://www.aniplexplus.com" + a["href"], name,
                ("https://www.aniplexplus.com" + src_) if src_.startswith("/") else src_, "애니플렉스+ 신상품")
    except Exception as ex:  # noqa: BLE001
        log("shop fail aniplex", type(ex).__name__, ex)
    # Kotobukiya (may refuse datacenter IPs)
    try:
        s_ = page("https://www.kotobukiya.co.jp/product/")
        for a in s_.find_all("a", href=re.compile(r"/product/detail/")):
            txt = " ".join(a.get_text(" ", strip=True).split())
            im = a.find("img")
            if len(txt) >= 6:
                add("코토부키야", "kotobukiya.co.jp", urllib.parse.urljoin("https://www.kotobukiya.co.jp/", a["href"]), txt,
                    (im.get("src") or "") if im else "", "코토부키야 신상품")
    except Exception as ex:  # noqa: BLE001
        log("shop fail kotobukiya", type(ex).__name__, ex)
    log("shops ok", len(out))
    return out


# Official goods shops on Shopify (products.json is public): VTuber agencies and game publishers
SHOPIFY = [("홀로라이브 공식샵", "shop.hololivepro.com", "홀로라이브"), ("니지산지 공식샵", "nijisanji-store.com", "니지산지"),
           ("요스타 공식샵", "yostar.store", ""), ("부시로드 공식샵", "bushiroad-store.com", ""),
           ("그리프라인 공식샵", "store.gryphline.com", "auto:ak")]


# HoYoverse official goods: each game's goods account on miyoushe (China, where the goods are released first)
MIYOUSHE_GOODS = [("218080295", "원신", "ys"), ("378227948", "붕괴: 스타레일", "sr"), ("378227983", "젠레스 존 제로", "zzz"), ("50111872", "붕괴3rd", "bh3")]
GOODS_POST = re.compile(r"周边|新品|手办|上新|开售|预售|贩售|商品|盲盒|服饰|徽章|立牌|玩偶|粘土人|联名")


def fetch_miyoushe(days: int = 30) -> list[dict]:
    out, fails = [], 0
    for uid, ip, slug in MIYOUSHE_GOODS:
        rows = None
        if fails >= 2:  # host unreachable this run: do not burn the time budget
            break
        for _try in range(2):  # the server is in China and slow from abroad
            try:
                rows = HTTP.get("https://bbs-api.miyoushe.com/post/wapi/userPost", params={"uid": uid, "size": 20},
                                headers=SHOP_UA, timeout=(8, 20)).json()["data"]["list"]
                break
            except Exception as ex:  # noqa: BLE001
                log("miyoushe retry", ip, type(ex).__name__)
        if rows is None:
            fails += 1
            continue
        n = 0
        for r in rows:
            q = r.get("post") or {}
            dt = datetime.fromtimestamp(int(q.get("created_at") or 0), timezone.utc)
            subj = " ".join((q.get("subject") or "").split())
            if NOW - dt > timedelta(days=days) or not GOODS_POST.search(subj) or re.search(r"开奖|抽奖|退款|征集|活动开启", subj):
                continue
            url = f"https://www.miyoushe.com/{slug}/article/{q['post_id']}"
            img_ = q.get("cover") or ((q.get("images") or [""])[0])
            out.append({"id": hid(url), "url": url, "title": subj, "text": re.sub(r"\[图片\]", "", q.get("content") or "")[:300].strip(),
                        "image": img_, "published": iso(dt), "src": "호요버스 공식 굿즈", "domain": "miyoushe.com", "region": "CN",
                        "kind": "news", "_ami": "", "_ip": ip, "cur": "CNY"})
            n += 1
        log("miyoushe", ip, n)
    return out


# Yostar OFFICIAL SHOP ONLINE (Japan): Blue Archive / Arknights / Azur Lane / Stella Sora goods, one card per release batch
YOSTAR_JP = [(21, "블루 아카이브"), (19, "명일방주"), (18, "벽람항로"), (170, "스텔라 소라"), (212, "아주르 프로밀리아")]


def fetch_yostar_jp(days: int = 21) -> list[dict]:
    out = []
    api = "https://shop.yostar.co.jp/ecshop-api/api/v1/product/list"
    for cid, ip in YOSTAR_JP:
        try:
            rows = HTTP.post(api, json={"category_id": cid, "page": {"page": 1, "page_size": 40}},
                             headers={**SHOP_UA, "Referer": "https://shop.yostar.co.jp/"}, timeout=20).json()["data"]["list"]
        except Exception as ex:  # noqa: BLE001
            log("yostar jp fail", ip, type(ex).__name__)
            continue
        batch = {}
        for r in rows:
            st = int(r.get("buy_start_at") or 0)
            dt = datetime.fromtimestamp(st, timezone.utc) if st else NOW
            if NOW - dt > timedelta(days=days):
                continue
            # "KPF2026 アクリルスタンド（ココロ）" -> series "KPF2026 アクリルスタンド"
            series = re.sub(r"\s*[（(][^）)]*[）)]\s*$", "", r.get("name") or "").strip()
            series = re.split(r"\s+(?=\S+$)", series)[0] if re.search(r"(バッジ|マグネット|スタンド|キーホルダー|チャーム)\s+\S+$", series) else series
            key = (dt.strftime("%Y-%m-%d"), "")
            b = batch.setdefault(key, {"names": [], "r": r, "dt": dt, "series": series, "rows": []})
            b["names"].append(series)
            b["rows"].append(r)
        for (day, _), b in sorted(batch.items(), key=lambda kv: kv[1]["dt"], reverse=True)[:6]:
            r, names = b["r"], list(dict.fromkeys(b["names"]))
            title = f"{names[0]}" + (f" 외 {len(names) - 1}종" if len(names) > 1 else "")
            url = f"https://shop.yostar.co.jp/products/detail?product_id={r['id']}"
            price = ((r.get("sku_list") or [{}])[0] or {}).get("price", "")
            prices = [_num(((x.get("sku_list") or [{}])[0] or {}).get("price")) for x in b["rows"]]
            prices = [p_ for p_ in prices if p_]
            out.append({"id": hid(url), "url": url, "title": f"[{ip}] {title}", "text": f"요스타 공식샵 · 판매 시작 {day}" + (f" · {price}엔" if price else ""),
                        "image": r.get("head_image") or "", "published": iso(min(b["dt"], NOW)), "src": "요스타 공식샵(일본)",
                        "domain": "shop.yostar.co.jp", "region": "JP", "kind": "news", "_ami": day, "_ip": ip,
                        "price": min(prices) if prices else 0, "price_from": len(set(prices)) > 1, "cur": "JPY",
                        "status": "판매 예정" if b["dt"] > NOW else "판매 중"})
        log("yostar jp", ip, len(batch))
    return out


# Kuro Games official goods brand account on kurobbs (Wuthering Waves / Punishing: Gray Raven)
KURO_GAME = {"鸣潮": ("명조", "mc"), "战双帕弥什": ("퍼니싱: 그레이 레이븐", "pns")}


def fetch_kurobbs(days: int = 30) -> list[dict]:
    out = []
    try:
        rows = HTTP.post("https://api.kurobbs.com/forum/getMinePost", data={"otherUserId": "10011001", "pageIndex": 1, "pageSize": 30, "postType": 1, "searchType": 1},
                         headers={**SHOP_UA, "source": "h5", "version": "2.3.2", "devCode": "web"}, timeout=20).json()["data"]["postList"]
    except Exception as ex:  # noqa: BLE001
        log("kurobbs fail", type(ex).__name__)
        return out
    for p_ in rows:
        dt = datetime.fromtimestamp(int(p_.get("createTimestamp") or 0) / 1000, timezone.utc)
        title = " ".join((p_.get("postTitle") or "").split())
        game = KURO_GAME.get(p_.get("gameName") or "")
        if not game or NOW - dt > timedelta(days=days) or re.search(r"征集|补款|教程|返图|结束提醒|采访|指南|灯谜", title):
            continue
        url = f"https://www.kurobbs.com/{game[1]}/post/{p_['postId']}"
        img_ = next((c.get("url") or c.get("sourceUrl") for c in (p_.get("coverImages") or []) + (p_.get("imgContent") or []) if c.get("url") or c.get("sourceUrl")), "")
        out.append({"id": hid(url), "url": url, "title": re.sub(r"^\S+?[丨｜|]\s*", "", title), "text": re.sub(r"<[^>]+>", " ", p_.get("postContent") or "")[:300].strip(),
                    "image": img_, "published": iso(dt), "src": "쿠로 공식 굿즈", "domain": "kurobbs.com", "region": "CN",
                    "kind": "news", "_ami": "", "_ip": game[0], "cur": "CNY"})
    log("kurobbs", len(out))
    return out


# Hypergryph official account on Skland (Arknights / Endfield maker): goods posts only
def _skland_get(path: str, token: str, **q) -> dict:
    import hashlib as _hl, hmac as _hm, json as _js, time as _t
    query = urllib.parse.urlencode(q)
    ts = str(int(_t.time()) - 2)
    hdr = _js.dumps({"platform": "3", "timestamp": ts, "dId": "", "vName": "1.0.0"}, separators=(",", ":"))
    sig = _hl.md5(_hm.new(token.encode(), (path + query + ts + hdr).encode(), _hl.sha256).hexdigest().encode()).hexdigest()
    h = {**SHOP_UA, "Referer": "https://www.skland.com/", "platform": "3", "timestamp": ts, "dId": "", "vName": "1.0.0", "sign": sig}
    return HTTP.get("https://zonai.skland.com" + path + ("?" + query if query else ""), headers=h, timeout=20).json()


def fetch_skland(days: int = 30) -> list[dict]:
    out = []
    try:
        tok = _skland_get("/web/v1/auth/refresh", "")["data"]["token"]
        rows = []
        for uid in ("7235315190344", "7779816949641", "3737967211133"):  # 鹰角网络, 明日方舟, 明日方舟：终末地
            rows += _skland_get("/web/v2/user/items", tok, pageSize=10, userId=uid, sortType=2).get("data", {}).get("list", [])
    except Exception as ex:  # noqa: BLE001
        log("skland fail", type(ex).__name__)
        return out
    for r in rows:
        it = r.get("item") or {}
        title = " ".join((it.get("title") or "").split())
        dt = datetime.fromtimestamp(int(it.get("publishedAtTs") or 0), timezone.utc)
        if NOW - dt > timedelta(days=days) or not re.search(r"周边|手办|粘土人|盲盒|徽章|立牌|毛绒|抱枕|一番赏|联名|预售|设定集|黑胶", title) \
                or re.search(r"装饰物品|家具|皮肤|时装|招聘", title):
            continue
        ip = "명일방주: 엔드필드" if it.get("gameId") == 3 or "终末地" in title else "명일방주"
        url = f"https://www.skland.com/article?id={it['id']}"
        img_ = next((i.get("url") for i in (it.get("imageList") or []) if i.get("url")), "")
        out.append({"id": hid(url), "url": url, "title": title, "text": (it.get("caption") and str(it["caption"])[:300]) or "",
                    "image": img_, "published": iso(dt), "src": "하이퍼그리프 공식 굿즈", "domain": "skland.com", "region": "CN",
                    "kind": "news", "_ami": "", "_ip": ip, "cur": "CNY"})
    log("skland", len(out))
    return out


# ARTPLEX (Korean shop for official game / anime goods): new pre-orders with won prices and order deadlines
ARTPLEX_IP = {"니케": "승리의 여신: 니케", "리버스 1999": "리버스: 1999", "명일방주 엔드필드": "명일방주: 엔드필드", "명일방주": "명일방주", "명조": "명조",
              "무기미도": "무기미도", "뱅드림": "뱅드림", "붕괴 3rd": "붕괴3rd", "블루 아카이브": "블루 아카이브", "스타레일": "붕괴: 스타레일", "원신": "원신",
              "젠레스 존 제로": "젠레스 존 제로", "프로세카": "프로젝트 세카이", "하츠네 미쿠": "하츠네 미쿠", "러브앤딥스페이스": "러브앤딥스페이스",
              "최애의 아이": "최애의 아이", "봇치더락": "봇치 더 록!", "명탐정 코난": "명탐정 코난", "은혼": "은혼", "마도조사": "마도조사", "천관사복": "천관사복",
              "시광대리인": "시광대리인", "에일리언 스테이지": "에일리언 스테이지", "빛과 밤의 사랑": "빛과 밤의 사랑", "미해결 사건부": "미해결 사건부"}


def fetch_artplex(pages: int = 3) -> list[dict]:
    from bs4 import BeautifulSoup
    out, series = [], {}
    for cate, pg in [(58, 1), (58, 2), (50, 1)][:pages]:
        try:
            r = HTTP.get("https://artplex.co.kr/product/list.html", params={"cate_no": cate, "page": pg}, headers=SHOP_UA, timeout=25)
            soup = BeautifulSoup(r.text, "lxml")
        except Exception as ex:  # noqa: BLE001
            log("artplex fail", cate, type(ex).__name__)
            continue
        for li in soup.select('li[id^="anchorBoxId_"]'):
            pno = li["id"].split("_")[-1]
            a = li.select_one(".name a")
            name = " ".join((a.get_text(" ", strip=True) if a else "").replace("상품명 :", "").split())
            if not name:
                continue
            price = _num((li.select_one("[ec-data-price]") or {}).get("ec-data-price", 0))
            spec = [" ".join(x.get_text(" ", strip=True).split()) for x in li.select(".spec li")]
            note = next((re.sub(r"^상품요약정보\s*:\s*", "", t) for t in spec if "상품요약정보" in t), "")
            im = li.select_one(".thumbnail img")
            img_ = (im.get("src") or "") if im else ""
            img_ = "https:" + img_ if img_.startswith("//") else img_
            ip = next((v for k, v in sorted(ARTPLEX_IP.items(), key=lambda kv: -len(kv[0])) if name.replace("-", " ").startswith(k)), "")
            # "...포스터 A루비 / B코마치" -> one card per product line
            name = re.sub(r"\s*공식\s*정품\s*굿즈\s*", " ", name).strip()
            # series key: name cut after the product type ("... A3 매트 포스터"), same price and note
            mt = None
            for mt in re.finditer(r"포스터|매트|보드|캔뱃지|캔배지|뱃지|배지|스티커|키링|키홀더|스탠드|아크릴|피규어|인형|누이|쿠션|카드|브로마이드|색지|"
                                  r"파우치|머그|티셔츠|후드|타월|담요|스트랩|클리어 ?파일|족자|태피스트리|북|앨범|박스|세트|랜덤", name):
                pass
            cut = name[:mt.end()] if mt else " ".join(name.split()[:6])
            base = (cut, price, note)
            disp = cut if mt else name
            md = re.search(r"(\d{1,2})월\s*(\d{1,2})일\s*마감", note)
            dl = ""
            if md:
                y = NOW.year + (1 if int(md[1]) < NOW.month - 6 else 0)
                dl = f"{y}-{int(md[1]):02d}-{int(md[2]):02d}"
            if base in series:
                series[base]["_more"] = series[base].get("_more", 1) + 1
                continue
            url = f"https://artplex.co.kr/product/detail.html?product_no={pno}"
            out.append({"id": hid(url), "url": url, "title": name, "_disp": disp, "text": note or "아트플렉스", "image": img_, "published": iso(NOW),
                        "src": "아트플렉스", "domain": "artplex.co.kr", "region": "KR", "kind": "news", "_ko": True, "_ami": dl, "_ip": ip,
                        "price": price, "cur": "KRW", "dlabel": "마감", "status": "예약 중" if "마감" in note or cate == 58 else "판매 중", "note": note})
            series[base] = out[-1]
    for it in series.values():
        d_ = it.pop("_disp")
        if it.get("_more"):
            it["title"] = f"{d_} ({it.pop('_more')}종)"
    log("artplex", len(out))
    return out


# Movic (Japanese official anime / game goods maker + shop): new arrivals with yen prices, one card per product line
def fetch_movic() -> list[dict]:
    from bs4 import BeautifulSoup
    out, series = [], {}
    try:
        r = HTTP.get("https://www.movic.jp/shop/e/enew/", headers=SHOP_UA, timeout=25)
        soup = BeautifulSoup(r.text, "lxml")
    except Exception as ex:  # noqa: BLE001
        log("movic fail", type(ex).__name__)
        return out
    seen = set()
    for a in soup.find_all("a", href=re.compile(r"/shop/g/g[\d-]+/")):
        href = a["href"]
        if href in seen:
            continue
        seen.add(href)
        box = a.find_parent(lambda t: t.name in ("li", "div") and "円" in t.get_text())
        if not box:
            continue
        txt = " ".join(box.get_text(" ", strip=True).split())
        m = re.match(r"(.+?)\s+(在庫\S*|予約\S*|受注\S*|取り寄せ\S*|残りわずか\S*|完売\S*)?\s*[◎○△×]?\s*([\d,]+)円", txt)
        if not m or re.search(rules.GOODS_NONSUB, m[1], re.I):
            continue
        name, stock, price = m[1].strip(), m[2] or "", _num(m[3])
        line = name.split("／")[0].strip()
        if line in series:
            sr = series[line]
            sr["_more"] = sr.get("_more", 1) + 1
            if price != sr["price"]:
                sr["price_from"], sr["price"] = True, min(sr["price"], price)
            continue
        im = box.find("img")
        src_ = (im.get("data-src") or im.get("src") or "") if im else ""
        url = urljoin("https://www.movic.jp", href)
        out.append({"id": hid(url), "url": url, "title": name, "_line": line, "text": f"무빅 · {price:,}엔", "image": urljoin("https://www.movic.jp", src_.replace("/goods/S/", "/goods/L/")) if src_ else "",
                    "published": iso(NOW), "src": "무빅", "domain": "movic.jp", "region": "JP", "kind": "news", "_ami": "",
                    "price": price, "cur": "JPY", "status": "예약 중" if re.search(r"予約|受注", stock) else "품절" if "完売" in stock else "판매 중"})
        series[line] = out[-1]
    for it in out:
        ln = it.pop("_line")
        if it.get("_more"):
            it["title"] = f"{ln} ({it.pop('_more')}종)"
    log("movic", len(out))
    return out


def fetch_shopify(days: int = 30) -> list[dict]:
    out = []
    for name, dom, ip in SHOPIFY:
        try:
            cur = (HTTP.get(f"https://{dom}/meta.json", headers=SHOP_UA, timeout=15).json() or {}).get("currency") or "JPY"
        except Exception:  # noqa: BLE001
            cur = "JPY"
        try:
            # Shopify localizes prices from Accept-Language (a "ko" header gave USD-converted numbers): ask in the shop's own market
            loc = {"JPY": ("ja-JP,ja;q=0.9", "JP"), "USD": ("en-US,en;q=0.9", "US")}.get(cur, ("en-US,en;q=0.9", ""))
            rows = HTTP.get(f"https://{dom}/products.json", params={"limit": 250}, headers={**SHOP_UA, "Accept": "application/json", "Accept-Language": loc[0]},
                            cookies={"localization": loc[1], "cart_currency": cur} if loc[1] else None, timeout=20).json().get("products") or []
        except Exception as ex:  # noqa: BLE001
            log("shopify fail", dom, type(ex).__name__)
            continue
        n, series = 0, {}
        for pr in sorted(rows, key=lambda p_: p_.get("published_at") or "", reverse=True):
            pub = pr.get("published_at") or pr.get("created_at") or ""
            try:
                dt = datetime.fromisoformat(pub.replace("Z", "+00:00"))
            except ValueError:
                continue
            if NOW - dt > timedelta(days=days):
                continue
            title = " ".join((pr.get("title") or "").split())
            if not title:
                continue
            # one card per product line (e.g. a plush series per member): "... 외 N종"
            if re.search(r"black ?friday|cyber ?monday|\bsale\b|セール|세일|割引|discount|抽選券|福袋", title, re.I):
                continue
            m_ = re.match(r'^\s*(\[[^\]]+\]|"[^"]+"|「[^」]+」|【[^】]+】)', title)
            ip_ = ip
            if ip == "auto:ak":  # Gryphline: "Arknights: Endfield · ..." / "Arknights · ..."
                ip_ = "명일방주: 엔드필드" if re.search(r"endfield", title, re.I) else "명일방주" if re.search(r"arknights", title, re.I) else ""
            if dom == "bushiroad-store.com" and pr.get("vendor"):
                sk = pr["vendor"]
            elif " - " in title:
                sk = title.rsplit(" - ", 1)[0]
            elif "|" in title:
                sk = title.split("|")[0].strip() + "|" + title.split("|")[-1].strip()
            elif m_ and not re.match(r"^【(再販売|受注生産|2次販売|予約)", m_.group(1)):
                sk = m_.group(1)
            else:
                sk = re.sub(r"^【[^】]*】\s*", "", title)[:18]
            pr_ = min([_num(v.get("price")) for v in (pr.get("variants") or []) if _num(v.get("price"))] or [0])
            if sk in series:
                series[sk]["_more"] = series[sk].get("_more", 0) + 1
                if pr_ and (not series[sk]["price"] or pr_ < series[sk]["price"]):
                    series[sk]["price"], series[sk]["price_from"] = pr_, True
                elif pr_ and pr_ != series[sk]["price"]:
                    series[sk]["price_from"] = True
                continue
            if n >= 40:
                continue
            url = f"https://{dom}/products/{pr.get('handle')}"
            img_ = ((pr.get("images") or [{}])[0] or {}).get("src", "")
            price = ((pr.get("variants") or [{}])[0] or {}).get("price", "")
            out.append({"id": hid(url), "url": url, "title": title, "text": f"{name}" + (f" · {price}" if price else ""),
                        "image": img_, "published": iso(dt), "src": name, "domain": dom, "region": "JP", "kind": "news",
                        "_ami": "", "_ip": ip_, "price": pr_, "cur": cur, "status": "판매 중"})
            series[sk] = out[-1]
            n += 1
        for it in series.values():
            if it.get("_more"):
                it["title"] += f" 외 {it.pop('_more')}종"
        log("shopify", dom, n)
    return out


def fetch_youtube() -> list[dict]:
    vids = []
    cutoff = NOW - timedelta(days=21)

    def one(ch):
        try:
            fp = feedparser.parse(HTTP.get(f"https://www.youtube.com/feeds/videos.xml?channel_id={ch['id']}", timeout=20).content)
        except Exception:
            return []
        out = []
        for e in fp.entries:
            vid = e.get("yt_videoid") or ""
            link = e.get("link", "")
            title = e.get("title", "")
            if not vid or "/shorts/" in link or "#shorts" in title.lower():
                continue
            if ch.get("agg") and " | " in title:  # every listed upload names a game, recent or not
                g0 = re.split(r"\s+[×x✕]\s+", title.split(" | ", 1)[0].strip())[0].strip()
                if 2 <= len(g0) <= 30 and not re.search(r"어닝콜|같이보기|방송|리뷰", g0):
                    rules.register_games([[g0]])
            t = e.get("published_parsed")
            pub = datetime(*t[:6], tzinfo=timezone.utc) if t else NOW
            if pub < cutoff:
                continue
            # anime label channels also post live-action films/music: keep anime-related uploads only
            if ch.get("cat") == "anime" and not re.search(r"アニメ|ノンクレジット|\bOP\b|\bED\b|anime|애니|动画|劇場版.*(アニメ|ガンダム|コナン)|ガンダム|ラブライブ|コナン|鬼滅|呪術", title, re.I) \
                    and not rules.mentions_game(title):
                continue
            chn = ch["name"]
            if ch.get("agg"):  # PV re-upload channel ("게임 | 영상 제목"): the game before " | " is the channel shown, and it joins the dictionary
                if " | " not in title:
                    continue
                g_ = re.split(r"\s+[×x✕]\s+", title.split(" | ", 1)[0].strip())[0].strip()
                if not (2 <= len(g_) <= 30):
                    continue
                chn = rules.guess_game(g_) or g_
            out.append({"id": vid, "title": title, "ch": chn, "cat": ch.get("cat", "game"), "published": iso(pub),
                        "thumb": f"https://i.ytimg.com/vi/{vid}/hq720.jpg", "thumb_fb": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg", **({"via": ch["name"]} if ch.get("agg") else {})})
            if len(out) >= (8 if ch.get("agg") else 2):
                break
        return out

    with ThreadPoolExecutor(8) as ex:
        for r in ex.map(one, YOUTUBE):
            vids.extend(r)
    vids.sort(key=lambda v: v["published"], reverse=True)
    vids = ([v for v in vids if v.get("via")][:10] + [v for v in vids if not v.get("via")])[:130]  # keep aggregator picks (new-game PVs) past the cap
    vids.sort(key=lambda v: v["published"], reverse=True)
    # Korean titles in the app (original kept for the player page)
    todo = [v for v in vids if not rules.HANGUL.search(v["title"])]
    if todo:
        cache = _TR_CACHE if _TR_CACHE is not None else {}
        ko = rules.translate([v["title"] for v in todo], "ja", cache)
        for v, k in zip(todo, ko):
            if k and k != v["title"]:
                v["title_orig"], v["title"] = v["title"], k
    # titles that still hold Japanese / Chinese after translation: translate the original again without the cache
    for v in vids:
        v["title"] = re.sub(r"\s*[丨│]\s*", " | ", v["title"])
    resid = [v for v in vids if rules.RESID.search(v["title"])]
    if resid:
        ko = rules.translate([v.get("title_orig") or v["title"] for v in resid], "ja", {})
        for v, k in zip(resid, ko):
            if k and not rules.RESID.search(k):
                v.setdefault("title_orig", v["title"])
                v["title"] = k
    log("youtube ok", len(vids))
    return vids


def fetch_gnews() -> list[dict]:
    """Google News search results for goods/collab queries (links decoded later for kept items)."""
    out = []
    for spec in GNEWS:
        q, lang, qtype = (spec + ("",))[:3]
        hl, gl, ceid, region = {"ja": ("ja", "JP", "JP:ja", "JP"), "ko": ("ko", "KR", "KR:ko", "KR"),
                                "zh-CN": ("zh-CN", "CN", "CN:zh-Hans", "CN"), "zh-TW": ("zh-TW", "TW", "TW:zh-Hant", "TW"),
                                "en": ("en-US", "US", "US:en", "US")}[lang]
        try:
            r = HTTP.get("https://news.google.com/rss/search", params={"q": q + (" when:30d" if BACKFILL else " when:3d"), "hl": hl, "gl": gl, "ceid": ceid}, timeout=20)
            fp = feedparser.parse(r.content)
        except Exception:
            continue
        for e in fp.entries[:40 if BACKFILL else 15]:
            t = e.get("published_parsed")
            pub = datetime(*t[:6], tzinfo=timezone.utc) if t else NOW
            title = clean(e.get("title", ""), 200)
            pubname = (e.get("source") or {}).get("title", "") or "Google News"
            pubdom = re.sub(r"^www\.", "", ((e.get("source") or {}).get("href", "") + "/").split("/")[2] if "//" in (e.get("source") or {}).get("href", "") else "")
            if not rules.trusted_domain(pubdom):
                continue  # only the fixed source list
            if title.endswith(" - " + pubname):
                title = title[: -len(pubname) - 3]
            out.append({"id": hid("gn" + title), "url": e.get("link", ""), "title": title, "text": "", "image": "",
                        "published": iso(min(pub, NOW)), "src": pubname[:20], "domain": pubdom, "region": region,
                        "kind": "news", "gn": True, "gq": qtype})
        time.sleep(0.8)
    log("gnews ok", len(out))
    return out


def resolve_gnews(it: dict):
    try:
        from googlenewsdecoder import gnewsdecoder
        r = gnewsdecoder(it["url"], interval=0.5)
        if r.get("success"):
            it["url"] = r["decoded_url"]
            it["domain"] = re.sub(r"^www\.", "", it["url"].split("/")[2])
    except Exception:
        pass


BAD_OG = re.compile(r"favicon|appicon|logo|noimage|no_image|/ogp\.(jpg|png)|default[-_]?(og|share)|_tap_appicon|ogtag\.png|app-banner|assets/images/ogp", re.I)


def page_image(url: str) -> str:
    """Best picture for an article page: og:image (not a logo/favicon), else a YouTube embed's thumbnail."""
    try:
        r = HTTP.get(url, timeout=12)
        if not r.ok:
            return ""
        h = r.text[:400000]
    except Exception:  # noqa: BLE001
        return ""
    im = og_image_from(r.url, h)
    if im and not BAD_OG.search(im):
        return im
    m = re.search(r"youtube(?:-nocookie)?\.com/embed/([\w-]{11})", h)
    return f"https://i.ytimg.com/vi/{m.group(1)}/hqdefault.jpg" if m else ""


def og_meta(url: str) -> tuple[str, str]:
    try:
        r = HTTP.get(url, timeout=10)
        h = r.text[:300000]
    except Exception:
        return "", ""
    desc = ""
    for pat in (r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)',
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:description["\']',
                r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)'):
        m = re.search(pat, h, re.I)
        if m:
            desc = clean(m.group(1), 400)
            break
    return og_image_from(url, h), desc


def og_image_from(url: str, h: str) -> str:
    for pat in (r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)',
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
                r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)'):
        m = re.search(pat, h, re.I)
        if m:
            return urljoin(url, html.unescape(m.group(1)))
    return ""


def ensure_icon(domain: str):
    p = ICONS / f"{domain}.png"
    if p.exists():
        return
    try:
        r = HTTP.get(f"https://www.google.com/s2/favicons?domain={domain}&sz=64", timeout=10)
        if r.ok and r.content[:4] == b"\x89PNG":
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(r.content)
    except Exception:
        pass


# ---------------------------------------------------------------- AI

class ItemOut(BaseModel):
    i: int = Field(description="input index")
    keep: bool = Field(description="true only if relevant to subculture fans and not trivial")
    cat: Literal["new", "upd", "iss", "ani", "evt"]
    importance: int = Field(description="0 minor, 1 normal, 2 notable, 3 major")
    title_ko: str
    summary_ko: str
    points: List[str] = Field(description="0-3 short Korean key facts")
    game: str = Field(description="game/IP name in Korean if known, else original; empty if none")
    event_date: str = Field(description="YYYY-MM-DD of a future dated event in the article (launch, test start, broadcast, update), else empty")
    event_label: str = Field(description="short Korean label for event_date, else empty")
    cbt: bool = Field(description="true if this is about a closed/open beta test, playtest, or test recruitment")
    cbt_period: str = Field(description="test period in Korean like '12.15 ~ 12.22', else empty")
    cbt_platform: str = Field(description="platforms like 'Android · PC', else empty")


class BatchOut(BaseModel):
    items: List[ItemOut]


SYSTEM = """너는 한국의 서브컬쳐 게임 소식 편집자다. 독자는 서브컬쳐(애니풍 게임, 애니, 버튜버, 라노벨·만화, 굿즈·행사·콜라보) 팬이다.
입력 기사 목록을 보고 각 항목을 판단해 JSON으로만 답한다.

keep 기준:
- keep=true: 애니풍/미소녀/수집형 RPG 등 서브컬쳐 게임의 신작·사전등록·테스트·대형 업데이트·픽업·생방송 발표·매출/순위 이슈·논란, 애니 제작/방영, 버튜버 소식, 라노벨·만화 큰 소식, 굿즈·행사·콜라보.
- keep=false: 단순 출석/소규모 이벤트 공지, 점검 안내, 할인 세일 정보, 하드웨어/주변기기, 서브컬쳐와 무관한 게임(스포츠, 고포류, 일반 FPS 등), 뽀로로·핑크퐁 등 아동 IP와 웹툰(아주 큰 이슈가 아니면 제외), 광고성 기사, 인터뷰 잡담.
cat: new=신작·사전등록·테스트·출시, upd=업데이트·픽업·생방송·주년, iss=논란·사건·매출/순위·업계 이슈, ani=애니·버튜버·라노벨·만화, evt=행사·콜라보·굿즈.
importance: 3=대형 신작 발표/출시일 확정/대형 논란/메이저 IP 주년 생방송, 2=주목할 소식, 1=일반, 0=사소함.
title_ko: 한국어 기사 제목(40자 이내, 핵심만, 낚시 표현 없이). 원문이 한국어면 다듬기만.
summary_ko: 1~2문장 한국어 요약. 사실만, 추측 금지.
points: 날짜·플랫폼·보상 같은 구체 사실 최대 3개. 없으면 빈 배열.
모든 항목에 대해 빠짐없이 답한다(keep=false여도 i, keep, cat만 채우고 나머지는 빈 값 허용)."""


def ai_batch(client, batch: list[dict], today: str) -> list[ItemOut] | None:
    lines = []
    for n, it in enumerate(batch):
        lines.append(json.dumps({"i": n, "source": it["src"], "region": it["region"], "title": it["title"],
                                 "text": it["text"][:500]}, ensure_ascii=False))
    import anthropic
    try:
        resp = client.messages.parse(
            model=MODEL, max_tokens=16000, system=SYSTEM,
            messages=[{"role": "user", "content": f"오늘 날짜(KST): {today}\n\n" + "\n".join(lines)}],
            output_format=BatchOut,
        )
    except anthropic.RateLimitError:
        log("ai rate limited; retry next run")
        return None
    except anthropic.APIStatusError as ex:
        log("ai error", ex.status_code, str(ex.message)[:200])
        return None
    except anthropic.APIConnectionError:
        log("ai connection error")
        return None
    if resp.stop_reason not in ("end_turn", "stop_sequence") or resp.parsed_output is None:
        log("ai stop", resp.stop_reason)
        return None
    return resp.parsed_output.items


def apply_translation(items: list[dict], cache: dict):
    """Fill Korean title/summary from title_orig/summary_orig; mark items still waiting for translation."""
    by_lang: dict[str, list[dict]] = {}
    for x in items:
        if x.get("title_orig") and x.get("lang", "ko") != "ko":
            by_lang.setdefault(x["lang"], []).append(x)
    for sl, group in by_lang.items():
        texts = [x["title_orig"] for x in group] + [x.get("summary_orig", "") for x in group]
        rules.translate(texts, sl, cache)
        for x in group:
            prev_t, prev_s = x.get("title", ""), x.get("summary", "")
            had_ko = rules.HANGUL.search(prev_t or "") and prev_t != x["title_orig"]
            x["title"] = cache.get(x["title_orig"]) or (prev_t if had_ko else x["title_orig"])
            if x.get("summary_orig"):
                x["summary"] = cache.get(x["summary_orig"]) or (prev_s if prev_s and rules.HANGUL.search(prev_s) else x["summary_orig"])
            x["tr_pending"] = x["title_orig"] not in cache


def _major_ip(it: dict) -> str:
    """A tracked GAME (or VTuber group) behind a general-shop product; anime-only IPs do not count."""
    names = {g[0] for g in GAMES}
    ip = it.get("_ip") if it.get("_ip") in names else ""
    ip = ip or rules.guess_game(it.get("title_orig") or it["title"]) or rules.guess_game(it["title"])
    return "" if ip in rules.ANIME_NAMES and ip not in ("하츠네 미쿠",) else ip


def rule_pass(new: list[dict], state: dict) -> list[dict]:
    """No-API mode: keyword filter + rules + free machine translation (title and short summary)."""
    kept = []
    for it in new:
        if it.get("_ami") is not None and it.get("src") in GENERAL_SHOPS | {"아미아미"} and not _major_ip(it):
            continue
        if it.get("_ami") is not None:
            g_ = it.get("_ip") or rules.guess_game(it["title"])
            if not g_ and it.get("src") not in SHOP_SRC and not re.search(rules.GOODS_SUB + r"|ねんどろいど|フィギュア|スケール|figma|Figure|Nendoroid|Acrylic|Plush|Prize|Scale|Ichiban Kuji|Character|Anime|Game", it["title"], re.I):
                continue
        elif not it.get("_off") and not it.get("_bh") and not rules.is_sub(it):
            continue
        it.update(rules.classify(it))
        if it.get("_off"):  # official notice: always an update of that game
            og_ = bool(re.search(r"굿즈|グッズ|周边|商品化|피규어|フィギュア|手办|一番くじ|제일복권|팝업 ?스토어|ポップアップ|コラボカフェ|콜라보 ?카페|merch", it["title"], re.I))
            it.update({"game": it["_off"], "upd": not og_, "official": True, "goods": og_,
                       "cat": "gds" if og_ else ("off" if it.get("cat") == "off" else "upd")})
            it["importance"] = rules.importance(it["title"], it["cat"], True, game=it["game"])
        if it.get("_ami") is not None:
            it["shop"] = True  # a product listing (price / status / date), shown in the goods catalog
            if it.get("cur") == "CNY" and not it.get("price"):
                it["price"] = _cn_price(it["title"] + " " + (it.get("text") or ""))
            if not it.get("status"):
                t_ = it["title"]
                it["status"] = ("예약 중" if re.search(r"预售|预约|予約|受注|예약", t_) else "판매 중" if re.search(r"开售|上架|上新|発売中|販売中|판매", t_)
                                else "공개" if re.search(r"实物|展示|公开|公開|공개|预告|情报", t_) else "")
            it.update({"cat": "gds", "goods": True, "collab": False, "upd": False, "importance": 1, "game": it.get("_ip") or rules.guess_game(it["title"]) or "",
                       "event_date": it["_ami"] if re.match(r"\d{4}-\d{2}-\d{2}$", it["_ami"]) else None, "event_label": it.get("dlabel") or "발매"})
        if it.get("_bh"):  # China licence approval
            it.update({"cat": "new", "game": "" if it["_bh"] == "판호" else it["_bh"], "goods": False, "collab": False, "upd": False,
                       "importance": 2 if it["_bh"] == "판호" else 3})
        if it.get("_cal"):
            cal = it["_cal"]
            it.update({"cat": "new", "importance": 2, "event_date": cal["date"], "event_label": cal["label"], "cbt": cal["cbt"], "game": cal["game"],
                       "goods": False, "collab": False})
        if it.get("_bili"):
            it.update({"cat": "new", "importance": 2, "game": it["title"].split("] ", 1)[-1], "goods": False, "collab": False})
        if it.get("_tt"):
            it.update({"cat": "new", "importance": 2, "game": it["title"].split("] ", 1)[-1]})
        kept.append(it)
    cache = state.setdefault("tr", {})
    by_lang: dict[str, list[dict]] = {}
    for it in kept:
        by_lang.setdefault("ko" if it.get("_ko") else rules.LANG.get(it["region"], "en"), []).append(it)
    for sl, group in by_lang.items():
        for x in group:
            x["title_orig"] = x["title"] if sl != "ko" else ""
            sm = x["text"] if x.get("_tt") or x.get("_cal") or x.get("_bili") else rules.summarize(x["text"], x["title"], 150 if sl == "ko" else 110)
            x["summary_orig"] = sm if sl != "ko" else ""
            x["lang"] = sl
            x["summary"] = sm
        apply_translation(group, cache)
    # keep translation cache small
    if len(cache) > 4000:
        for k in list(cache)[: len(cache) - 3000]:
            cache.pop(k, None)
    log("rules kept", len(kept), "of", len(new))
    return kept


BRIEF_SYSTEM = "너는 서브컬쳐 게임 소식 편집자다. 주어진 오늘의 주요 소식에서 가장 중요한 3개를 골라 각 한 줄(35자 이내) 한국어 요약으로 답한다. 줄마다 '- '로 시작한다. 다른 말은 하지 않는다."


def make_briefing(client, items: list[dict]) -> list[str]:
    top = sorted(items, key=lambda x: (x.get("importance", 0), x["published"]), reverse=True)[:40]
    if not top:
        return []
    if client is None:  # mix sources: at most one TapTap line
        picks, tt = [], 0
        for x in top:
            if x["src"] == "TapTap":
                if tt:
                    continue
                tt += 1
            picks.append(x["title"][:60])
            if len(picks) == 3:
                break
        return picks
    import anthropic
    try:
        r = client.messages.create(model=MODEL, max_tokens=2000, system=BRIEF_SYSTEM,
                                   messages=[{"role": "user", "content": "\n".join(f"- {x['title']}: {x['summary']}" for x in top)}])
        text = "".join(b.text for b in r.content if b.type == "text")
        lines = [l.lstrip("-• ").strip() for l in text.splitlines() if l.strip()]
        return lines[:3] or [x["title"][:40] for x in top[:3]]
    except anthropic.APIError:
        return [x["title"][:40] for x in top[:3]]


# ---------------------------------------------------------------- push

def b64u(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def load_subscription() -> dict | None:
    """subscription.enc = ECDH(P-256) with the VAPID key + HKDF-SHA256 + AES-GCM, written by the app."""
    d = os.environ.get("VAPID_PRIVATE_KEY", "").strip()
    if not d or not SUB_FILE.exists():
        return None
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    try:
        blob = json.loads(SUB_FILE.read_text())
        priv = ec.derive_private_key(int.from_bytes(b64u(d), "big"), ec.SECP256R1())
        peer = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), b64u(blob["epk"]))
        shared = priv.exchange(ec.ECDH(), peer)
        key = HKDF(algorithm=hashes.SHA256(), length=32, salt=b"", info=b"otaku-news-sub").derive(shared)
        plain = AESGCM(key).decrypt(b64u(blob["iv"]), b64u(blob["c"]), None)
        return json.loads(plain)
    except Exception as ex:
        log("subscription decrypt fail", type(ex).__name__)
        return None


def send_push(sub: dict, title: str, body: str, url: str = "./"):
    vapid = os.environ.get("VAPID_PRIVATE_KEY")
    if not vapid:
        log("push skipped: no VAPID key")
        return
    from pywebpush import WebPushException, webpush
    try:
        webpush(subscription_info=sub, data=json.dumps({"title": title, "body": body, "url": url}, ensure_ascii=False),
                vapid_private_key=vapid, vapid_claims={"sub": "mailto:otaku-news@users.noreply.github.com"}, ttl=3600)
        log("push sent:", title)
    except WebPushException as ex:
        log("push fail", str(ex)[:200])


def notify(state: dict, fresh: list[dict], total_new: int):
    settings = load_json(SETTINGS_FILE, {"mode": "hot"})
    mode = settings.get("mode", "hot")
    kst = datetime.now(KST)
    if mode == "off" or not (8 <= kst.hour < 23):
        log("push: quiet hours or off")
        return
    sub = load_subscription()
    if not sub:
        log("push: no subscription")
        return
    today = kst.strftime("%Y-%m-%d")
    if mode in ("hot", "morning") and state.get("digest_date") != today:
        since = state.get("digest_since") or iso(NOW - timedelta(hours=24))
        cnt = sum(1 for x in load_json(DATA / "feed.json", {}).get("items", []) if x["published"] >= since)
        if cnt:
            send_push(sub, f"오늘의 서브컬쳐 소식 {cnt}건", " · ".join(state.get("briefing", [])[:2]) or "새 소식을 확인하세요")
        state["digest_date"] = today
        state["digest_since"] = iso(NOW)
        return
    if mode == "all" and fresh:
        send_push(sub, f"새 소식 {len(fresh)}건", fresh[0]["title"])
        return
    if mode == "hot":
        hot = [x for x in fresh if x.get("importance", 0) >= 3][:3]
        if hot:
            send_push(sub, "중요 소식" if len(hot) == 1 else f"중요 소식 {len(hot)}건", " / ".join(x["title"] for x in hot), hot[0]["url"])


# ---------------------------------------------------------------- main

MIXED_SRC = {"루리웹", "인벤", "게임메카", "4Gamer", "電ファミ", "インサイド", "AUTOMATON", "游戏陀螺", "AppBank", "Game*Spark", "触乐", "机核", "游研社", "Gematsu", "Siliconera", "ファミ通"}


DISC_NEW = re.compile(r"신작|新作|新游|발표|発表|首曝|최초 ?공개|사전 ?등록|事前登録|사전 ?예약|CBT|베타|βテスト|테스트 ?참가|announce|reveal", re.I)
DISC_NOT = re.compile(r"애니메이션|アニメ|성우|영화|만화|코믹|드라마|DLC|주년|周年|에디션|굿즈|グッズ|피규어|フィギュア|콜라보|コラボ|카페|팝업|"
                      r"업데이트|アップデート|시즌|버전|ver\.|랭킹|순위|TOP", re.I)
QUOTE_T = re.compile(r"『([^』]{2,30})』|《([^》]{2,30})》")
DISC_SKIP_SRC = {"ナタリー", "コミックナタリー", "Anime Corner", "Crunchyroll", "アニメ!アニメ!", "PR TIMES"}
QUOTE = re.compile(r"『([^』]{2,30})』|「([^」]{2,30})」|《([^》]{2,30})》|'([^']{2,30})'|‘([^’]{2,30})’|\"([^\"]{2,30})\"")


def discover_games(items: list, state: dict) -> int:
    """New games named in announcement headlines (quoted title) become tracked games: tagging, game list, relevance."""
    disc = state.setdefault("disc_games", {})
    n = 0
    for x in items:
        t, o = x.get("title") or "", x.get("title_orig") or ""
        if x.get("cat") not in ("new", "upd") or x.get("game") or not (DISC_NEW.search(t) or re.search(r"발매|출시|체험판|배포 시작|정식 서비스", t)) \
                or DISC_NOT.search(t) or x.get("goods") or x.get("src") in DISC_SKIP_SRC:
            continue
        # title brackets only: 『』《》 (JP/CN convention); Korean press quotes '' only next to "신작" / "게임"
        q = QUOTE_T if not (x.get("region") == "KR" and re.search(r"신작|게임|RPG", t)) else QUOTE
        ko = [next(g for g in m if g) for m in q.findall(t)]
        orig = [next(g for g in m if g) for m in QUOTE_T.findall(o)] if o and o != t else []
        for i, k in enumerate(ko):
            k = re.sub(r"\s+", " ", k).strip(" :：-")
            if not (2 <= len(k) <= 30) or rules.guess_game(k) or re.search(r"[.!?。！？]|\d+[일월년]", k) or k in disc:
                continue
            al = [orig[i]] if i < len(orig) and orig[i] != k else []
            disc[k] = al
            n += 1
    if len(disc) > 400:
        state["disc_games"] = dict(list(disc.items())[-400:])
    return n


def fetch_upcoming(state: dict) -> list[dict]:
    """Upcoming subculture games from two gacha trackers + Steam 'Anime' popular coming-soon (once a day).
    Every name joins the game dictionary so news about it gets tagged; the list is shown in the new-game tab."""
    import html as _h
    cache = state.setdefault("upcoming", {})
    if cache.get("ts", "") > iso(NOW - timedelta(hours=20)) and cache.get("rows"):
        rows = cache["rows"]
    else:
        rows, seen_ = [], set()
        try:
            s_ = _h.unescape(HTTP.get("https://revenue.ennead.cc/upcoming", headers=SHOP_UA, timeout=25).text)
            for m in re.finditer(r'"game_name":\[0,"([^"]+)"\],"game_icon":\[0,"([^"]*)"\].*?"developer":\[0,"([^"]*)"\].*?"release_date":\[0,(null|"[^"]*")\]', s_):
                rows.append({"en": m[1], "icon": m[2], "dev": m[3], "date": (m[4].strip('"')[:10] if m[4] != "null" else ""), "src": "ennead"})
        except Exception as ex:  # noqa: BLE001
            log("upcoming ennead fail", type(ex).__name__)
        try:
            s_ = _h.unescape(HTTP.get("https://www.gacha.gg/upcoming", headers=SHOP_UA, timeout=25).text)
            for m in re.finditer(r'<img src="(/img/games/[^"]+-icon\.webp)"[^>]*>.*?group-hover:text-link">([^<]+)</span><span class="block truncate text-base text-lighter[^"]*">([^<]+)</span>', s_):
                rows.append({"en": m[2].strip(), "icon": "https://www.gacha.gg" + m[1], "dev": m[3].split("/")[0].strip(), "date": "", "src": "gacha.gg"})
        except Exception as ex:  # noqa: BLE001
            log("upcoming gacha.gg fail", type(ex).__name__)
        try:
            js = HTTP.get("https://store.steampowered.com/search/results/", params={"tags": 4085, "filter": "popularcomingsoon", "json": 1, "count": 40, "cc": "kr", "l": "koreana"},
                          timeout=25).json()
            for i_ in js.get("items") or []:
                nm = i_.get("name") or ""
                if re.search(r"demo|soundtrack|supporter|dlc|pack|ost|artbook|hentai|sex|nsfw|r18|18\+", nm, re.I):
                    continue
                rows.append({"en": nm, "ko": nm if rules.HANGUL.search(nm) else "", "icon": i_.get("logo", ""), "dev": "", "date": "", "src": "Steam", "indie": True})
        except Exception as ex:  # noqa: BLE001
            log("upcoming steam fail", type(ex).__name__)
        uniq = {}
        for r_ in rows:
            k = re.sub(r"[\W_]+", "", r_["en"].lower())
            if k and k not in uniq:
                uniq[k] = r_
            elif k in uniq and r_.get("date") and not uniq[k].get("date"):
                uniq[k]["date"] = r_["date"]
        rows = list(uniq.values())
        if rows:
            cache.update({"ts": iso(NOW), "rows": rows})
        else:
            rows = cache.get("rows", [])
    # Korean name: dictionary name if known, else Steam's Korean title, else machine translation (cached)
    names = cache.setdefault("ko", {})
    todo = [r_["en"] for r_ in rows if not r_.get("indie") and not r_.get("ko") and not rules.guess_game(r_["en"]) and r_["en"] not in names]
    if todo:
        for en, ko in zip(todo, rules.translate(todo, "en", state.setdefault("tr", {}))):
            names[en] = ko if ko and ko != en else en
    out = []
    for r_ in rows:
        if len(r_["en"]) < 4 or re.search(EXCL_RX + '|Haikyu', r_["en"] + (r_.get("ko") or ""), re.I):
            continue
        ko = rules.guess_game(r_["en"]) or r_.get("ko") or names.get(r_["en"]) or r_["en"]
        if not r_.get("indie"):  # Steam titles stay a list only (plain words like "Pink Light" would mis-tag news)
            rules.register_games([[ko, r_["en"]]])
        out.append({**r_, "ko": ko})
    log("upcoming games", len(out))
    return out


def source_health(raw: list[dict], videos: list[dict], state: dict):
    """Remember when each source last returned something. Sources silent for 3+ days are listed in the run summary
    (GitHub Actions page) and in feed.json "health", so a broken site or changed API is noticed instead of fading out."""
    h: dict = state.setdefault("health", {})
    cnt = collections.Counter("Google News" if it.get("gn") else it.get("src") or "?" for it in raw)
    cnt["YouTube"] = len(videos)
    now = iso(NOW)
    for src, n in cnt.items():
        if n:
            h[src] = now
    old = iso(NOW - timedelta(days=3))
    gone = iso(NOW - timedelta(days=30))
    for k in [k for k, v in h.items() if v < gone]:
        h.pop(k)  # removed sources stop being reported after a month
    try:  # games we stopped tracking are not "broken sources"
        import official as _of
        _skip = {re.sub(r"\s", "", g) for g in _of.OFF_SKIP}
    except Exception:  # noqa: BLE001
        _skip = set()
    for k in [k for k in h if any(sk and sk in re.sub(r"\s", "", k) for sk in _skip)]:
        h.pop(k)
    stale = sorted(k for k, v in h.items() if v < old)
    state["stale"] = stale
    log("sources", len(cnt), "active;", len(stale), "silent 3d+:", ", ".join(stale[:20]))
    summ = os.environ.get("GITHUB_STEP_SUMMARY")
    if summ:
        with open(summ, "a", encoding="utf-8") as f:
            f.write(f"### Sources\n{len(cnt)} returned items this run.\n\n")
            f.write(("**Silent 3+ days:** " + ", ".join(stale) + "\n") if stale else "No silent sources.\n")


def body_llm(x: dict) -> bool:
    """Article bodies get the AI translator for notable items while a fifth of the request budget is still free
    (titles and summaries come first); the rest use Google MT."""
    return (x.get("official") or (x.get("importance") or 0) >= 2) and rules.LLM["used"] < rules.LLM["budget"] * 0.8 and rules.llm_ready()


TH_DIR = DOCS / "th"


def fix_img(u: str) -> str:
    """Repair picture URLs that never load: viewer pages that wrap the real file, CDN links missing their size suffix."""
    if not u:
        return ""
    m = re.match(r"https?://newgame\.17173\.com/viewpic\.htm\?url=(.+)", u)
    if m:
        v = urllib.parse.unquote(m.group(1))
        return "https:" + v if v.startswith("//") else v
    if "prcdn.freetls.fastly.net/release_image/" in u and not re.search(r"-\d+x\d+\.\w+", u):
        return ""  # PR TIMES feed links lack the "-WxH" part (403); og:image backfill finds the real one
    return u


def make_thumbs(items: list[dict], state: dict, budget_s: int = 300):
    """Small webp copies of item pictures served from our own site (docs/th/<hash>.webp): fast on phones and immune
    to hotlink blocks. Kept in the Actions cache, not git. Items get "th" = hash; the app falls back to the original."""
    from PIL import Image, ImageOps
    import io
    TH_DIR.mkdir(parents=True, exist_ok=True)
    have = {p.stem for p in TH_DIR.glob("*.webp")}
    fails: dict = state.setdefault("th_fail", {})
    want: dict = {}
    for x in items:
        u = x.get("image") or ""
        x.pop("th", None)
        if u.startswith("http") and "ytimg.com" not in u:
            k = hid(u)
            want.setdefault(k, (u, x.get("url") or ""))
            x["_thk"] = k
    todo = [(k, u, ref) for k, (u, ref) in want.items() if k not in have and fails.get(k, 0) < 3]
    t0 = time.time()

    def one(job):
        k, u, ref = job
        if time.time() - t0 > budget_s:
            return k, None
        try:
            hd = {"Referer": ref} if ref.startswith("http") else {}
            r = HTTP.get(u, timeout=15, headers=hd)
            if r.status_code in (401, 403) and hd:
                r = HTTP.get(u, timeout=15)  # some CDNs refuse foreign referers but allow none
            r.raise_for_status()
            im = Image.open(io.BytesIO(r.content))
            im.seek(0)
            im = ImageOps.exif_transpose(im)
            if im.width < 120 or im.height < 60:
                return k, False
            im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
            im.thumbnail((640, 1280))
            im.save(TH_DIR / f"{k}.webp", "WEBP", quality=72, method=4)
            return k, True
        except Exception:
            return k, False

    made = failed = 0
    with ThreadPoolExecutor(12) as ex:
        for k, ok in ex.map(one, todo):
            if ok:
                made += 1
                have.add(k)
                fails.pop(k, None)
            elif ok is False:
                failed += 1
                fails[k] = fails.get(k, 0) + 1
    for x in items:
        k = x.pop("_thk", None)
        if k and k in have:
            x["th"] = k
    gone = 0
    for p in TH_DIR.glob("*.webp"):
        if p.stem not in want:
            p.unlink()
            gone += 1
    state["th_fail"] = {k: v for k, v in fails.items() if k in want}
    log("thumbs", "made", made, "failed", failed, "removed", gone, "total", len(want), "missing", len(todo) - made - failed)


ARC_DROP = {"th", "img_try", "summary_orig", "ai", "lang", "tr_pending", "maker", "cbt_period", "cbt_platform", "sv", "tv", "note", "art_try", "og_tried",
            "art_v", "dlabel", "kind", "text", "points", "_body", "also"}


def write_archive(leaving: list[dict], live_ids: set) -> set:
    """Items that leave the live feed (too old / over the cap) are kept for good in docs/data/archive/YYYY-MM.json.
    The app loads those months on demand. Returns ids whose reader pages stay (archived in the last 60 days)."""
    ARC = DATA / "archive"
    ARC.mkdir(parents=True, exist_ok=True)
    by_m: dict = {}
    for x in leaving:
        if x["id"] in live_ids or not x.get("published"):
            continue
        t = (x.get("game") or "") + " " + x.get("title", "") + " " + (x.get("title_orig") or "") + " " + (x.get("src") or "")
        if re.search(EXCL_RX, t, re.I) or (x.get("cat") != "ani" and not x.get("goods") and re.search(EXCL_GAME_RX, t)):
            continue
        by_m.setdefault(x["published"][:7], []).append({k: v for k, v in x.items() if k not in ARC_DROP and v not in (None, "", False, [], {})})
    for m, rows in by_m.items():
        f = ARC / f"{m}.json"
        old = load_json(f, {"items": []}).get("items", [])
        cur = {x["id"]: x for x in old}
        cur.update({x["id"]: x for x in rows})
        arr = sorted(cur.values(), key=lambda x: x["published"], reverse=True)
        f.write_text(json.dumps({"month": m, "items": arr}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    months = []
    for f in sorted(ARC.glob("20??-??.json"), reverse=True):
        arr = load_json(f, {"items": []}).get("items", [])
        months.append({"m": f.stem, "n": len(arr)})
    save_json(ARC / "index.json", {"updated_at": iso(NOW), "months": months})
    keep, lim = set(), iso(NOW - timedelta(days=60))
    for f in sorted(ARC.glob("20??-??.json"), reverse=True)[:3]:
        keep |= {x["id"] for x in load_json(f, {"items": []}).get("items", []) if x.get("art") and x["published"] >= lim}
    log("archive", sum(len(v) for v in by_m.values()), "new;", ", ".join(f"{m['m']} {m['n']}" for m in months[:4]))
    return keep


def main():
    state = load_json(STATE_FILE, {})
    # games found earlier (headline discovery + new Chinese games from TapTap / bilibili) join the dictionary
    n_reg = rules.register_games([[k] + v for k, v in state.get("disc_games", {}).items()]
                                 + [[ko, zh] for zh, ko in state.get("cn_new_ko", {}).items() if ko])
    log("registered discovered games", n_reg)
    try:
        upcoming = fetch_upcoming(state)
    except Exception as ex:  # noqa: BLE001
        log("upcoming fail", type(ex).__name__, ex)
        upcoming = []
    seen: dict = state.setdefault("seen", {})
    feed = load_json(DATA / "feed.json", {"items": [], "videos": [], "charts": [], "briefing": []})
    first_run = not seen
    window = timedelta(days=30) if BACKFILL else timedelta(hours=30 if first_run else 72)

    # 1) gather
    raw: list[dict] = []
    with ThreadPoolExecutor(8) as ex:
        for r in ex.map(fetch_feed, FEEDS):
            raw.extend(r)
    raw.extend(fetch_famitsu())
    raw.extend(fetch_gnews())
    try:
        import official
        offs = official.all_official()
        try:  # official YouTube community posts (one channel per game: the Korean / main channel first)
            from sources import YOUTUBE as _YT
            yt_ch: dict = {}
            for c_ in _YT:
                if c_.get("agg") or c_.get("cat") in ("anime", "vtuber"):
                    continue
                g_ = official.YT_GAME.get(c_["name"]) or rules.guess_game(c_["name"])
                if not g_ or g_ in official.OFF_SKIP or g_ in rules.ANIME_NAMES:
                    continue
                base_ = "(" not in c_["name"]
                if g_ not in yt_ch or (base_ and not yt_ch[g_][1]):
                    yt_ch[g_] = (c_["id"], base_)
            ytp = official.yt_posts([(g_, v_[0]) for g_, v_ in yt_ch.items()], state.setdefault("yt_posts", {}))
            log("youtube posts", len(ytp), "channels", len(yt_ch))
            offs += ytp
        except Exception as ex:  # noqa: BLE001
            log("youtube posts fail", type(ex).__name__, ex)
        covered = {g for g, *_ in official.HOYO_GAMES} | {g for g, _ in official.LOUNGES}
        skip_cn = covered | official.LEAD_JP | official.KR_SAME
        cn_list, seen_cn = [], set()
        for g in GAMES:
            zhs = [a for a in g[1:] if re.search(r"[\u4e00-\u9fff]", a) and not re.search(r"[\u3040-\u30ff]", a) and len(a) >= 2]
            if g[0] in seen_cn:
                continue
            if zhs and g[0] not in skip_cn and g[0] not in rules.ANIME_NAMES:
                seen_cn.add(g[0])
                cn_list.append((g[0], sorted(zhs, key=lambda a: -len(a))))
        # new / in-development Chinese anime-style games found on TapTap (auto-tracked)
        xua = urllib.parse.unquote(TAPTAP_XUA)
        # the new-game scan costs ~50 TapTap calls; once a day is enough and leaves the firewall's allowance to notices
        ngc = state.get("tt_new_cache") or {}
        if ngc.get("t", "") > iso(NOW - timedelta(hours=20)) and ngc.get("list"):
            news_g = ngc["list"]
        else:
            try:
                news_g = official.taptap_new_games(xua)
                if news_g:
                    state["tt_new_cache"] = {"t": iso(NOW), "list": news_g}
            except Exception as ex:  # noqa: BLE001
                news_g = ngc.get("list") or []
                log("taptap new games fail", type(ex).__name__)
        alias_ko = {a.replace(" ", ""): g[0] for g in GAMES for a in g[1:]}
        from games import CN_KO, CN_SKIP
        news_g = [g for g in news_g if g["title"] not in CN_SKIP and "测试版" not in g["title"]]
        names_ko = state.setdefault("cn_new_ko", {})
        fix = state.setdefault("cn_ko_fix", {})
        for zh_, ko_ in list(names_ko.items()):
            if zh_ in CN_SKIP:
                fix[ko_] = ""
            elif zh_ in CN_KO and CN_KO[zh_] != ko_:
                fix[ko_] = CN_KO[zh_]
        names_ko.update(CN_KO)
        todo_tr = [g["title"] for g in news_g if g["title"].replace(" ", "") not in alias_ko and g["title"] not in names_ko]
        if todo_tr:
            for zh_, ko_ in zip(todo_tr, rules.translate(todo_tr, "zh-CN", {})):
                if ko_ and ko_ != zh_:
                    names_ko[zh_] = ko_.strip()
        listed = {r[0] for r in cn_list}
        new_rows = []
        for g in news_g:
            ko_ = alias_ko.get(g["title"].replace(" ", "")) or names_ko.get(g["title"])
            if not ko_ or ko_ in skip_cn or ko_ in listed:
                continue
            listed.add(ko_)
            new_rows.append((ko_, [g["title"]], g["app_id"]))
        state["cn_new"] = [{"ko": r[0], "zh": r[1][0], "app_id": r[2]} for r in new_rows]
        log("taptap new games", len(news_g), "tracked", len(new_rows))
        cn_list = new_rows + cn_list
        cn_list = [r for r in cn_list if r[0] not in official.OFF_SKIP]
        tto = official.taptap_official(cn_list, xua, state.setdefault("tt_groups", {}), per_game=5, max_games=140)
        log("official taptap", len(tto), "games", len(cn_list), "| api", official.TT_STATS)
        try:
            state["tt_cover"] = official.tt_banners(cn_list, state.setdefault("tt_groups", {}), xua)
        except Exception as ex:  # noqa: BLE001
            log("tt banners fail", type(ex).__name__)
        offs += tto
        offs = [o_ for o_ in offs if o_.get("_off") not in official.OFF_SKIP and not any(o_.get("src", "").startswith(g_ + " 공식") for g_ in official.OFF_SKIP)]
        raw.extend(offs)
        log("official", len(offs))
        # China licence (版号) lists: tracked games + anime-style games found via TapTap tags
        import banhao
        rows = banhao.latest()
        known = {banhao._norm(a): g[0] for g in GAMES for a in g[1:] if re.search(r"[\u4e00-\u9fff]", a)}
        known.update({banhao._norm(c["zh"]): c["ko"] for c in state.get("cn_new", [])})
        bh_cache = state.setdefault("banhao_tt", {})
        todo_bh = [r["name"] for r in rows if banhao._norm(r["name"]) not in known and r["name"] not in bh_cache][:150]
        with ThreadPoolExecutor(6) as ex_:
            list(ex_.map(lambda nm: banhao.is_anime_game(nm, xua, bh_cache, official._tt_get), todo_bh))
        bh_anime = {r["name"] for r in rows if bh_cache.get(r["name"])}
        if bh_anime:
            names_tr = sorted(bh_anime)
            for zh_, ko_ in zip(names_tr, rules.translate(names_tr, "zh-CN", state.setdefault("tr", {}))):
                known[banhao._norm(zh_)] = CN_KO.get(zh_) or (ko_ if rules.HANGUL.search(ko_ or "") else zh_)
        bh = banhao.items(rows, known, bh_anime)
        raw.extend(bh)
        log("banhao rows", len(rows), "anime", len(bh_anime), "items", len(bh))
    except Exception as ex:  # noqa: BLE001
        log("official fail", type(ex).__name__, ex)
    tap = fetch_taptap()
    global _TR_CACHE
    _TR_CACHE = state.setdefault("tr", {})
    raw.extend(fetch_amiami())
    raw.extend(fetch_amiami_games())
    raw.extend(fetch_goodsmile())
    raw.extend(fetch_shops())
    raw.extend(fetch_shopify())
    raw.extend(fetch_miyoushe())
    raw.extend(fetch_yostar_jp())
    raw.extend(fetch_kurobbs())
    raw.extend(fetch_skland())
    raw.extend(fetch_artplex())
    raw.extend(fetch_movic())
    videos = fetch_youtube()
    calendar = fetch_taptap_calendar()
    source_health(raw, videos, state)
    cn_games = set(state.get("cn_games", []))
    cn_games |= {g["title"] for g in tap} | {e["title"] for e in calendar if e["sub"]}
    state["cn_games"] = sorted(cn_games)[-600:]
    rules.add_runtime_keywords(cn_games)

    # TapTap: a game becomes a news item the first time it enters the reserve/new ranking
    tt_seen: dict = state.setdefault("taptap_seen", {})
    tcache = state.setdefault("tr", {})
    from games import CN_KO as _CNKO
    _alias = {a.replace(" ", ""): g[0] for g in GAMES for a in g[1:]}
    _auto = state.get("cn_new_ko", {})

    def cn_names(zhs: list) -> list:
        """Korean game names: hand-made names, then known aliases, then machine translation."""
        tr_ = rules.translate(zhs, "zh-CN", tcache)
        return [_CNKO.get(z) or _alias.get((z or "").replace(" ", "")) or _auto.get(z) or t for z, t in zip(zhs, tr_)]

    def ev_kind(tp: str) -> str:
        tp = (tp or "").strip()
        return TAPTAP_EVENT_KO.get(tp) or next((v for k, v in TAPTAP_EVENT_KO.items() if k in tp), "") or "일정"
    fresh_tt = [g for g in tap if str(g["app_id"]) not in tt_seen and ({"reserve", "new"} & set(g["ranks"]))]
    names_ko = cn_names([g["title"] for g in fresh_tt])
    recs_ko = rules.translate([g["rec"] for g in fresh_tt], "zh-CN", tcache)
    for g, nk, rk in zip(fresh_tt, names_ko, recs_ko):
        name = nk
        ranks = " · ".join({"reserve": "예약", "new": "신작", "hot": "인기"}[k] + f" {v}위" for k, v in g["ranks"].items())
        raw.append({"id": hid(g["url"]), "url": g["url"], "title": f"[TapTap {ranks}] {name}",
                    "text": f"{rk} · 예약자 {g['reserve']:,}명 · 태그: {rules.tag_ko(g['tags'])}",
                    "image": g["banner"] or g["icon"], "published": iso(NOW), "src": "TapTap",
                    "domain": "taptap.cn", "region": "CN", "kind": "news", "_tt": str(g["app_id"]), "_ko": True,
                    "_rank": min(g["ranks"].values())})

    # TapTap calendar events (subculture games or games in the dictionary)
    cal_new = [e for e in calendar if e["title"] and (e["sub"] or rules.mentions_game(e["title"]))]
    _pri = lambda e: 0 if "测" in (e["type"] or "") else 1 if ("上线" in (e["type"] or "") or "公测" in (e["type"] or "")) else 2  # noqa: E731
    _one: dict = {}
    for e in sorted(cal_new, key=_pri):  # a game with pre-registration + test on the same day is one schedule entry (test wins)
        _one.setdefault((e["title"], e["date"]), e)
    cal_new = list(_one.values())
    cal_names = cn_names([e["title"] for e in cal_new])
    for e, nk in zip(cal_new, cal_names):
        kind = ev_kind(e["type"])
        name = nk
        raw.append({"id": hid(f"tapcal{e['event_id']}"), "url": e["url"], "title": f"[중국 {kind} {e['date'][5:].replace('-', '.')}] {name}",
                    "text": f"TapTap 일정: {e['date']} {kind} · 태그: {rules.tag_ko(e['tags'])}", "image": e["banner"] or e["icon"],
                    "published": iso(NOW), "src": "TapTap", "domain": "taptap.cn", "region": "CN", "kind": "news",
                    "_ko": True, "_cal": {"date": e["date"], "label": kind, "cbt": "测" in e["type"] or kind == "테스트", "game": name}})

    # bilibili pre-registration ranking (Chinese new games)
    bili = rankings.bilibili_reserve()
    b_seen: dict = state.setdefault("bili_seen", {})
    b_new = [g for g in bili if g["title"] and str(g["title"]) not in b_seen and (g["sub"] or rules.mentions_game(g["title"]))]
    b_names = cn_names([g["title"] for g in b_new])
    b_desc = rules.translate([rules.summarize(g["desc"], g["title"], 90) for g in b_new], "zh-CN", tcache)
    for g, nk, dk in zip(b_new, b_names, b_desc):
        name = nk
        raw.append({"id": hid("bili" + g["title"]), "url": g["url"], "title": f"[빌리빌리 예약 {g['rank']}위] {name}",
                    "text": f"{dk} · {g['dev']} · 태그: {rules.tag_ko(g['tags'])}", "image": g["image"] or g["icon"], "published": iso(NOW),
                    "src": "bilibili", "domain": "biligame.com", "region": "CN", "kind": "news", "_ko": True, "_rank": g["rank"], "_bili": g["title"]})
    for g in bili:
        rules.add_runtime_keywords([g["title"]] if g["sub"] else [])

    # 2) new items only
    by_id = {}
    stored_ids = {x["id"] for x in feed.get("items", [])}
    arc_known = set()
    if BACKFILL:
        for f in (DATA / "archive").glob("20??-??.json"):
            arc_known |= {x["id"] for x in load_json(f, {"items": []}).get("items", [])}
    shop_upd = {}  # stored shop listings: refresh price / status / title from the live shop every run
    for it in raw:
        if it.get("src") in SHOP_SRC and it["id"] in stored_ids:
            shop_upd[it["id"]] = {k: it[k] for k in ("price", "cur", "status", "price_from", "note") if it.get(k) not in (None, "")}
        # maker / official-shop products dropped by an older filter get another chance while they are still listed
        retry_shop = it.get("src") in SHOP_SRC and it["id"] not in stored_ids
        retry_off = bool(it.get("_off")) and it["id"] not in stored_ids  # notices cut by an older cap come back
        if BACKFILL:
            if it["id"] in by_id or it["id"] in arc_known or (it["id"] in stored_ids and not it.get("src") in SHOP_SRC):
                continue
        elif (it["id"] in seen and not retry_shop and not retry_off) or it["id"] in by_id:
            continue
        lim = timedelta(days=30) if it.get("src") in SHOP_SRC or BACKFILL else timedelta(days=10) if it.get("_off") else window
        if parse_iso(it["published"]) < NOW - lim:
            continue
        by_id[it["id"]] = it
    # same press release in several outlets -> keep one (prefer direct feeds over Google News)
    uniq, keys = {}, {x2: 1 for x2 in state.get("title_keys", [])}
    for it in sorted(by_id.values(), key=lambda x: (bool(x.get("gn")), x["published"])):
        k = ("shop:" + it["id"]) if it.get("src") in SHOP_SRC else re.sub(r"[\W_]+", "", it["title"].lower())[:36]
        if BACKFILL and k in keys and it["id"] not in stored_ids and not it.get("src") in SHOP_SRC:
            keys.pop(k)  # catch-up run: titles seen weeks ago were never stored
        if (k in keys and it["id"] in stored_ids if (it.get("src") in SHOP_SRC or it.get("_off")) else k in keys) or k in uniq:
            seen[it["id"]] = iso(NOW)
            continue
        uniq[k] = it
    state["title_keys"] = (list(keys) + list(uniq))[-3000:]
    new = sorted(uniq.values(), key=lambda x: x["published"], reverse=True)[:3000 if BACKFILL else MAX_NEW_PER_RUN]
    log("new candidates", len(new))

    # 3) AI judge + translate
    client = None
    if not NO_AI:
        import anthropic
        client = anthropic.Anthropic()
    today = datetime.now(KST).strftime("%Y-%m-%d")
    kept: list[dict] = []
    if client is None:
        kept = rule_pass(new, state)
        for it in new:
            seen[it["id"]] = iso(NOW)
    else:
        done_ids: list[str] = []
        for s in range(0, len(new), 30):
            batch = new[s:s + 30]
            res = ai_batch(client, batch, today)
            if res is None:
                continue  # not marked seen -> retried next run
            for r in res:
                if not 0 <= r.i < len(batch):
                    continue
                it = batch[r.i]
                if not r.keep:
                    continue
                it.update({"cat": r.cat, "importance": max(0, min(3, r.importance)), "title_orig": it["title"],
                           "title": r.title_ko or it["title"], "summary": r.summary_ko, "points": r.points[:3], "game": r.game,
                           "event_date": r.event_date if re.fullmatch(r"\d{4}-\d{2}-\d{2}", r.event_date or "") else "",
                           "event_label": r.event_label, "cbt": r.cbt, "cbt_period": r.cbt_period, "cbt_platform": r.cbt_platform})
                kept.append(it)
            done_ids += [it["id"] for it in batch]
        for i in set(done_ids):
            seen[i] = iso(NOW)
    for it in new:
        if it.get("_tt") and it["id"] in seen:
            tt_seen[it["_tt"]] = iso(NOW)
        if it.get("_bili") and it["id"] in seen:
            b_seen[it["_bili"]] = iso(NOW)
    log("kept", len(kept))

    # 4) images + source icons
    gn = [it for it in kept if it.get("gn")]
    for it in gn[:400] if BACKFILL else gn:  # sequential: decoder is rate limited
        resolve_gnews(it)
    # prefer the article's large og:image over small RSS thumbnails
    need = [it for it in kept if it["src"] not in ("TapTap", "bilibili") and "news.google.com" not in it["url"]]
    refill = []
    with ThreadPoolExecutor(8) as ex:
        for it, (img, desc) in zip(need, ex.map(lambda x: og_meta(x["url"]), need)):
            if img and not BAD_OG.search(img):  # site logos / favicons never replace the feed's own picture
                it["image"] = img
            # empty/too-short summary (Google News, thin RSS) -> article description
            if desc and len(it.get("summary") or "") < 40:
                sm = rules.summarize(desc, it.get("title_orig") or it["title"], 150 if it.get("lang", "ko") == "ko" else 110)
                if sm and sm not in (it.get("title_orig"), it["title"]):
                    if it.get("lang", "ko") != "ko":
                        it["summary_orig"] = sm
                        refill.append(it)
                    else:
                        it["summary"] = sm
    if refill:
        apply_translation(refill, state.setdefault("tr", {}))
    for d in {it["domain"] for it in kept if it["domain"]} | {"taptap.cn", "youtube.com"}:
        ensure_icon(d)

    # 5) merge + prune
    cutoff = iso(NOW - timedelta(days=KEEP_DAYS))
    # once AI is on, drop items that were stored without AI (raw titles)
    g_cutoff = iso(NOW - timedelta(days=30))  # goods stay a month: pre-orders run for weeks
    items = {x["id"]: x for x in feed.get("items", []) if x["published"] >= (g_cutoff if x.get("cat") == "gds" else cutoff)}
    aged = [x for x in feed.get("items", []) if x["id"] not in items]  # leaving the live feed -> monthly archive
    _cal_seen: dict = {}
    for k_, x in sorted(items.items(), key=lambda kv: (0 if "테스트" in kv[1]["title"] else 1, kv[1]["published"]), reverse=False):
        if x.get("src") == "TapTap" and x["title"].startswith("[중국 ") and x.get("event_date"):
            key_ = (x["url"], x["event_date"])
            if key_ in _cal_seen:
                items.pop(k_)
                continue
            _cal_seen[key_] = k_
    for x in items.values():  # content-type recheck of stored items (anime / manga / cafe news is not game news)
        if x.get("collab") and not x.get("shop"):
            x["collab"] = rules.is_collab((x.get("title_orig") or "") + " " + x["title"])
        c2 = rules.fix_cat(x)
        if c2 != x.get("cat"):
            x["cat"] = c2
            if c2 in ("ani", "evt"):
                x["upd"] = False
    raw_img = {it["id"]: it["image"] for it in raw if it.get("image") and not BAD_OG.search(it["image"])}
    for x in items.values():
        if not x.get("image") and raw_img.get(x["id"]):  # picture lost earlier (logo swap, banner rule): take the feed's again
            x["image"] = raw_img[x["id"]]
        if x.get("image") and fix_img(x["image"]) != x["image"]:
            x["image"] = fix_img(x["image"])
            x.pop("img_try", None)
    for x in items.values():  # one-time cleanup of summaries stored before the summarizer
        if x.get("sv") != 4:
            if x.get("points") and x.get("art"):
                x["points"] = [p for p in x["points"] if not rules.FILLER.search(p)]
                x["summary"] = rules.join_points(x["points"]) or x.get("summary", "")
            if x.get("summary") and x.get("src") not in ("TapTap", "bilibili"):
                x["summary"] = rules.tidy(x["summary"])
            if "upd" not in x:
                x["upd"] = not x.get("goods") and bool(re.search(rules.UPD_RE, (x.get("title_orig") or "") + " " + x["title"], re.I)) and bool(rules.mentions_game((x.get("title_orig") or "") + " " + x["title"]))
            x["sv"] = 4
    # backfill missing pictures (feeds without images, PV posts with only a YouTube embed); capped per run
    noimg = [x for x in items.values() if not x.get("image") and not x.get("shop") and x.get("src") not in ("TapTap", "bilibili")
             and "news.google.com" not in x["url"] and (x.get("img_try") or 0) < 2][:80]
    if noimg:
        with ThreadPoolExecutor(8) as ex:
            for x, im in zip(noimg, ex.map(lambda y: page_image(y["url"]), noimg)):
                x["img_try"] = (x.get("img_try") or 0) + 1
                if im:
                    x["image"] = im
        log("image backfill", sum(1 for x in noimg if x.get("image")), "/", len(noimg))
    # backfill empty summaries of stored items from the article description (capped per run)
    blank = [x for x in items.values() if not x.get("summary") and x.get("src") not in ("TapTap", "bilibili")
             and "news.google.com" not in x["url"] and not x.get("og_tried")][:150]
    if blank:
        fill = []
        with ThreadPoolExecutor(8) as ex:
            for x, (_, desc) in zip(blank, ex.map(lambda y: og_meta(y["url"]), blank)):
                x["og_tried"] = True
                sm = rules.summarize(desc, x.get("title_orig") or x["title"], 150 if x.get("lang", "ko") == "ko" else 110) if desc else ""
                if not sm:
                    continue
                if x.get("lang", "ko") != "ko":
                    x["summary_orig"] = sm
                    fill.append(x)
                else:
                    x["summary"] = sm
        if fill:
            apply_translation(fill, state.setdefault("tr", {}))
        log("summary backfill", sum(1 for x in blank if x.get("summary")), "of", len(blank))
    for x in items.values():  # re-check update flag with the guide filter
        if x.get("upd") and (re.search(rules.GUIDE_RE, (x.get("title_orig") or "") + " " + x["title"], re.I) or x.get("domain", "").endswith(rules.GUIDE_DOMAINS)):
            x["upd"] = False
    for x in items.values():  # re-check category / game / update flag with the current rules
        tt = (x.get("title_orig") or "") + " " + x["title"]
        g = rules.guess_game(x.get("title_orig") or "") or rules.guess_game(x["title"])
        if g and not x.get("official") and x.get("src") not in ("TapTap", "bilibili"):
            x["game"] = g
        if not x.get("official"):
            x["upd"] = bool(x.get("upd")) and rules.is_update(x["title"], x.get("game", "")) and not re.search(rules.UPD_EXCL, tt, re.I)
        if re.search(rules.ISSUE_RE, tt, re.I) and not x.get("goods"):
            x["cat"] = "iss"
        elif x.get("cat") == "iss":
            x["cat"] = "upd"
        if x.get("cat") not in ("iss",) and x.get("src") not in ("TapTap", "bilibili") and (re.search(rules.EVENT_RE, tt, re.I) or (re.search(rules.EVENT_GENERIC, tt) and not x.get("collab") and not x.get("goods"))) \
                and not re.search(r"コラボカフェ|콜라보 ?카페", tt):
            x["cat"] = "off"
        elif x.get("cat") == "off" and not re.search(rules.EVENT_RE + "|" + rules.EVENT_GENERIC, tt, re.I):
            x["cat"] = "evt" if x.get("collab") else "upd"
        if x.get("src") not in ("TapTap", "bilibili"):
            x["importance"] = rules.importance(tt, x.get("cat", ""), bool(x.get("official")), 1 + len(x.get("also") or []), game=x.get("game", ""))
    # one-time full re-translation with the token-protected glossary (old cached output had wrong names)
    redo = [x for x in items.values() if (x.get("tv") != 4 or rules.RESID.search(x["title"] + " " + (x.get("summary") or "")) or len(re.findall(r"\b[A-Za-z]{3,}\b", x["title"])) >= 4) and x.get("lang", "ko") != "ko" and x.get("title_orig")][:400]
    if redo:
        trc = state.setdefault("tr", {})
        for x in redo:
            trc.pop(x["title_orig"], None)
            if x.get("summary_orig"):
                trc.pop(x["summary_orig"], None)
        apply_translation(redo, trc)
        for x in redo:
            if not x.get("tr_pending"):
                x["tv"] = 4
                x["summary"] = rules.tidy(x.get("summary") or "")
        log("retranslated (glossary v3)", sum(1 for x in redo if x.get("tv") == 4), "of", len(redo))
    # LLM pass: re-translate stored titles/summaries with the quality translator (budget-limited, newest first)
    # the Gemini pass always gets its own few minutes, even when collecting ran long (job limit is 35 min)
    import time as _tm
    rules.TR_DEADLINE[0] = max(rules.TR_DEADLINE[0], min(_tm.time() + 8 * 60, rules.T0 + 29 * 60))
    if rules.llm_ready():
        trc = state.setdefault("tr", {})
        lq = sorted([x for x in items.values() if (x.get("tv") != 5 or rules.RESID.search(x["title"] + " " + (x.get("summary") or "")))
                     and x.get("lang", "ko") != "ko" and x.get("title_orig")],
                    key=lambda x: x["published"], reverse=True)[:400]
        by_l: dict = {}
        for x in lq:
            by_l.setdefault(x["lang"], []).append(x)
        n_ok = 0
        for sl, grp in by_l.items():
            texts = [x["title_orig"] for x in grp] + [x["summary_orig"] for x in grp if x.get("summary_orig")]
            fresh: dict = {}
            rules.translate(texts, sl, fresh, llm_only=True)
            for x in grp:
                if x["title_orig"] in fresh:
                    x["title"] = fresh[x["title_orig"]]
                    trc[x["title_orig"]] = x["title"]
                    if x.get("summary_orig") and x["summary_orig"] in fresh and not x.get("art"):
                        x["summary"] = rules.tidy(fresh[x["summary_orig"]])
                    x["tv"] = 5
                    n_ok += 1
        log("llm retranslated", n_ok, "of", len(lq), "| requests", rules.LLM["used"], "ok", rules.LLM["ok"], "|", rules.llm_report())
    # safety net: a title with Chinese / Japanese and no Korean is never shown untranslated (whatever lang the source claimed)
    trc0 = state.setdefault("tr", {})
    for x in items.values():
        t_ = x.get("title") or ""
        body_ = re.sub(r"^\s*\[[^\]]{0,40}\]\s*", "", t_)  # "[중국 사전예약 12.04] 我在异世界抽卡": the name part counts
        if body_ != t_ and rules.HANGUL.search(t_) and not rules.HANGUL.search(body_) and rules.RESID.search(body_):
            # Korean tag + foreign name: translate the name alone (the mixed text reads as Korean to the language check)
            ko_ = rules.translate([body_], "ja" if re.search(r"[\u3040-\u30ff]", body_) else "zh-CN", trc0, use_llm=False)[0]
            if ko_ and rules.HANGUL.search(ko_):
                x["title"] = t_[: len(t_) - len(body_)] + ko_
                if x.get("game") == body_:
                    x["game"] = ko_
            continue
        if not rules.HANGUL.search(body_) and rules.RESID.search(body_):
            x.setdefault("title_orig", t_)
            if x.get("lang", "ko") == "ko":
                x["lang"] = "ja" if re.search(r"[぀-ヿ]", x["title_orig"]) else "zh-CN"
            if trc0.get(x["title_orig"]) == x["title_orig"]:
                trc0.pop(x["title_orig"])  # a cached "translation" that is the original text
            x["tr_pending"] = True
        sm_ = x.get("summary") or ""
        if sm_ and not rules.HANGUL.search(sm_) and rules.RESID.search(sm_):
            x.setdefault("summary_orig", sm_)
            if x.get("lang", "ko") == "ko":
                x["lang"] = "ja" if re.search(r"[\u3040-\u30ff]", sm_) else "zh-CN"
            x.setdefault("title_orig", x.get("title") or "")
            x["tr_pending"] = True
    pending = sorted([x for x in items.values() if x.get("tr_pending")], key=lambda x: (not x.get("official"), x["published"]))[:150]
    if pending:
        apply_translation(pending, state.setdefault("tr", {}))
        log("retranslated", sum(1 for x in pending if not x.get("tr_pending")), "of", len(pending))
    ART0 = DATA / "a"
    ART0.mkdir(parents=True, exist_ok=True)
    import article as _art
    for it in kept:
        b = it.pop("_body", None)
        if b and (b["paras"] or b["imgs"]):
            paras = [p for p in b["paras"] if len(p) >= 6][:30]
            if it.get("lang", "ko") != "ko" and paras:
                paras = rules.translate(paras, it["lang"], state.setdefault("tr", {}), use_llm=body_llm(it))
            pts = _art.key_points(paras, it["title"])
            save_json(ART0 / f"{it['id']}.json", {"paras": paras, "imgs": b["imgs"], "points": pts, "orig_lang": "ko"})
            it["art"] = 1
            if pts:
                it["points"] = pts
                it["summary"] = rules.join_points(pts)
        it.pop("_off", None)
    for it in kept:
        it.pop("text", None)
        it.pop("_tt", None)
        for k in ("feed_url", "_ko", "_rank", "_cal", "gn", "_bili", "gq", "_ami", "_bh", "_ip"):
            it.pop(k, None)
        it["ai"] = client is not None
        it["sv"] = 4
        it["tv"] = 4
        items[it["id"]] = it
    # in-app reader: article body + images + key points (new items first, then backfill)
    import article
    ART = DATA / "a"
    ART.mkdir(parents=True, exist_ok=True)
    for x in items.values():  # reader files that still hold Chinese/Japanese text -> rebuild with the new translator
        if x.get("art") and not x.get("official") and not x.get("art_v"):
            try:
                b0 = json.loads((ART / f"{x['id']}.json").read_text())
                if sum(len(m.group(0)) for p_ in b0.get("paras", []) for m in rules.RESID.finditer(p_)) >= 6:
                    x["art"], x["art_try"] = 0, 0
            except Exception:  # noqa: BLE001
                pass
            x["art_v"] = 1
    cand = sorted([x for x in items.values() if not x.get("art") and (x.get("art_try") or 0) < 2 and x["src"] not in ("TapTap", "bilibili")
                   and "news.google.com" not in x["url"]], key=lambda x: x["published"], reverse=True)[:70]

    def get_html(x):
        try:
            r = HTTP.get(x["url"], timeout=12)
            return article.decode(r) if r.ok else ""
        except Exception:
            return ""
    with ThreadPoolExecutor(6) as ex:
        pages = list(ex.map(get_html, cand))
    tcache = state.setdefault("tr", {})
    made = 0
    for x, h in zip(cand, pages):
        x["art_try"] = (x.get("art_try") or 0) + 1
        if not h:
            continue
        try:
            b = article.build(h, x["url"], x.get("lang") or "ko", x["title"], tcache, use_llm=body_llm(x))
        except Exception as e:  # noqa: BLE001
            log("article fail", x["url"], e)
            b = None
        if not b:
            continue
        save_json(ART / f"{x['id']}.json", b)
        x["art"] = 1
        made += 1
        if b["imgs"] and (not x.get("image") or re.search(r"thumbnail|_s\.|-\d{2,3}x\d{2,3}\.|/s\d{2,3}/|150x|200x", x.get("image", ""))):
            x["image"] = b["imgs"][0]
        if b["points"]:
            x["points"] = b["points"]
            x["summary"] = rules.join_points(b["points"]) or x.get("summary", "")
    log("articles", made, "of", len(cand), "| llm", rules.llm_report())
    feed_names = {f[0] if isinstance(f, (tuple, list)) else f.get("name") for f in FEEDS} | {"TapTap", "bilibili", "ファミ通", "중국 판호", "아미아미", "굿스마일", "알터", "제일복권", "애니플렉스+", "코토부키야", "홀로라이브 공식샵", "니지산지 공식샵", "요스타 공식샵"}
    from games import CN_KO
    ALIAS_KO = {a.replace(" ", ""): g[0] for g in GAMES for a in g[1:]}
    for k in list(items):
        x = items[k]
        low = (x.get("title_orig") or "").lower() + " " + x["title"].lower()
        if (x["src"] not in feed_names and not rules.trusted_domain(x.get("domain", ""))) or any(b in low for b in rules.BLACK) \
                or re.search(rules.KIDS_RE, (x.get("title_orig") or "") + " " + x["title"], re.I) \
                or x.get("domain", "").endswith(rules.GUIDE_DOMAINS):
            items.pop(k)
            continue
        if x.get("src") in GENERAL_SHOPS | {"아미아미"} and x.get("cat") == "gds" and not _major_ip(x):
            items.pop(k)
            continue
        if x.get("cat") != "ani" and not x.get("goods") and re.search(EXCL_GAME_RX, (x.get("game") or "") + " " + x["title"] + " " + (x.get("src") or "")):
            items.pop(k)
            continue
        if re.search(EXCL_RX, (x.get("game") or "") + " " + x["title"] + " " + (x.get("title_orig") or "") + " " + (x.get("src") or ""), re.I) and not (x.get("cat") == "ani" and "하이큐" in x["title"] and not re.search("ALL|FLY", x["title"])):
            items.pop(k)  # games the user dropped
            continue
        if x.get("src") in SHOP_SRC and x.get("cat") == "gds":
            x["shop"] = True
            x.update(shop_upd.get(x["id"], {}))
        if x.get("src") == "그리프라인 공식샵" and "엔드필드" in x["title"]:
            x["game"] = "명일방주: 엔드필드"
        if x.get("cat") == "iss" and not re.search(rules.ISSUE_RE, x["title"], re.I):
            x["cat"] = "upd" if x.get("game") else "new"
        for f_ in ("summary", "text"):  # older new-game items: Chinese TapTap tags -> Korean
            if x.get(f_) and "태그:" in x[f_]:
                x[f_] = re.sub(r"태그: ([^\n·]*)", lambda m: "태그: " + rules.tag_ko([t.strip() for t in re.split(r",\s*", m[1])]), x[f_])
                x[f_] = re.sub(r"\s*·\s*태그: *$", "", x[f_]).strip()
        if (x.get("image") or "").startswith("http://"):
            x["image"] = "https://" + x["image"][7:]
        # the game named first in a press title wins (a new title beats a famous one cited as the devs' past work)
        if not x.get("official") and not x.get("shop") and x.get("cat") != "gds":
            g_ = rules.guess_game(x.get("title_orig") or x["title"]) or rules.guess_game(x["title"])
            if g_ and g_ != x.get("game"):
                x["game"] = g_
        if "collabo-cafe.com/zh-han" in x.get("url", ""):  # Google News hands out the Chinese AMP copy (no picture)
            x["url"] = re.sub(r"/zh-han[st]/", "/", x["url"]).replace("?amp=1", "")
            x.pop("img_try", None)
        for a_, b_ in (("음양师", "음양사"), ("사ザ비", "사자비"), ("도카~ン", "도카~앙"), ("库洛游戏", "쿠로게임즈"), ("MIRESI", "미래시"), ("플류", "후류")):
            x["title"] = x["title"].replace(a_, b_)
            if x.get("summary"):
                x["summary"] = x["summary"].replace(a_, b_)
        if x.get("summary"):
            x["summary"] = re.sub(r"[\u4e00-\u9fff]{2,6}", lambda m: rules.TAG_KO.get(m[0], m[0]), x["summary"])
        for f_ in ("title", "summary"):
            if x.get(f_):
                x[f_] = re.sub(r"\s*丨\s*", " | ", x[f_])
                x[f_] = x[f_].replace("・", "·")
                x[f_] = re.sub(r"【\s*】|「\s*」|\(\s*\)", "", x[f_]).strip()
        # no original-language text in titles: drop "(原文)" tails of ranking / calendar items
        if x.get("src") in ("TapTap", "bilibili"):
            x["importance"] = min(x.get("importance", 1), 2)
            if x.get("game"):
                x["game"] = re.sub(r"\s*[（(][^()（）]*[\u3040-\u30ff\u4e00-\u9fff][^()（）]*[)）]\s*$", "", x["game"])
                x["game"] = CN_KO.get(x["game"]) or x["game"]
            m_ = re.search(r"^(\[[^\]]+\]\s*)(.*?)\s*[（(]([^()（）]*[\u3040-\u30ff\u4e00-\u9fff][^()（）]*)[)）]\s*$", x["title"])
            if m_:
                zh_ = m_.group(3)
                ko_ = CN_KO.get(zh_) or ALIAS_KO.get(zh_.replace(" ", "")) or m_.group(2)
                x["title"] = m_.group(1) + ko_
            if x["title"].startswith("[") and "] " in x["title"]:
                x["game"] = x["title"].split("] ", 1)[1].strip()
            for zh_k, ko_v in TAPTAP_EVENT_KO.items():
                x["title"] = x["title"].replace(f"[중국 {zh_k} ", f"[중국 {ko_v} ")
        # goods: subculture only (games, anime, VTuber, Vocaloid, bishoujo figures) - not western comics / kids' toys / mecha model kits
        if x.get("goods") and not x.get("game"):
            gt = (x.get("title_orig") or "") + " " + x["title"]
            maker = x["src"] in SHOP_SRC  # figure makers / official shops: everything they sell is subculture unless blacklisted
            if re.search(rules.GOODS_NONSUB, gt, re.I) or (not maker and not re.search(rules.GOODS_SUB, gt, re.I)):
                items.pop(k)
                continue
        # renamed / dropped auto-tracked Chinese games
        if x.get("game") in state.get("cn_ko_fix", {}):
            nk = state["cn_ko_fix"][x["game"]]
            if not nk:
                items.pop(k)
                continue
            x["src"] = x["src"].replace(x["game"], nk)
            x["game"] = nk
        # CN official posts filed under a series' first game but naming the sequel (少女前线 -> 少女前线2) move to the sequel
        if x.get("official") and x.get("src", "").endswith("공식(중국)"):
            g2 = rules.guess_game(x.get("title_orig") or "")
            if g2 and g2 != x.get("game") and g2.startswith(x.get("game") or "\0"):
                x["src"] = x["src"].replace(x["game"], g2)
                x["game"] = g2
        # official notices: keep only the server the region policy picks
        if x.get("official"):
            import official as _of
            g, sname = x.get("game", ""), x.get("src", "")
            cn, jp = sname.endswith("공식(중국)"), sname.endswith("공식(일본)")
            if (g in _of.LEAD_JP and g in _of.JP_FETCH and not jp) or (g in _of.LEAD_CN and not cn) or (g in _of.KR_SAME and cn) \
                    or g in _of.OFF_SKIP or any(sname.startswith(s_ + " 공식") for s_ in _of.OFF_SKIP):
                items.pop(k)
                continue
        # mixed general feeds: re-check that a stored item is really subculture with the current rules
        if (x["src"] in MIXED_SRC or x["src"] in rules.NONGAME_SRC) and not x.get("official") and not rules.is_sub({"title": (x.get("title_orig") or x["title"]), "src": x["src"], "text": ""}) \
                and not rules.is_sub({"title": x["title"], "src": x["src"], "text": ""}):
            items.pop(k)
    from dedup import cluster
    before = len(items)
    # news keeps the newest 500; goods get their own 250 so a busy news day does not push them out
    _all = sorted(cluster(list(items.values())), key=lambda x: x["published"], reverse=True)
    # small / unrelated news (unknown anime, untracked games with one report, small events): held 2 days so other
    # outlets can join it (then it counts), never shown in the app
    _ak = rules._anime_keys(feed.get("anime", []))
    _m_old = iso(NOW - timedelta(days=2))
    # YouTube community posts that repeat an official notice of the same game: keep the notice only
    _yk = lambda x: (x.get("game"), re.sub(r"[^0-9a-z가-힣\u3040-\u30ff\u4e00-\u9fff]", "", (x.get("title") or "").lower())[:16])
    _off_keys = {_yk(x) for x in _all if x.get("official") and not str(x.get("src", "")).endswith("유튜브")}
    for x in _all:
        x["minor"] = rules.is_minor(x, _ak) or (str(x.get("src", "")).endswith("유튜브") and len(_yk(x)[1]) >= 8 and _yk(x) in _off_keys)
        for f_ in ("title", "summary", "title_orig", "summary_orig"):
            if x.get(f_):
                x[f_] = rules.fix_mojibake(x[f_])
        # schedule dates only for real subculture-game dates; other dates are kept aside (not shown in the calendar)
        if x.get("event_date") and not rules.sched_ok(x):
            x["event_date_x"] = x.pop("event_date")
        elif x.get("event_date_x") and not x.get("event_date") and rules.sched_ok(dict(x, event_date=x["event_date_x"])):
            x["event_date"] = x.pop("event_date_x")
    _all = [x for x in _all if not (x["minor"] and x["published"] < _m_old)]
    log("minor news hidden", sum(1 for x in _all if x["minor"]))
    # shop products: official game shops always stay (30-day window), general shops fill the rest
    _shop = [x for x in _all if x.get("shop")]
    _shop = [x for x in _shop if x.get("src") not in GENERAL_SHOPS | {"아미아미"}] + [x for x in _shop if x.get("src") in GENERAL_SHOPS | {"아미아미"}][:350]
    # official notices get their own room (10 days) so busy news days don't push them out
    _off = [x for x in _all if x.get("official") and not x.get("shop") and x.get("cat") != "gds"
            and x["published"] >= iso(NOW - timedelta(days=10))][:300]
    _offid = {x["id"] for x in _off}
    items_list = sorted([x for x in _all if x.get("cat") != "gds" and not x.get("shop") and x["id"] not in _offid][:500] + _off
                        + [x for x in _all if x.get("cat") == "gds" and not x.get("shop")][:150] + _shop,
                        key=lambda x: x["published"], reverse=True)
    log("dedup", before, "->", len(items_list))
    keep_ids = {x["id"] for x in items_list}
    arc_ids = write_archive([x for x in aged + [x for x in _all if x["id"] not in keep_ids] if not x.get("minor")], keep_ids)
    for p in (DATA / "a").glob("*.json"):
        if p.stem not in keep_ids and p.stem not in arc_ids:
            p.unlink()

    # TapTap chart (subculture games in the reserve ranking) with cached Korean names from news items
    zh_titles = [g["title"] for g in tap]
    names = dict(zip(zh_titles, rules.translate(zh_titles, "zh-CN", tcache)))
    charts = []
    for g in sorted([g for g in tap if "reserve" in g["ranks"] and not re.search(EXCL_RX, g["title"] + names.get(g["title"], ""))], key=lambda g: g["ranks"]["reserve"])[:15]:
        charts.append({"title": g["title"], "title_ko": names.get(g["title"], ""), "rank": g["ranks"]["reserve"],
                       "reserve": g["reserve"], "icon": g["icon"], "banner": g["banner"], "url": g["url"], "tags": g["tags"]})

    briefing = feed.get("briefing", [])
    if kept or not briefing:
        recent = [x for x in items_list if x["published"] >= iso(NOW - timedelta(hours=24))] or items_list[:20]
        briefing = make_briefing(client, recent)
    state["briefing"] = briefing

    # anime / manga new releases (regenerated every run; titles translated with cache)
    try:
        ani_rows = anime.collect()
    except Exception as ex:
        log("anime fail", type(ex).__name__, str(ex)[:160])
        ani_rows = []
    if ani_rows:
        ko = rules.translate([a["title"] for a in ani_rows], "ja", state.setdefault("tr", {}))
        for a, k in zip(ani_rows, ko):
            a["title_ko"] = k if k != a["title"] else ""
    else:
        ani_rows = feed.get("anime", [])

    # rankings (regenerated every run)
    ranks = {}
    try:
        tr = state.setdefault("tr", {})
        orc = rankings.oricon_comics()
        # merge special/limited editions into the regular volume and re-rank
        mg, order = {}, []
        for r_ in orc:
            base = re.sub(r"^(.*?\s\d+)\s.*(付き|版).*$", r"\1", r_["title"])
            base = re.sub(r"\s*(特装版|限定版|同梱版|特別版|豪華版|通常版)$", "", base).strip()
            if base in mg:
                mg[base].setdefault("editions", 1)
                mg[base]["editions"] += 1
                continue
            r_["title"] = base
            mg[base] = r_
            order.append(base)
        orc = [mg[b] for b in order]
        for i_, r_ in enumerate(orc):
            r_["rank"] = i_ + 1
        for r_, k in zip(orc, rules.translate([x["title"] for x in orc], "ja", tr)):
            r_["title_ko"] = k if k != r_["title"] else ""
        sea = rankings.anilist_season()
        try:
            fm = rankings.filmarks_trend()
            if len(fm) >= 10:
                sea["season"] = fm
                sea["season_name"] = "Filmarks 일본 화제작"
        except Exception as ex:  # noqa: BLE001
            log("filmarks fail", ex)
        for lst in (sea["season"], sea["week"]):
            for r_, k in zip(lst, rules.translate([x["title"] for x in lst], "ja", tr)):
                r_["title_ko"] = k if k != r_["title"] else ""
        for r_, k in zip(bili, rules.translate([x["title"] for x in bili], "zh-CN", tr)):
            r_["title_ko"] = k if k != r_["title"] else ""
        ranks = {"manga_oricon": orc, "anime_season": sea["season"], "anime_week": sea["week"], "season_name": sea.get("season_name", ""),
                 "bili_reserve": [b for b in bili if b["sub"]][:30]}
    except Exception as ex:
        log("rankings fail", type(ex).__name__, ex)
    ranks = ranks or feed.get("ranks", {})

    # generic card images (site logo / shared OGP / favicon / "no image"): use the article's own first picture instead, else none
    GENERIC_IMG = re.compile(r"favicon|ogtag\.png|noimage|no_image|/ogp\.(jpg|png)$|app-banner|assets/images/ogp|_ogp_?\d*\.(png|jpg)$|default[-_]?(og|share)", re.I)
    img_n = collections.Counter(x.get("image") for x in items_list if x.get("image") and not x.get("shop"))
    # pictures that sit in many article pages are site banners, not the article's own picture
    art_imgs = {}
    for x in items_list:
        if not x.get("shop") and x.get("art"):
            try:
                a_ = load_json(DATA / "a" / f"{x['id']}.json", {})
                art_imgs[x["id"]] = a_.get("imgs") or []
                if not x.get("summary") and a_.get("paras"):  # no feed summary -> first lines of the article body
                    x["summary"] = rules.summarize(" ".join(a_["paras"][:3]), x["title"], 150)
            except Exception:  # noqa: BLE001
                pass
    art_n = collections.Counter(i for v in art_imgs.values() for i in set(v))
    for x in items_list:
        u = x.get("image") or ""
        if not u or not (GENERIC_IMG.search(u) or (img_n[u] >= 3 and not x.get("shop"))):
            continue
        x["image"] = next((i for i in art_imgs.get(x["id"], []) if i and not GENERIC_IMG.search(i) and img_n.get(i, 0) < 3 and art_n[i] < 3), "")
    # official notices (Naver Lounge etc.) start with the same header banner ("공지사항.gif", "<game>.png", "_800x236")
    # under a new URL each time: spot it by file name repeated within the same source and take the post's own picture
    from urllib.parse import unquote as _uq
    fname = lambda u: _uq(u.split("?")[0].rsplit("/", 1)[-1]).lower()
    by_src: dict = collections.defaultdict(collections.Counter)
    for x in items_list:
        if x.get("official") and not x.get("shop"):
            for i in set([x.get("image") or ""] + art_imgs.get(x["id"], [])):
                if i:
                    by_src[x["src"]][fname(i)] += 1
    BANNER_RX = re.compile(r"_\d{3,4}x\d{2,3}\.|^(공지|공지사항|이벤트|업데이트|점검|notice|event|banner|header|title)[\w-]{0,6}\.(gif|png|jpe?g)$", re.I)
    for x in items_list:
        if not x.get("official") or x.get("shop") or not x.get("image") or "taptap" in (x.get("domain") or ""):
            continue
        cnt = by_src[x["src"]]
        is_ban = lambda i: (cnt[fname(i)] >= 2 and not re.search(r"\d{4}x\d{3,4}", fname(i))) or bool(BANNER_RX.search(fname(i)))
        if is_ban(x["image"]):
            x["image"] = next((i for i in art_imgs.get(x["id"], []) if i and not is_ban(i) and not GENERIC_IMG.search(i)), "")
    # anime news without a picture (natalie / Crunchyroll pages refuse bots): the show's poster when the title names it
    ani_keys = []
    for r_ in ani_rows or []:
        im = r_.get("cover") or r_.get("image")
        for t_ in (r_.get("title"), r_.get("title_ko"), r_.get("title_en")):
            t_ = re.sub(r"\s+", "", t_ or "")
            if im and len(t_) >= 4:
                ani_keys.append((t_.lower(), im))
    n_ap = 0
    for x in items_list:
        if x.get("image") or x.get("shop"):
            continue
        hay = re.sub(r"\s+", "", (x.get("title") or "") + (x.get("title_orig") or "")).lower()
        hit = next((im for k_, im in ani_keys if k_ in hay), None)
        if hit:
            x["image"] = hit
            n_ap += 1
    log("anime posters", n_ap)
    covers = {}
    try:
        import official as _ofc
        cov = dict(state.get("tt_cover") or {})
        cov.update(_ofc.steam_covers())
        cov.update(_ofc.lounge_covers(state.setdefault("covers", {})))  # Naver Lounge art wins (Korean service)
        covers = {g: {"image": u, "url": ""} for g, u in cov.items() if u}
    except Exception as ex:  # noqa: BLE001
        log("covers fail", type(ex).__name__, ex)
    try:  # big offline events with dates (comicw.net calendar + fixed international shows)
        import official as _ofe
        events_cal = _ofe.event_calendar(rules.mentions_game) or feed.get("events", [])
        log("event calendar", len(events_cal))
    except Exception as ex:  # noqa: BLE001
        events_cal = feed.get("events", [])
        log("event calendar fail", type(ex).__name__, ex)
    icons = {}
    try:  # official App Store icons of the games in the feed
        import games as _gm
        alias = {}
        for row in _gm.GAMES + _gm.DEV_GAMES:
            alias.setdefault(row[0], []).extend(row[1:])
        for cn_, ko_ in _gm.CN_KO.items():
            alias.setdefault(ko_, []).append(cn_)
        names = {x["game"] for x in items_list if x.get("game") and not x["game"].startswith("[") and x["game"] not in rules.ANIME_NAMES
                 and x["game"] not in rules.VT_NAMES}
        icons = {g: {"image": u} for g, u in _ofc.app_icons({g: alias.get(g, []) for g in names}, state.setdefault("icons", {}), budget=50).items()}
        log("app icons", len(icons), "/", len(names))
    except Exception as ex:  # noqa: BLE001
        log("icons fail", type(ex).__name__, ex)
    try:
        make_thumbs(items_list + list(covers.values()) + list(icons.values()), state)
    except Exception as ex:  # never let pictures break the run
        log("thumbs fail", type(ex).__name__, ex)
    covers = {g: {k: v for k, v in c.items() if k in ("image", "th")} for g, c in covers.items()}
    icons = {g: {k: v for k, v in c.items() if k in ("image", "th")} for g, c in icons.items()}
    out = {"updated_at": iso(NOW), "new_count": len(kept), "briefing": briefing, "items": items_list,
           "fx": fx_rates(feed.get("fx")), "videos": videos or feed.get("videos", []), "charts": charts or feed.get("charts", []), "anime": ani_rows, "ranks": ranks,
           "anime_ips": sorted({g[0] for g in rules.ANIME_IPS}), "upcoming": upcoming or feed.get("upcoming", []), "covers": covers, "icons": icons, "events": events_cal,
           "health": {"stale": state.get("stale", [])}}
    save_json(DATA / "feed.json", out)
    # app.json: what the app reads (compact, collector-only fields and empty values dropped) -> much faster first load
    DROP = {"img_try", "summary_orig", "ai", "lang", "tr_pending", "maker", "cbt_period", "cbt_platform", "sv", "tv", "note", "art_try", "og_tried", "art_v", "dlabel", "kind"}
    # key points of items with a reader page live in data/a/<id>.json (the reader loads them there)
    lite = dict(out, items=[{k: v for k, v in x.items() if k not in DROP and v not in (None, "", False, [], {}) and not (k == "points" and x.get("art"))}
                            for x in items_list if not x.get("minor")])
    (DATA / "app.json").write_text(json.dumps(lite, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    log("discovered games", discover_games(items_list, state))

    # prune state
    old = iso(NOW - timedelta(days=21))
    state["seen"] = {k: v for k, v in seen.items() if v >= old}
    tr = state.get("tr", {})
    if len(tr) > 8000:  # translation cache: keep the newest entries (dict keeps insertion order)
        state["tr"] = dict(list(tr.items())[-8000:])

    # 6) push
    notify(state, kept, len(kept))
    save_json(STATE_FILE, state)
    log("done. items:", len(items_list), "videos:", len(out["videos"]), "charts:", len(charts))


def test_push():
    sub = load_subscription()
    if not sub:
        raise SystemExit("no subscription or VAPID_PRIVATE_KEY")
    send_push(sub, "OTAKU NEWS 알림 연결 완료", "이제 중요한 소식이 생기면 알려드릴게요")


if __name__ == "__main__":
    test_push() if "--test-push" in sys.argv else main()
