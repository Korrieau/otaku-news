"""Official game notices (Korean official sites). Used as the primary source of the UPDATE tab.

Each item carries its own body (paras + imgs), so the in-app reader needs no page scrape.
"""
from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
from datetime import datetime, timedelta, timezone

import requests
from bs4 import BeautifulSoup

API = "https://sg-public-api-static.hoyoverse.com/content_v2_user/app/{app}/getContentList?iPageSize={n}&iPage=1&sLangKey=ko-kr&iChanId={chan}{extra}"
HOYO_GAMES = [("원신",), ("붕괴: 스타레일",), ("젠레스 존 제로",)]
HOYO = [
    {"game": "원신", "app": "a1b1f9d3315447cc", "chan": 395, "extra": "&iAppId=32", "url": "https://genshin.hoyoverse.com/ko/news/detail/{id}"},
    {"game": "붕괴: 스타레일", "app": "113fe6d3b4514cdd", "chan": 248, "extra": "", "url": "https://hsr.hoyoverse.com/ko-kr/news/{id}"},
    {"game": "젠레스 존 제로", "app": "3e9196a4b9274bd7", "chan": 288, "extra": "", "url": "https://zenless.hoyoverse.com/ko-kr/news/{id}"},
]
KEEP = re.compile(r"버전|업데이트|특별 방송|이벤트|PV|캐릭터|뽑기|기원|신규|예고|스킨|코스튬|콜라보|애니메이션|스토리|오픈|추가|시즌|주년|라이브|방송")
DROP = re.compile(r"확률|월페이퍼|달력|주의사항|설명서|이용약관|개인정보|점검 보상|운영 정책")
CN_TZ = timezone(timedelta(hours=8))


EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200d]")


def clean_title(t: str) -> str:
    import html as _h
    t = EMOJI.sub("", _h.unescape(t or ""))
    tags = []
    while True:  # leading [공지][점검 완료] tags: drop status words, keep meaningful ones ("개발자 노트")
        m = re.match(r"\s*[\[【(]([^\]】)]{0,16})[\]】)]\s*", t)
        if not m:
            break
        tg = m.group(1).strip()
        if tg and not re.fullmatch(r"(점검 ?)?완료|종료|필독|중요|공지(사항)?|NEW|N|수정|안내|재공지|알림|공식", tg, re.I) and tg not in tags:
            tags.append(tg)
        t = t[m.end():]
    if tags and not any(tg in t for tg in tags):
        t = " · ".join(tags[-1:]) + " | " + t
    t = re.sub(r"\s*\((완료|종료|수정|추가|재공지)[^)]*\)\s*$", "", t)
    return re.sub(r"\s+", " ", t).strip(" |·-")


def _body(html: str) -> tuple[list[str], list[str]]:
    soup = BeautifulSoup(html or "", "lxml")
    imgs = [i.get("src") for i in soup.find_all("img") if (i.get("src") or "").startswith("http")][:8]
    paras = []
    for p in soup.find_all(["p", "li", "h2", "h3"]):
        t = re.sub(r"\s+", " ", p.get_text(" ", strip=True)).strip()
        if len(t) >= 8 and t not in paras:
            paras.append(t)
    return paras[:30], imgs


