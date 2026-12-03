"""China game licence (版号) lists from NPPA: which tracked / anime-style games got approved this month."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

BASE = "https://www.nppa.gov.cn/bsfw/jggs/yxspjg/"
LISTS = [("gcwlyxspxx/", "국산"), ("jkwlyxspxx/", "외자")]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
SUB_TAGS = {"二次元", "美少女", "动漫", "日系", "国漫", "养成"}


def _norm(s: str) -> str:
    return re.sub(r"[\s：:·・\-—_（）()《》「」！!]", "", s or "").lower()


def latest(n_months: int = 1) -> list[dict]:
    """Rows of the newest monthly lists: name, publisher, operator, date, kind, url."""
    out = []
    for path, kind in LISTS:
        try:
            idx = requests.get(BASE + path, headers=UA, timeout=20)
            idx.encoding = "utf-8"
            links = re.findall(r'href="\./(\d{6}/t\d+_\d+\.html)"[^>]*>\s*([^<]{4,60}?)\s*<', idx.text)[:n_months]
        except Exception as ex:  # noqa: BLE001
            print("banhao index fail", kind, type(ex).__name__)
            continue
        for rel, title in links:
            url = BASE + path + rel
            try:
                r = requests.get(url, headers=UA, timeout=20)
                r.encoding = "utf-8"
                rows = BeautifulSoup(r.text, "lxml").select("table tr")
            except Exception as ex:  # noqa: BLE001
                print("banhao page fail", kind, type(ex).__name__)
                continue
            for tr in rows[1:]:
                c = [td.get_text(strip=True) for td in tr.find_all("td")]
                if len(c) < 6 or not c[1]:
                    continue
                m = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", c[-1])
                out.append({"name": c[1], "publisher": c[2] if kind == "국산" else c[3], "operator": c[3] if kind == "국산" else c[2],
                            "date": f"{m[1]}-{int(m[2]):02d}-{int(m[3]):02d}" if m else "", "kind": kind, "url": url, "list": title})
    return out


def is_anime_game(name: str, xua: str, cache: dict, tt_get) -> bool:
    """TapTap tag check, cached per name (the lists are monthly, so a name is looked up once)."""
    if name in cache:
        return cache[name]
    ok = False
    try:
        lst = tt_get("search/v2/app", xua, kw=name, limit=3).get("list") or []
        for x in lst:
            a = x.get("app") or {}
            if _norm(a.get("title", "")).startswith(_norm(name)):
                tags = {t.get("value") for t in a.get("tags", []) if isinstance(t, dict)}
                ok = bool(tags & SUB_TAGS)
                break
    except Exception:  # noqa: BLE001
        return False
    cache[name] = ok
    return ok


def items(rows: list[dict], known: dict, anime: set) -> list[dict]:
    """known: normalised Chinese alias -> Korean name. anime: names judged anime-style by TapTap.
    One item per tracked game, plus one monthly summary item."""
    out, picked = [], {}
    for r in rows:
        ko = known.get(_norm(r["name"]))
        if ko or r["name"] in anime:
            picked.setdefault((r["list"], r["kind"], r["url"], r["date"]), []).append((r, ko))
    for (lst, kind, url, date), games in picked.items():
        pub = datetime.strptime(date, "%Y-%m-%d").replace(hour=10, tzinfo=timezone.utc) if date else datetime.now(timezone.utc)
        ym = re.search(r"(\d{4})年(\d{1,2})月", lst)
        month = f"{int(ym[2])}월" if ym else ""
        for r, ko in games:
            if not ko:
                continue
            u = f"{url}#{_norm(r['name'])}"
            out.append({"id": hashlib.sha1(u.encode()).hexdigest()[:12], "url": url, "title": f"[{ko}] 중국 판호 발급 ({month} {kind} 게임)",
                        "text": f"{ko}({r['name']})가 중국 국가신문출판서의 {month} {kind} 게임 판호를 받았습니다. 퍼블리셔 {r['publisher']}, 운영사 {r['operator']}.",
                        "image": "", "published": pub.strftime("%Y-%m-%dT%H:%M:%SZ"), "src": "중국 판호", "domain": "nppa.gov.cn",
                        "region": "CN", "kind": "news", "_ko": True, "_bh": ko})
        names = [ko or r["name"] for r, ko in games]
        u = f"{url}#summary"
        out.append({"id": hashlib.sha1(u.encode()).hexdigest()[:12], "url": url,
                    "title": f"{month} 중국 {kind} 게임 판호: 서브컬쳐 {len(names)}종",
                    "text": "판호를 받은 서브컬쳐 게임: " + ", ".join(names[:30]) + ".",
                    "image": "", "published": pub.strftime("%Y-%m-%dT%H:%M:%SZ"), "src": "중국 판호", "domain": "nppa.gov.cn",
                    "region": "CN", "kind": "news", "_ko": True, "_bh": "판호"})
    return out
