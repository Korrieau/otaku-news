"""Collect subculture news, summarize with Claude Haiku, write docs/data/feed.json, send push.

Run: python collector/collect.py            (needs ANTHROPIC_API_KEY for summaries)
     python collector/collect.py --no-ai    (keeps everything, no translation; for testing)
"""
from __future__ import annotations

import base64
import hashlib
import html
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Literal
from urllib.parse import urljoin

import feedparser
import requests
from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).parent))
from sources import FAMITSU, FEEDS, TAPTAP_LISTS, TAPTAP_TAGS, YOUTUBE  # noqa: E402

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
MAX_NEW_PER_RUN = 260
KEEP_DAYS = 10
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
    try:
        r = HTTP.get(src["url"], timeout=20)
        r.raise_for_status()
        fp = feedparser.parse(r.content)
    except Exception as ex:
        log("feed fail", src["name"], src["url"], type(ex).__name__)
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
            "domain": src["domain"], "region": src["region"], "kind": src.get("kind", "news"),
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
        for start in range(0, 60, 10):  # API allows at most 10 per page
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
            t = e.get("published_parsed")
            pub = datetime(*t[:6], tzinfo=timezone.utc) if t else NOW
            if pub < cutoff:
                continue
            out.append({"id": vid, "title": title, "ch": ch["name"], "published": iso(pub),
                        "thumb": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"})
            if len(out) >= 2:
                break
        return out

    with ThreadPoolExecutor(8) as ex:
        for r in ex.map(one, YOUTUBE):
            vids.extend(r)
    vids.sort(key=lambda v: v["published"], reverse=True)
    log("youtube ok", len(vids))
    return vids[:100]


def og_image(url: str) -> str:
    try:
        r = HTTP.get(url, timeout=10)
        h = r.text[:300000]
    except Exception:
        return ""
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


def heuristic(batch: list[dict]) -> list[ItemOut]:
    out = []
    for n, it in enumerate(batch):
        t = it["title"]
        cat = "new" if re.search(r"신작|사전|예약|출시|CBT|테스트|新作|事前|リリース|beta|launch", t, re.I) else \
              "ani" if re.search(r"애니|アニメ|VTuber|버튜버|ホロライブ|anime", t, re.I) else \
              "evt" if re.search(r"콜라보|コラボ|굿즈|グッズ|행사|イベント", t) else "upd"
        out.append(ItemOut(i=n, keep=True, cat=cat, importance=1, title_ko=t, summary_ko=it["text"][:120],
                           points=[], game="", event_date="", event_label="", cbt="테스트" in t or "CBT" in t,
                           cbt_period="", cbt_platform=""))
    return out


BRIEF_SYSTEM = "너는 서브컬쳐 게임 소식 편집자다. 주어진 오늘의 주요 소식에서 가장 중요한 3개를 골라 각 한 줄(35자 이내) 한국어 요약으로 답한다. 줄마다 '- '로 시작한다. 다른 말은 하지 않는다."


def make_briefing(client, items: list[dict]) -> list[str]:
    top = sorted(items, key=lambda x: (x.get("importance", 0), x["published"]), reverse=True)[:12]
    if not top:
        return []
    if client is None:
        return [x["title"][:40] for x in top[:3]]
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

def main():
    state = load_json(STATE_FILE, {})
    seen: dict = state.setdefault("seen", {})
    feed = load_json(DATA / "feed.json", {"items": [], "videos": [], "charts": [], "briefing": []})
    first_run = not seen
    window = timedelta(hours=30 if first_run else 72)

    # 1) gather
    raw: list[dict] = []
    with ThreadPoolExecutor(8) as ex:
        for r in ex.map(fetch_feed, FEEDS):
            raw.extend(r)
    raw.extend(fetch_famitsu())
    tap = fetch_taptap()
    videos = fetch_youtube()

    # TapTap games become news items the first time they enter a ranking
    tt_seen: dict = state.setdefault("taptap_seen", {})
    for g in tap:
        key = str(g["app_id"])
        if key in tt_seen:
            continue
        lists = ", ".join({"reserve": "예약 순위", "new": "신작 순위", "hot": "인기 순위"}[k] + f" {v}위" for k, v in g["ranks"].items())
        raw.append({"id": hid(g["url"]), "url": g["url"], "title": f"TapTap {lists} 진입: {g['title']}",
                    "text": f"{g['rec']} 태그: {', '.join(g['tags'])}. 예약자 {g['reserve']:,}명.",
                    "image": g["banner"] or g["icon"], "published": iso(NOW), "src": "TapTap",
                    "domain": "taptap.cn", "region": "CN", "kind": "news", "_tt": key})

    # 2) new items only
    by_id = {}
    for it in raw:
        if it["id"] in seen or it["id"] in by_id:
            continue
        if parse_iso(it["published"]) < NOW - window:
            continue
        by_id[it["id"]] = it
    new = sorted(by_id.values(), key=lambda x: x["published"], reverse=True)[:MAX_NEW_PER_RUN]
    log("new candidates", len(new))

    # 3) AI judge + translate
    client = None
    if not NO_AI:
        import anthropic
        client = anthropic.Anthropic()
    today = datetime.now(KST).strftime("%Y-%m-%d")
    kept: list[dict] = []
    done_ids: list[str] = []
    for s in range(0, len(new), 30):
        batch = new[s:s + 30]
        res = heuristic(batch) if client is None else ai_batch(client, batch, today)
        if res is None:
            continue  # not marked seen -> retried next run
        for r in res:
            if not 0 <= r.i < len(batch):
                continue
            it = batch[r.i]
            done_ids.append(it["id"])
            if not r.keep:
                continue
            it.update({"cat": r.cat, "importance": max(0, min(3, r.importance)), "title": r.title_ko or it["title"],
                       "summary": r.summary_ko, "points": r.points[:3], "game": r.game,
                       "event_date": r.event_date if re.fullmatch(r"\d{4}-\d{2}-\d{2}", r.event_date or "") else "",
                       "event_label": r.event_label, "cbt": r.cbt, "cbt_period": r.cbt_period, "cbt_platform": r.cbt_platform})
            kept.append(it)
        # mark all items in the answered batch as seen (even ones the model skipped)
        for it in batch:
            done_ids.append(it["id"])
    if client is not None:  # without AI, keep items re-processable once the API key is added
        for i in set(done_ids):
            seen[i] = iso(NOW)
    for it in new:
        if it.get("_tt") and it["id"] in seen:
            tt_seen[it["_tt"]] = iso(NOW)
    log("kept", len(kept))

    # 4) images + source icons
    need = [it for it in kept if not it.get("image")]
    with ThreadPoolExecutor(8) as ex:
        for it, img in zip(need, ex.map(lambda x: og_image(x["url"]), need)):
            it["image"] = img
    for d in {it["domain"] for it in kept} | {"taptap.cn", "youtube.com"}:
        ensure_icon(d)

    # 5) merge + prune
    cutoff = iso(NOW - timedelta(days=KEEP_DAYS))
    # once AI is on, drop items that were stored without AI (raw titles)
    items = {x["id"]: x for x in feed.get("items", []) if x["published"] >= cutoff and (client is None or x.get("ai"))}
    for it in kept:
        it.pop("text", None)
        it.pop("_tt", None)
        it["ai"] = client is not None
        items[it["id"]] = it
    items_list = sorted(items.values(), key=lambda x: x["published"], reverse=True)[:500]

    # TapTap chart (subculture games in the reserve ranking) with cached Korean names from news items
    names = {x["url"]: x.get("game") or "" for x in items_list if x["src"] == "TapTap"}
    charts = []
    for g in sorted([g for g in tap if "reserve" in g["ranks"]], key=lambda g: g["ranks"]["reserve"])[:15]:
        charts.append({"title": g["title"], "title_ko": names.get(g["url"], ""), "rank": g["ranks"]["reserve"],
                       "reserve": g["reserve"], "icon": g["icon"], "banner": g["banner"], "url": g["url"], "tags": g["tags"]})

    briefing = feed.get("briefing", [])
    if kept or not briefing:
        recent = [x for x in items_list if x["published"] >= iso(NOW - timedelta(hours=24))] or items_list[:20]
        briefing = make_briefing(client, recent)
    state["briefing"] = briefing

    out = {"updated_at": iso(NOW), "new_count": len(kept), "briefing": briefing, "items": items_list,
           "videos": videos or feed.get("videos", []), "charts": charts or feed.get("charts", [])}
    save_json(DATA / "feed.json", out)

    # prune state
    old = iso(NOW - timedelta(days=21))
    state["seen"] = {k: v for k, v in seen.items() if v >= old}

    # 6) push
    notify(state, kept, len(kept))
    save_json(STATE_FILE, state)
    log("done. items:", len(items_list), "videos:", len(out["videos"]), "charts:", len(charts))


def test_push():
    sub = load_subscription()
    if not sub:
        raise SystemExit("no subscription or VAPID_PRIVATE_KEY")
    send_push(sub, "오타쿠news 알림 연결 완료", "이제 중요한 소식이 생기면 알려드릴게요")


if __name__ == "__main__":
    test_push() if "--test-push" in sys.argv else main()