def hoyo(n: int = 12) -> list[dict]:
    out = []
    for g in HOYO:
        try:
            r = requests.get(API.format(n=n, **g), timeout=15)
            rows = r.json()["data"]["list"]
        except Exception as ex:  # noqa: BLE001
            print("official fail", g["game"], type(ex).__name__)
            continue
        for x in rows:
            title = clean_title(x.get("sTitle") or "")
            if not title or DROP.search(title) or not KEEP.search(title):
                continue
            try:
                pub = datetime.strptime(x["dtStartTime"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=CN_TZ).astimezone(timezone.utc)
            except Exception:  # noqa: BLE001
                continue
            paras, imgs = _body(x.get("sContent", ""))
            try:
                import json
                ext = json.loads(x.get("sExt") or "{}")
                banner = next((b["url"] for k, v in ext.items() if isinstance(v, list) for b in v if isinstance(b, dict) and b.get("url", "").startswith("http")), "")
            except Exception:  # noqa: BLE001
                banner = ""
            url = g["url"].format(id=x["iInfoId"])
            out.append({"id": hashlib.sha1(url.encode()).hexdigest()[:12], "url": url,
                        "title": title if g["game"] in title else f"[{g['game']}] {title}", "text": " ".join(paras[:6]),
                        "image": banner or (imgs[0] if imgs else ""), "published": pub.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "src": f"{g['game']} 공식", "domain": "hoyoverse.com", "region": "KR", "kind": "news", "_ko": True,
                        "_off": g["game"], "_body": {"paras": paras, "imgs": imgs}})
    return out


# ---------------------------------------------------------------- Naver Game Lounge (KR official boards)
# Region policy: a game that launches worldwide at the same time -> Korean notices only.
# A game whose main server runs ahead of the KR/global one ("미래시") -> only the leading server's notices.
LOUNGES = [  # official Naver Lounges whose notice boards are readable without login (scanned 2026-12)
    ("승리의 여신: 니케", "NIKKE"), ("트릭컬 리바이브", "Trickcal"), ("명조", "WutheringWaves"), ("브라운더스트2", "BrownDust2"),
    ("스텔라 소라", "StellaSora"), ("아난타", "Ananta"),
    ("스트리노바", "Strinova"),
    ("명일방주: 엔드필드", "Arknights_Endfield"), ("이환", "NTE"), ("이터널 리턴", "Eternal_Return"), ("프로젝트 세카이", "pjsekai"), ("붕괴: 스타레일", "Honkai_Impact_Star_Rail"), ("젠레스 존 제로", "ZZZ"),
    ("섀도우버스", "Shadowverse_Worlds_Beyond"),
    ("헤븐 번즈 레드", "HeavenBurnsRed"), ("앙상블 스타즈", "Ensemble_Stars"), 
    ("러브 앤 딥스페이스", "lovedeepspace"), ("엑스아스트리스", "Ex_Astris"),
    ("약사의 혼잣말", "The_Apothecary_Diaries_Palace_Chronicles"), 
    ("세븐나이츠 리버스", "sena_rebirth"), ("주술회전 팬텀 퍼레이드", "jjkphanparakr"),
    ("아이돌리 프라이드", "IDOLY_PRIDE"), ("건담", "SD_Gundam_G_Generation_ETERNAL"),
    ("체이싱 칼레이도라이더", "Chasing_KaleidoRIDER"),
]
# Members-only lounges (notice boards need login, not readable): 듀엣 나이트 어비스, 실버 앤 블러드, 소녀전선 시리즈,
# 뉴럴 클라우드, 에테르 게이저, 실버 팰리스, 랑그릿사, 붕괴: 넥서스 아니마. Fan-run lounges (no notices): 림버스, 가디언 테일즈 등.
STOVE = [("에픽세븐", "epicseven", [995, 997, 1000]),  # Smilegate STOVE boards: notice / update / event
         ("카오스 제로 나이트메어", "chaoszeronightmare", [139250, 142486, 139252, 142395, 139251])]  # + dev notes, news
# Games whose official notices are not tracked (user decision 2026-12): no TapTap / lounge / store fetch, stored notices dropped.
OFF_SKIP = {"음양사", "종말의 잔불", "엘소드", "그랑사가", "성도천성", "야막지하", "영혼조석: 식월", "교향 시공", "모리멘스", "미기",
            "오육칠: 암영교봉", "군성만카", "카오스 몽경"}
# Main server ahead of KR: China (TapTap official posts) / Japan (JP official sites).
LEAD_CN = {"명일방주", "페르소나5: 더 팬텀 X", "에테르 게이저", "퍼니싱: 그레이 레이븐", "벽람항로", "리버스: 1999", "애쉬 에코즈",
           "소녀전선", "소녀전선2: 망명", "뉴럴 클라우드", "무기미도", "붕괴3rd", "레조넌스 솔스티스"}
JP_FETCH = {"블루 아카이브", "페이트 그랜드 오더", "뱅드림", "우마무스메"}  # games with a JP-site fetcher below
LEAD_JP = {"블루 아카이브", "페이트 그랜드 오더", "뱅드림", "우마무스메", "그랑블루 판타지", "프린세스 커넥트",
           "앙상블 스타즈", "도검난무", "학원 아이돌마스터", "헤븐 번즈 레드", "타이마닌"}
# Served in Korea at the same time as elsewhere (or KR-made): never take their CN notices.
KR_SAME = {"듀엣 나이트 어비스", "모리멘스", "아난타", "스트리노바", "에픽세븐", "작혼", "러브 앤 딥스페이스", "인피니티 니키", "림버스 컴퍼니", "가디언 테일즈", "블루 프로토콜: 스타 레조넌스",
           "스워드 오브 콘발라리아", "카오스 제로 나이트메어", "실버 앤 블러드", "백야극광"}
LBOARD_OK = re.compile(r"공지|업데이트|점검|패치|개발자|인게임|이벤트 공지|인게임 이벤트|진행 이벤트|주요정보|GM|개발 비하인드|통신|공식 방송|공식 ?정보|최신 ?정보|핫픽스|개발일지|소식지|게임 이벤트|진행 ?(중 ?|중인 )?이벤트|^\W*이벤트\s*$|행사 ?정보|미디어 소식|FES")
LBOARD_NO = re.compile(r"라운지|결과|당첨|이슈|제재|쿠폰|찾기|건의|자유|공략|TIP|질문|뉴스|버그|FAQ|갤러리|가입|상점|SHOP|리뷰|오리지널|커뮤니티 이벤트")
LAPI = "https://comm-api.game.naver.com/nng_main/v1"
KST_TZ = timezone(timedelta(hours=9))


def _se_text(contents: str) -> tuple[list[str], list[str]]:
    """Naver SmartEditor JSON -> paragraphs + images."""
    import json
    paras, imgs = [], []
    try:
        doc = json.loads(contents or "{}")
    except Exception:  # noqa: BLE001
        return paras, imgs

    def walk(o):
        if isinstance(o, dict):
            ct = o.get("@ctype")
            if ct == "paragraph":
                t = "".join(n.get("value", "") for n in o.get("nodes", []) if isinstance(n, dict))
                t = re.sub(r"\s+", " ", t).strip()
                if len(t) >= 6 and t not in paras:
                    paras.append(t)
                return
            if ct in ("image", "imageStrip") and o.get("src"):
                imgs.append(o["src"])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(doc)
    return paras[:30], imgs[:8]


def lounge_covers(cache: dict) -> dict:
    """Key art of each official Naver Lounge (mobile background), refreshed weekly: picture for notices without one."""
    now = datetime.now(timezone.utc)
    for game, lid in LOUNGES:
        c = cache.get(game)
        if c and c[1] > (now - timedelta(days=7)).isoformat():
            continue
        try:
            j = requests.get(f"{LAPI}/lounge/info/{lid}", timeout=10).json()["content"]
            u = j.get("backgroundMobileImageUrl") or j.get("backgroundImageUrl") or ""
            if u:
                cache[game] = [u, now.isoformat()]
        except Exception:  # noqa: BLE001
            pass
    live = {g for g, _ in LOUNGES}
    for g in [g for g in cache if g not in live]:
        cache.pop(g)
    return {g: v[0] for g, v in cache.items()}


def steam_covers() -> dict:
    """Store header art of the Steam games we follow (static CDN path, no request needed)."""
    return {g: f"https://cdn.akamai.steamstatic.com/steam/apps/{app}/header.jpg" for g, app in STEAM_EV}


def tt_banners(rows: list, cache: dict, xua: str, limit: int = 3) -> dict:
    """TapTap group banner per Chinese game (key art). Looked up a few per run, refreshed monthly."""
    import time as _t
    now, out, n = int(_t.time()), {}, 0
    for row in rows:
        ko, names = row[0], row[1]
        c = next((cache[nm] for nm in names if (cache.get(nm) or {}).get("group")), None)
        if not c:
            continue
        if c.get("app") and (not c.get("banner") or now - c.get("bt", 0) > 30 * 86400) and n < limit:
            n += 1
            try:
                g = _tt_get("group/v1/detail", xua, app_id=c["app"]).get("group") or {}
                b = (g.get("banner") or {}).get("original_url") or (g.get("banner") or {}).get("url") or ""
                c.update({"banner": b, "bt": now})
            except Exception:  # noqa: BLE001
                pass
        if c.get("banner"):
            out[ko] = c["banner"]
    return out


def lounge(per_board: int = 5) -> list[dict]:
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(8) as ex:
        return [x for r in ex.map(lambda gl: _lounge_one(gl[0], gl[1], per_board), LOUNGES) for x in r]


def _lounge_one(game: str, lid: str, per_board: int) -> list[dict]:
    out = []
    for _ in (0,):
        try:
            bv = requests.get(f"{LAPI}/lounge/{lid}/board", timeout=12).json()["content"]["boardViews"]
            boards = [v["board"] for v in bv if v.get("board") and LBOARD_OK.search(v["board"]["boardName"]) and not LBOARD_NO.search(v["board"]["boardName"])][:7]
        except Exception as ex:  # noqa: BLE001
            print("lounge fail", lid, type(ex).__name__)
            return out
        for b in boards:
            try:
                feeds = requests.get(f"{LAPI}/community/lounge/{lid}/feed", params={"boardId": b["boardId"], "limit": per_board, "offset": 0, "order": "NEW"},
                                     timeout=12).json()["content"]["feeds"]
            except Exception:  # noqa: BLE001
                continue
            for f in feeds:
                f = f.get("feed") or {}
                title = clean_title(f.get("title") or "")
                if not title or DROP.search(title) or re.search(r"결과|당첨|제재|확인된 (문제|이슈)|알려진 이슈|오류 수정 안내$", title):
                    continue
                try:
                    pub = datetime.strptime(f["createdDate"], "%Y%m%d%H%M%S").replace(tzinfo=KST_TZ).astimezone(timezone.utc)
                except Exception:  # noqa: BLE001
                    continue
                paras, imgs = _se_text(f.get("contents", ""))
                url = f"https://game.naver.com/lounge/{lid}/board/detail/{f.get('feedId')}"
                out.append({"id": hashlib.sha1(url.encode()).hexdigest()[:12], "url": url,
                            "title": title if game.split(":")[0] in title else f"[{game}] {title}", "text": " ".join(paras[:6]),
                            "image": f.get("repImageUrl") or (imgs[0] if imgs else ""), "published": pub.strftime("%Y-%m-%dT%H:%M:%SZ"),
                            "src": f"{game} 공식", "domain": "game.naver.com", "region": "KR", "kind": "news", "_ko": True,
                            "_off": game, "_body": {"paras": paras, "imgs": imgs}})
    return out


def stove(per_board: int = 5) -> list[dict]:
    out = []
    H = {"User-Agent": "Mozilla/5.0", "Origin": "https://page.onstove.com"}
    for game, slug, boards in STOVE:
        for seq in boards:
            try:
                lst = requests.get(f"https://api.onstove.com/cwms/v3.0/article_group/BOARD/{seq}/article/list",
                                   params={"interaction_type_code": "NONE", "page": 1, "size": per_board}, headers=H, timeout=12).json()["value"]["list"]
            except Exception as ex:  # noqa: BLE001
                print("stove fail", game, seq, type(ex).__name__)
                continue
            for a in lst:
                if (a.get("user_info") or {}).get("manager_yn") != "Y":
                    continue
                title = clean_title(re.sub(r"[◤◢]", " ", a.get("title") or ""))
                if not title or DROP.search(title) or re.search(r"결과|당첨|확인된 (문제|현상)|설문|제재|배경화면|프로필 이미지", title):
                    continue
                pub = datetime.fromtimestamp(a["create_datetime"] / 1000, timezone.utc)
                img = a.get("media_thumbnail_url") or ""
                img = ("https:" + img) if img.startswith("//") else img
                url = f"https://page.onstove.com/{slug}/kr/view/{a['article_id']}"
                out.append({"id": hashlib.sha1(url.encode()).hexdigest()[:12], "url": url,
                            "title": title if game in title else f"[{game}] {title}", "text": "", "image": img,
                            "published": pub.strftime("%Y-%m-%dT%H:%M:%SZ"), "src": f"{game} 공식", "domain": "onstove.com",
                            "region": "KR", "kind": "news", "_ko": True, "_off": game})
    return out


STEAM_EV = [("림버스 컴퍼니", 1973530), ("스트리노바", 1282270), ("작혼", 2739990), ("듀엣 나이트 어비스", 3950020), ("아난타", 4814120)]  # games whose Korean notices live on their Steam event page


def steam_events(n: int = 6) -> list[dict]:
    out = []
    for game, appid in STEAM_EV:
        try:
            evs = requests.get("https://store.steampowered.com/events/ajaxgetpartnereventspageable/",
                               params={"clan_accountid": 0, "appid": appid, "offset": 0, "count": n, "l": "koreana"}, timeout=15).json().get("events") or []
        except Exception as ex:  # noqa: BLE001
            print("steam events fail", game, type(ex).__name__)
            continue
        for e in evs:
            title = clean_title(e.get("event_name") or "")
            if not title or DROP.search(title) or re.search(r"설문|알려진 이슈|당첨|결과|카운트다운", title):
                continue
            body = (e.get("announcement_body") or {}).get("body") or ""
            clan = (e.get("announcement_body") or {}).get("clanid") or e.get("clanid") or ""
            m = re.search(r"\[img\]\{STEAM_CLAN_IMAGE\}(/[^\[]+)\[/img\]", body)
            img = f"https://clan.akamai.steamstatic.com/images{m.group(1)}" if m else ""
            if not img:
                try:
                    cap = (json.loads(e.get("jsondata") or "{}").get("localized_capsule_image") or [""])[0]
                    img = f"https://clan.akamai.steamstatic.com/images/{clan}/{cap}" if cap and clan else ""
                except Exception:  # noqa: BLE001
                    pass
            raw = re.sub(r"\{STEAM_CLAN_IMAGE\}\S+|https?://\S+\.(?:png|jpe?g|gif)", " ", body)
            raw = re.sub(r"\[/?[a-z0-9*=_ /.:{}\-]+\]", "\n", raw)
            paras = [re.sub(r"\s+", " ", p_).strip() for p_ in raw.split("\n")]
            paras = [p_ for p_ in paras if len(p_) > 1]
            text = " ".join(paras)
            pub = datetime.fromtimestamp(e.get("rtime32_start_time") or (e.get("announcement_body") or {}).get("posttime") or 0, timezone.utc)
            url = f"https://store.steampowered.com/news/app/{appid}/view/{e.get('gid')}"
            out.append({"id": hashlib.sha1(url.encode()).hexdigest()[:12], "url": url,
                        "title": title if game.split(" ")[0] in title else f"[{game}] {title}", "text": text[:600], "image": img,
                        "published": pub.strftime("%Y-%m-%dT%H:%M:%SZ"), "src": f"{game} 공식", "domain": "steampowered.com",
                        "region": "KR", "kind": "news", "_ko": True, "_off": game,
                        "_body": {"paras": paras[:40], "imgs": [img] if img else []}})
    return out


# ---------------------------------------------------------------- JP official sites (JP server ahead)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
JP_SKIP = re.compile(r"不具合|アンケート|引き継ぎ|お詫び|補填|ガイドライン|規約|当選|プレゼント企画|フォロー|リツイート|配信者|障害")


def _jp_item(game: str, url: str, title: str, paras: list, imgs: list, pub: datetime, image: str = "") -> dict:
    return {"id": hashlib.sha1(url.encode()).hexdigest()[:12], "url": url, "title": f"[{game}] {title}", "text": " ".join(paras[:6]),
            "image": image or (imgs[0] if imgs else ""), "published": pub.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "src": f"{game} 공식(일본)", "domain": urllib.parse.urlparse(url).netloc, "region": "JP", "kind": "news",
            "_off": game, "_body": {"paras": paras, "imgs": imgs}}


def bluearchive_jp(n: int = 8) -> list[dict]:
    rows = requests.get("https://api-web.bluearchive.jp/api/news/list", params={"pageIndex": 1, "pageNum": n, "kind": 0},
                        headers=UA, timeout=15).json()["data"]["rows"]
    out = []
    for r in rows:
        title = clean_title(r.get("summary") or r.get("title") or "")
        if not title or JP_SKIP.search(title):
            continue
        paras, imgs = _body(r.get("content", ""))
        pub = datetime.fromtimestamp(int(r.get("publishTime") or 0) / 1000, tz=timezone.utc)
        out.append(_jp_item("블루 아카이브", f"https://bluearchive.jp/news/newsJump/{r['id']}", title, paras[1:], imgs, pub))
    return out


def fgo_jp(n: int = 6) -> list[dict]:
    from bs4 import BeautifulSoup
    html = requests.get("https://news.fate-go.jp/", headers=UA, timeout=15).text
    links = list(dict.fromkeys(re.findall(r'href="(/20\d{2}/\d{2}/[^"/]+/)"', html)))[:n]
    out = []
    for path in links:
        url = "https://news.fate-go.jp" + path
        try:
            r = requests.get(url, headers=UA, timeout=15)
            r.encoding = "utf-8"
            soup = BeautifulSoup(r.text, "lxml")
        except Exception:  # noqa: BLE001
            continue
        title = clean_title((soup.title.get_text() if soup.title else "").split("|")[0].strip())
        if not title or JP_SKIP.search(title):
            continue
        d = soup.select_one(".date")
        m = re.search(r"(\d{4})\.(\d{1,2})\.(\d{1,2})", d.get_text() if d else "")
        pub = datetime(int(m[1]), int(m[2]), int(m[3]), 3, tzinfo=timezone.utc) if m else datetime.now(timezone.utc)
        art = soup.select_one("article") or soup.select_one(".article") or soup.body
        paras, imgs = _body(str(art))
        imgs = [urllib.parse.urljoin(url, i) for i in imgs if "/wp-content/uploads/" in i]
        if not imgs:
            imgs = [urllib.parse.urljoin(url, i) for i in re.findall(r'<img[^>]+src="([^"]*/wp-content/uploads/[^"]+)"', r.text)][:6]
        out.append(_jp_item("페이트 그랜드 오더", url, title, paras, imgs, pub))
    return out


def bangdream_jp(n: int = 8) -> list[dict]:
    import feedparser
    f = feedparser.parse(requests.get("https://bang-dream.bushimo.jp/feed/", headers=UA, timeout=15).content)
    out = []
    for e in f.entries[:n]:
        title = clean_title(e.get("title", ""))
        if not title or JP_SKIP.search(title):
            continue
        html = (e.get("content") or [{}])[0].get("value") or e.get("summary", "")
        paras, imgs = _body(html)
        t = e.get("published_parsed")
        pub = datetime(*t[:6], tzinfo=timezone.utc) if t else datetime.now(timezone.utc)
        out.append(_jp_item("뱅드림", e.link, title, paras, imgs, pub))
    return out


def umamusume_jp(n: int = 10) -> list[dict]:
    rows = requests.get("https://umamusume.jp/api/ajax/pr_info_index", params={"format": "json", "announce_label": 0, "device": "",
                        "per_page": n, "page": 1}, headers=UA, timeout=15).json().get("information_list") or []
    out = []
    for r in rows:
        title = clean_title(r.get("title", ""))
        if not title or JP_SKIP.search(title):
            continue
        aid = r["announce_id"]
        try:
            d = requests.get("https://umamusume.jp/api/ajax/pr_info_detail", params={"format": "json", "announce_id": aid},
                             headers=UA, timeout=15).json().get("detail") or {}
        except Exception:  # noqa: BLE001
            d = {}
        paras, imgs = _body(d.get("message", ""))
        pub = datetime.strptime(r["post_at"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=KST_TZ).astimezone(timezone.utc)
        out.append(_jp_item("우마무스메", f"https://umamusume.jp/news/detail/?id={aid}", title, paras, imgs, pub, r.get("image") or ""))
    return out


def pjsekai_jp(n: int = 8) -> list[dict]:
    base = "https://pjsekai.sega.jp/master-data"
    rows = requests.get(f"{base}/json/news/index.json", headers=UA, timeout=15).json()["news"]
    rows = sorted(rows, key=lambda r: -r["publishedAt"])[: n * 2]
    out = []
    for r in rows:
        title = clean_title(r.get("title", ""))
        if not title or JP_SKIP.search(title) or r.get("category") in ("announce", "campaign") or "採用作品" in title:
            continue
        try:
            body = requests.get(f"{base}/json/news/{r['hash']}.json", headers=UA, timeout=15).json().get("body", "")
        except Exception:  # noqa: BLE001
            body = ""
        imgs = [f"{base}/image/news/{m}" for m in re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", body) if not m.startswith("http")][:6]
        text = re.sub(r"!\[[^\]]*\]\([^)]*\)|\[([^\]]*)\]\([^)]*\)", r"\1", body)
        paras = [re.sub(r"^[#>*\-\s]+|\*\*", "", ln).strip() for ln in text.split("\n")]
        paras = [p_ for p_ in paras if len(p_) >= 6][:30]
        pub = datetime.fromtimestamp(r["publishedAt"] / 1000, tz=timezone.utc)
        thumb = f"{base}/image/news/{r['thumbImage']}" if r.get("thumbImage") else ""
        out.append(_jp_item("프로젝트 세카이", f"https://pjsekai.sega.jp/news/archive/index.html?hash={r['hash']}", title, paras, imgs, pub, thumb))
        if len(out) >= n:
            break
    return out


NM_FORUM = [("몬길: STAR DIVE", "monster2", "stardive_ko", [2, 3, 4, 6])]  # Netmarble forum: notice / update / dev note / events


def netmarble_forum(per_menu: int = 5) -> list[dict]:
    out = []
    for game, code, fid, menus in NM_FORUM:
        for mseq in menus:
            try:
                lst = requests.get(f"https://forum.netmarble.com/api/game/{code}/official/forum/{fid}/article/list",
                                   params={"menuSeq": mseq, "rows": per_menu, "start": 0}, headers=UA, timeout=12).json().get("articleList") or []
            except Exception as ex:  # noqa: BLE001
                print("netmarble fail", game, mseq, type(ex).__name__)
                continue
            for a in lst:
                title = clean_title(a.get("title") or "")
                if not title or DROP.search(title) or re.search(r"당첨|결과|확인된 현상|설문|제재|쿠폰", title):
                    continue
                raw = a.get("content") or ""
                if "<" in raw:
                    paras, imgs = _body(raw)
                else:
                    paras = [re.sub(r"\s+", " ", ln).strip() for ln in raw.split("\n")]
                    paras, imgs = [p_ for p_ in paras if len(p_) >= 6][:30], []
                img = a.get("thumbnailUrl") or (imgs[0] if imgs else "")
                pub = datetime.fromtimestamp(int(a.get("regDate") or 0) / 1000, timezone.utc)
                url = f"https://forum.netmarble.com/{fid}/view/{mseq}/{a.get('id')}"
                out.append({"id": hashlib.sha1(url.encode()).hexdigest()[:12], "url": url,
                            "title": title if game.split(":")[0] in title else f"[{game}] {title}", "text": " ".join(paras[:4]), "image": img,
                            "published": pub.strftime("%Y-%m-%dT%H:%M:%SZ"), "src": f"{game} 공식", "domain": "netmarble.com",
                            "region": "KR", "kind": "news", "_ko": True, "_off": game, "_body": {"paras": paras, "imgs": imgs[:6]}})
    return out


def jp_official() -> list[dict]:
    out = []
    for fn in (bluearchive_jp, fgo_jp, bangdream_jp, umamusume_jp):
        try:
            out += fn()
        except Exception as ex:  # noqa: BLE001
            print("official fail", fn.__name__, type(ex).__name__, ex)
    return out


def all_official() -> list[dict]:
    out = []
    for fn in (hoyo, lounge, stove, steam_events, netmarble_forum, jp_official):
        try:
            r = fn()
            print("official", fn.__name__, len(r))
            out += r
        except Exception as ex:  # noqa: BLE001
            print("official fail", fn.__name__, type(ex).__name__, ex)
    return out


# ---------------------------------------------------------------- TapTap official posts (CN servers of every tracked game)
TT = "https://www.taptap.cn/webapiv2"
TT_KEEP = re.compile(r"版本|前瞻|特别节目|上线|更新|新角色|角色|联动|周年|公测|测试|开服|活动|卡池|跃迁|祈愿|新章|剧情|PV|预告|直播|皮肤|时装|发布|定档|预约|预下载|开启|登场|实装|赛季")
# physical goods posts on a game's official TapTap channel (not in-game cosmetics)
TT_GOODS = re.compile(r"周边|手办|粘土人|盲盒|徽章|立牌|毛绒|抱枕|谷子|一番赏|实物展示|吧唧|色纸|亚克力|挂件|商品|快闪店|主题店|设定集|黑胶|原声碟")
TT_STRONG = re.compile(r"测试招募|测试资格|实机|定档|公测|首曝|上线|前瞻|版本|PV|预下载")  # real news wrapped in a giveaway post
TT_SKIP = re.compile(r"反馈|集中贴|创作者激励|生日快乐|生日会|有奖|话题活动|抽奖|获奖名单|中奖|招募|问卷|壁纸|表情包|同人|二创|征集|签到|每日|攻略|晚安|早安")


_TT_S = requests.Session()
_TT_S.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
                      "Referer": "https://www.taptap.cn/"})
TT_STATS = {"calls": 0, "retries": 0, "fails": 0, "last": 0.0, "gap": 0.6, "codes": {}}  # t0 set on first call


def _tt_unblock(url: str) -> bool:
    """TapTap's Aliyun firewall sometimes answers data-center IPs with a JavaScript check page instead of JSON.
    A real browser passes it: open the URL once in headless Chrome and copy its cookies into our session."""
    import time as _t
    if _t.time() - TT_STATS.get("ub_t", 0) < 20 or TT_STATS.get("ub", 0) >= 2:
        return False
    TT_STATS["ub_t"] = _t.time()
    TT_STATS["ub"] = TT_STATS.get("ub", 0) + 1
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            try:
                b = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
            except Exception:  # noqa: BLE001
                b = p.chromium.launch(args=["--no-sandbox"])
            ctx = b.new_context(user_agent=_TT_S.headers["User-Agent"], locale="zh-CN")
            pg = ctx.new_page()
            pg.goto("https://www.taptap.cn/", wait_until="domcontentloaded", timeout=30000)
            pg.goto(url, wait_until="networkidle", timeout=30000)
            pg.wait_for_timeout(2500)
            body = pg.inner_text("body")[:50]
            for c in ctx.cookies():
                _TT_S.cookies.set(c["name"], c["value"], domain=c["domain"], path=c["path"])
            b.close()
        ok = body.lstrip().startswith("{")
        TT_STATS["ub_ok"] = TT_STATS.get("ub_ok", 0) + int(ok)
        return ok
    except Exception as ex:  # noqa: BLE001
        TT_STATS["ub_err"] = type(ex).__name__
        return False


def _tt_get(path: str, xua: str, **params):
    """TapTap web API, paced and retried: it refuses bursts from data-center IPs, and one refused call used to drop
    a game's notices for the whole run. The pause between calls grows while TapTap refuses and shrinks again after."""
    import time as _t
    params["X-UA"] = xua
    if TT_STATS.get("blocked"):  # firewall closed for this run: the next run continues with the games not reached
        raise RuntimeError("taptap blocked")
    TT_STATS.setdefault("t0", _t.time())
    late = _t.time() - TT_STATS["t0"] > 540  # over 9 minutes on TapTap this run: no more waiting
    for attempt in range(1 if late else 4):
        gap = _t.time() - TT_STATS["last"]
        if gap < TT_STATS["gap"]:
            _t.sleep(TT_STATS["gap"] - gap)
        TT_STATS["last"] = _t.time()
        TT_STATS["calls"] += 1
        code = "err"
        try:
            r = _TT_S.get(f"{TT}/{path}", params=params, timeout=15)
            code = str(r.status_code)
            if r.status_code == 200:
                j = r.json()
                if j.get("success", True) is not False:
                    TT_STATS["gap"] = max(0.6, TT_STATS["gap"] * 0.85)
                    return j.get("data") or {}
                code = "200-fail"
        except Exception as ex:  # noqa: BLE001
            code = type(ex).__name__
            if "r" in locals() and "aliyun_waf" in r.text[:2000]:
                code = "waf"
                if _tt_unblock(r.url):
                    TT_STATS["codes"]["waf"] = TT_STATS["codes"].get("waf", 0) + 1
                    continue  # retry right away with the browser's cookies
                if TT_STATS.get("ub", 0) >= 2:
                    TT_STATS["blocked"] = True
                    TT_STATS["fails"] += 1
                    raise RuntimeError("taptap blocked")
            elif "r" in locals() and "sample" not in TT_STATS:
                TT_STATS["sample"] = f"{path} {r.status_code} {r.headers.get('content-type')} {r.text[:200]!r}"
        TT_STATS["codes"][code] = TT_STATS["codes"].get(code, 0) + 1
        TT_STATS["gap"] = min(5.0, TT_STATS["gap"] * 1.6)
        if attempt < 3 and not late:
            TT_STATS["retries"] += 1
            _t.sleep((2, 6, 15)[attempt])
    TT_STATS["fails"] += 1
    raise RuntimeError("taptap " + path)


TT_APP = {"붕괴3rd": 10056}  # TapTap apps a name search gets wrong (崩壊3rd -> the JP-name app)


def taptap_official(games: list, xua: str, cache: dict, per_game: int = 4, max_games: int = 45) -> list[dict]:
    """games: [(korean name, [chinese names])]. cache: name -> {"group": id, "app": id, "t": ts} (also caches misses)."""
    import time as _t
    out, now = [], int(_t.time())
    # TapTap's firewall cuts some runs short: games checked longest ago go first, so every game gets its turn
    last_chk = lambda row: max([(cache.get(nm) or {}).get("chk", 0) for nm in row[1]] or [0])
    games = sorted(games[:max_games], key=last_chk)
    for row in games:
        ko, names = row[0], row[1]
        if len(row) <= 2 and ko in TT_APP:
            row = (ko, names, TT_APP[ko])
        zh, c = names[0], None
        if len(row) > 2 and row[2] and (not (cache.get(names[0]) or {}).get("group") or (cache.get(names[0]) or {}).get("app") != row[2]):
            try:
                g = _tt_get("group/v1/detail", xua, app_id=row[2]).get("group") or {}
                cache[names[0]] = {"t": now, "app": row[2], "group": g.get("id")}
            except Exception:  # noqa: BLE001
                pass
        for nm in names:  # first alias that resolves to a TapTap group
            c = cache.get(nm)
            if c and c.get("v") != 2 and not (len(row) > 2 and row[2]):  # v1 matched by prefix (少女前线 -> 少女前线2): look up again
                c = None
            zh = nm
            if c and c.get("group"):
                break
            if not c or now - c.get("t", 0) > 14 * 86400:
                break
        if not c or (not c.get("group") and now - c.get("t", 0) > 14 * 86400):
            c = {"t": now, "v": 2}
            try:
                lst = _tt_get("search/v2/app", xua, kw=zh, limit=5).get("list") or []
                apps = [x["app"] for x in lst if x.get("app")]
                key = zh.replace(" ", "")
                nm_ = lambda a: (a.get("title") or "").replace(" ", "")
                # exact title first; a prefix match only if the rest is not a sequel number ("少女前线" must not take "少女前线2")
                app = next((a for a in apps if nm_(a) == key), None) or next((a for a in apps if nm_(a).startswith(key) and not re.match(r"[0-9０-９ⅡⅢ]", nm_(a)[len(key):] or "")), None)
                if app:
                    g = _tt_get("group/v1/detail", xua, app_id=app["id"]).get("group") or {}
                    c.update({"app": app["id"], "group": g.get("id")})
            except Exception:  # noqa: BLE001
                continue  # TapTap refused: look up again next run (a cached miss would hide the game for 14 days)
            cache[zh] = c
        if not c.get("group"):
            continue
        # quiet games (no official post for 14 days) are checked once a day instead of every run
        if now - c.get("last", now) > 14 * 86400 and now - c.get("chk", 0) < 86400:
            continue
        try:
            lst = _tt_get("feed/v7/by-group", xua, group_id=c["group"], type="official", limit=10).get("list") or []
        except Exception:  # noqa: BLE001
            continue
        c["chk"] = now
        c["last"] = max([int((x.get("moment") or {}).get("publish_time") or (x.get("moment") or {}).get("created_time") or 0) for x in lst] or [0])
        n = 0
        for it in lst:
            m = it.get("moment") or {}
            tp = m.get("topic") or {}
            title = (tp.get("title") or "").strip()
            if not title or (TT_SKIP.search(title) and not TT_STRONG.search(title)):
                continue
            goods = bool(TT_GOODS.search(title)) and not re.search(r"装饰物品|家具|换装|皮肤|时装", title)
            if not goods and (not TT_KEEP.search(title) or n >= per_game):
                continue
            body = (tp.get("summary") or "").strip()
            imgs = [(i.get("original_url") or i.get("url")) for i in (tp.get("images") or tp.get("footer_images") or []) if isinstance(i, dict)][:6]
            pub = datetime.fromtimestamp(int(m.get("publish_time") or m.get("created_time") or 0), tz=timezone.utc)
            url = f"https://www.taptap.cn/moment/{m.get('id_str')}"
            paras = [re.sub(r"\s+", " ", p).strip() for p in body.split("\n") if len(p.strip()) >= 6][:20]
            out.append({"id": hashlib.sha1(url.encode()).hexdigest()[:12], "url": url, "title": title, "text": " ".join(paras[:4]),
                        "image": imgs[0] if imgs else "", "published": pub.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "src": f"{ko} 공식(중국)", "domain": "taptap.cn", "region": "CN", "kind": "news",
                        "_off": ko, "_body": {"paras": paras, "imgs": imgs}})
            if goods:  # goods go to the goods tab, not the notice list
                out[-1].update({"src": "TapTap 공식 굿즈", "_off": None, "_ami": "", "_ip": ko})
                out[-1].pop("_off")
            if not goods:
                n += 1
    return out


def taptap_new_games(xua: str, pages: int = 25) -> list[dict]:
    """Chinese anime-style games that are in development / pre-registration or launched within a year, from TapTap's 二次元 tag."""
    import time as _t
    now, out, seen = _t.time(), [], set()
    for tag in ("二次元", "美少女"):
        for pg in range(pages):
            try:
                lst = _tt_get("app-tag/v1/by-tag", xua, tag=tag, sort="hits", limit=10, **{"from": pg * 10}).get("list") or []
            except Exception:  # noqa: BLE001
                break
            if not lst:
                break
            for a in lst:
                if a.get("id") in seen or "应用" in (a.get("title_labels") or []):
                    continue
                seen.add(a.get("id"))
                st = a.get("stat") or {}
                rel = int(a.get("released_time") or 0)
                fresh = rel == 0 or rel > now or now - rel < 365 * 86400
                big = (st.get("reserve_count") or 0) >= 80000 or (rel and (st.get("fans_count") or 0) >= 150000)
                if fresh and big:
                    out.append({"title": (a.get("title") or "").strip(), "app_id": a["id"], "released": rel,
                                "reserve": st.get("reserve_count") or 0, "icon": (a.get("icon") or {}).get("url", "")})
    return out


def _nm(s: str) -> str:
    return re.sub(r"[\s:：·・!！\-~〜'’\"()（）\[\]【】]", "", str(s or "")).lower()


def app_icons(games: dict, cache: dict, budget: int = 30) -> dict:
    """Official app icon per game from the App Store (KR, then JP, then CN store). games: {korean name: [aliases]}.
    Hits are refreshed monthly, misses retried weekly; at most `budget` lookups per run."""
    import time as _t
    now, n = int(_t.time()), 0
    order = sorted(games, key=lambda g: (cache.get(g) or [None, 0])[1])
    for g in order:
        c = cache.get(g)
        if c and now - c[1] < (30 if c[0] else 7) * 86400:
            continue
        if n >= budget:
            break
        names = [g] + [a for a in games[g] if a]
        keys = {_nm(a) for a in names if len(_nm(a)) >= 2}
        jp = next((a for a in names[1:] if re.search(r"[぀-ヿ]", a)), "")
        cn = next((a for a in names[1:] if re.search(r"[一-鿿]", a) and not re.search(r"[぀-ヿ]", a)), "")
        url = ""
        for country, term in (("kr", g), ("jp", jp), ("cn", cn)):
            if not term or url:
                continue
            n += 1
            try:
                r = requests.get("https://itunes.apple.com/search", params={"term": term, "country": country, "entity": "software", "limit": 8}, timeout=10)
                for a in r.json().get("results", []):
                    if "Games" not in (a.get("genres") or []) and a.get("primaryGenreName") != "Games":
                        continue
                    tn = _nm(a.get("trackName"))
                    # the store title must be the game itself (exact, or the game name plus a subtitle)
                    if any(tn == k or (tn.startswith(k) and len(k) >= 3) for k in keys):
                        url = a.get("artworkUrl512") or a.get("artworkUrl100") or ""
                        break
            except Exception:  # noqa: BLE001
                pass
            _t.sleep(2.5)  # store search allows ~20 calls a minute
        cache[g] = [url, now]
    return {g: v[0] for g, v in cache.items() if v[0] and g in games}


# ---------------------------------------------------------------- YouTube community posts (official game channels)
YT_GAME = {"Ananta": "아난타", "소녀전선2": "소녀전선2: 망명", "소녀전선2 (중화권)": "소녀전선2: 망명", "프로세카 (일본)": "프로젝트 세카이"}
_YT_AGO = re.compile(r"(\d+)\s*(초|분|시간|일|주|개월|년)")


def yt_posts(channels: list, seen: dict, days: int = 10) -> list[dict]:
    """Community-tab posts of official game channels. channels: [(game, channel id)]. seen: postId -> first-seen ISO (stable dates)."""
    from concurrent.futures import ThreadPoolExecutor
    now = datetime.now(timezone.utc)
    hdr = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
           "Accept-Language": "ko-KR,ko;q=0.9"}

    def one(gc):
        game, cid = gc
        try:
            html = requests.get(f"https://www.youtube.com/channel/{cid}/posts", headers=hdr, cookies={"CONSENT": "YES+1"}, timeout=20).text
            m = re.search(r"var ytInitialData = (\{.*?\});</script>", html)
            data = json.loads(m.group(1)) if m else {}
        except Exception:  # noqa: BLE001
            return []
        posts = []

        def walk(o):
            if isinstance(o, dict):
                if "backstagePostRenderer" in o:
                    posts.append(o["backstagePostRenderer"])
                    return
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(data)
        out = []
        for p in posts:
            att = p.get("backstageAttachment") or {}
            if "videoRenderer" in att:
                continue  # a shared video: already in the video feed
            txt = "".join(r.get("text", "") for r in (p.get("contentText") or {}).get("runs", []))
            lines = [ln.strip() for ln in txt.split("\n") if ln.strip()]
            if not lines:
                continue
            ago = "".join(r.get("text", "") for r in (p.get("publishedTimeText") or {}).get("runs", []))
            mm = _YT_AGO.search(ago)
            if not mm:
                continue
            n, u = int(mm[1]), mm[2]
            delta = {"초": timedelta(seconds=n), "분": timedelta(minutes=n), "시간": timedelta(hours=n), "일": timedelta(days=n),
                     "주": timedelta(weeks=n), "개월": timedelta(days=30 * n), "년": timedelta(days=365 * n)}[u]
            if delta > timedelta(days=days):
                continue
            pid = p.get("postId", "")
            pub = seen.get(pid) or (now - delta).strftime("%Y-%m-%dT%H:%M:%SZ")
            seen[pid] = pub
            img = ""
            if "backstageImageRenderer" in att:
                img = att["backstageImageRenderer"]["image"]["thumbnails"][-1]["url"]
            elif "postMultiImageRenderer" in att:
                try:
                    img = att["postMultiImageRenderer"]["images"][0]["backstageImageRenderer"]["image"]["thumbnails"][-1]["url"]
                except Exception:  # noqa: BLE001
                    pass
            head = lines[0]
            if len(lines) > 1 and (len(head) <= 14 or _nm(head) == _nm(game)):  # "몬길: STAR DIVE" alone is a header, not the news
                head = f"{head} | {lines[1]}" if _nm(head) != _nm(game) else lines[1]
            title = clean_title(head)[:120]
            if DROP.search(title):
                continue
            url = f"https://www.youtube.com/post/{pid}"
            ko = bool(re.search(r"[가-힣]", title))
            ja = bool(re.search(r"[぀-ヿ]", title))
            out.append({"id": hashlib.sha1(url.encode()).hexdigest()[:12], "url": url,
                        "title": title if (not ko or game.split(":")[0] in title) else f"[{game}] {title}", "text": " ".join(lines[1:8]),
                        "image": img.split("=")[0] + "=s1200" if "ggpht.com" in img else img, "published": pub,
                        "src": f"{game} 유튜브", "domain": "youtube.com", "region": "KR" if ko else "JP" if ja else "CN" if re.search(r"[一-鿿]", title) else "GL",
                        "kind": "news", "_ko": ko, "_off": game,
                        "_body": {"paras": lines[:30], "imgs": [img] if img else []}})
        return out

    with ThreadPoolExecutor(8) as ex:
        res = [x for r in ex.map(one, channels) for x in r]
    old = (now - timedelta(days=40)).strftime("%Y-%m-%dT%H:%M:%SZ")
    for k in [k for k, v in seen.items() if v < old]:
        seen.pop(k)
    return res


