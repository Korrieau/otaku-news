"""Official game notices (Korean official sites). Used as the primary source of the UPDATE tab.

Each item carries its own body (paras + imgs), so the in-app reader needs no page scrape.
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timedelta, timezone

import requests
from bs4 import BeautifulSoup

API = "https://sg-public-api-static.hoyoverse.com/content_v2_user/app/{app}/getContentList?iPageSize={n}&iPage=1&sLangKey=ko-kr&iChanId={chan}{extra}"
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
LOUNGES = [
    ("승리의 여신: 니케", "NIKKE"), ("트릭컬 리바이브", "Trickcal"), ("명조", "WutheringWaves"), ("브라운더스트2", "BrownDust2"),
    ("아우터플레인", "Outerplane"), ("스텔라 소라", "StellaSora"), ("듀엣 나이트 어비스", "Duet_Night_Abyss"), ("아난타", "Ananta"),
    ("페르소나5: 더 팬텀 X", "P5X"), ("카운터사이드", "CounterSide"), ("스노우브레이크", "Snowbreak_Containment_Zone"), ("스트리노바", "Strinova"),
    ("명일방주: 엔드필드", "Arknights_Endfield"), ("헤븐 번즈 레드", "HeavenBurnsRed"), ("에테르 게이저", "Aethergazer"), ("이환", "NTE"),
]
LBOARD_OK = re.compile(r"공지|업데이트|점검|패치|개발자|인게임|이벤트 공지|인게임 이벤트|진행 이벤트|주요정보|GM|개발 비하인드|통신|공식 방송")
LBOARD_NO = re.compile(r"결과|당첨|이슈|제재|쿠폰|찾기|건의|자유|공략|TIP|질문|뉴스|버그|FAQ|갤러리|가입|상점|SHOP|리뷰|오리지널|커뮤니티 이벤트")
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


def lounge(per_board: int = 5) -> list[dict]:
    out = []
    for game, lid in LOUNGES:
        try:
            bv = requests.get(f"{LAPI}/lounge/{lid}/board", timeout=12).json()["content"]["boardViews"]
            boards = [v["board"] for v in bv if v.get("board") and LBOARD_OK.search(v["board"]["boardName"]) and not LBOARD_NO.search(v["board"]["boardName"])][:4]
        except Exception as ex:  # noqa: BLE001
            print("lounge fail", lid, type(ex).__name__)
            continue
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


# ---------------------------------------------------------------- Nexon forum (Blue Archive KR)
NEXON = [("블루 아카이브", "bluearchive", [1076])]


def nexon(n: int = 6) -> list[dict]:
    out = []
    for game, alias, boards in NEXON:
        for bid in boards:
            try:
                ths = requests.get(f"https://forum.nexon.com/api/v1/board/{bid}/threads", params={"alias": alias, "pageNo": 1, "paginationType": "PAGING", "pageSize": n,
                                   "blockSize": 5, "hideType": "WEB", "searchKeywordType": "THREAD_TITLE_AND_CONTENT"}, timeout=12).json()["threads"]
            except Exception as ex:  # noqa: BLE001
                print("nexon fail", alias, type(ex).__name__)
                continue
            for t in ths:
                title = clean_title(t.get("title", ""))
                if not title or DROP.search(title) or re.search(r"결과|당첨|제재|확인된 (문제|이슈)", title):
                    continue
                try:
                    body = requests.get(f"https://forum.nexon.com/api/v1/thread/{t['threadId']}", params={"alias": alias}, timeout=12).json().get("content", "")
                except Exception:  # noqa: BLE001
                    body = ""
                paras, imgs = _body(body)
                url = f"https://forum.nexon.com/{alias}/board_view?board={bid}&thread={t['threadId']}"
                pub = datetime.fromtimestamp(int(t.get("createDate") or 0), tz=timezone.utc)
                out.append({"id": hashlib.sha1(url.encode()).hexdigest()[:12], "url": url, "title": f"[{game}] {title}", "text": " ".join(paras[:6]),
                            "image": t.get("thumbnailImageUrl") or (imgs[0] if imgs else ""), "published": pub.strftime("%Y-%m-%dT%H:%M:%SZ"),
                            "src": f"{game} 공식", "domain": "forum.nexon.com", "region": "KR", "kind": "news", "_ko": True,
                            "_off": game, "_body": {"paras": paras, "imgs": imgs}})
    return out


def all_official() -> list[dict]:
    out = []
    for fn in (hoyo, lounge, nexon):
        try:
            r = fn()
            print("official", fn.__name__, len(r))
            out += r
        except Exception as ex:  # noqa: BLE001
            print("official fail", fn.__name__, type(ex).__name__, ex)
    return out