# ---------------------------------------------------------------- offline event calendar
# Big shows worth tracking (game / subculture). comicw.net keeps the Korean + Japanese calendar with dates.
EV_MAJOR = re.compile(r"코믹월드|코믹 ?마켓|コミックマーケット|Comiket|코미케|일러스타 ?페스|AGF|G-?STAR|지스타|Anime ?Expo|AnimeJapan|애니메 ?재팬|원더 ?페스티벌|"
                      r"팬시 ?프론티어|Fancy ?Frontier|호요랜드|HoYoLAND|Bilibili ?World|BML|ChinaJoy|도쿄 ?게임 ?쇼|Tokyo ?Game ?Show|TGS|게임스컴|gamescom|"
                      r"PlayX4|플레이엑스포|부천 ?국제 ?만화|부천국제애니메이션|BIAF|GXG|Animelo|애니멜로|BitSummit|게임 ?어워드|Game Awards|G-EIGHT|점프 ?페스타|Jump ?Festa|"
                      r"코미버스|COMIC1|니코니코|超会議|ITASHA", re.I)
EV_GAMEWORD = re.compile(r"게임|Game|GAME|オーケストラ|오케스트라|ORCHESTRA|Orchestral|Symphony|심포니|콘서트|CONCERT|Concert|팬 ?페스|FESTIVAL|페스티벌|온리전|EXHIBITION|전시", re.I)
# International shows comicw does not list (dates checked 2026-12; tentative ones marked)
EV_STATIC = [
    {"name": "점프 페스타 2027", "start": "2026-12-19", "end": "2026-12-20", "place": "마쿠하리 멧세 (일본 지바)", "region": "JP", "url": "https://www.jumpfesta.com/"},
    {"name": "AnimeJapan 2027", "start": "2027-03-27", "end": "2027-03-28", "place": "인텍스 오사카 (일본 오사카)", "region": "JP", "url": "https://www.anime-japan.jp/"},
    {"name": "ChinaJoy 2027", "start": "2027-07-30", "end": "2027-08-02", "place": "상하이 신국제엑스포센터", "region": "CN", "url": "https://www.chinajoy.net/", "tentative": True},
]


def event_calendar(game_rx=None) -> list[dict]:
    """Upcoming big offline events (next ~8 months): comicw.net calendar (major shows, game concerts / fan events) + EV_STATIC."""
    now = datetime.now(KST_TZ).strftime("%Y-%m-%d")
    out = []
    try:
        html = requests.get("https://comicw.net/c", headers={"User-Agent": "Mozilla/5.0"}, timeout=20).text
        data = json.loads(re.search(r'id="cwcal-data">(.*?)</script>', html, re.S).group(1))
        for e in data.get("events", []):
            t, cat = e.get("title") or "", e.get("category") or ""
            if (e.get("end") or e.get("start") or "") < now:
                continue
            major = bool(EV_MAJOR.search(t))
            gamey = bool(game_rx and game_rx(t)) and (cat in ("온리전", "종합이벤트") or EV_GAMEWORD.search(t))
            if not (major or gamey) or cat == "온라인":
                continue
            reg = e.get("region") or ""
            out.append({"name": t.replace("&amp;", "&"), "start": e["start"], "end": e.get("end") or e["start"], "place": e.get("place") or reg,
                        "region": "JP" if re.search(r"도쿄|오사카|일본|치바|지바", reg + (e.get("place") or "")) else "US" if re.search(r"로스앤젤레스|뉴욕|미국", reg) else "KR",
                        "url": "https://comicw.net" + e.get("url", "").replace("\\/", "/"), "kind": "game" if gamey and not major else cat})
    except Exception as ex:  # noqa: BLE001
        print("event calendar fail", type(ex).__name__, ex)
    names = {re.sub(r"\W", "", o["name"]).lower() for o in out}
    for e in EV_STATIC:
        if e["end"] >= now and re.sub(r"\W", "", e["name"]).lower() not in names:
            out.append(dict(e, kind="종합이벤트"))
    return sorted(out, key=lambda e: e["start"])
