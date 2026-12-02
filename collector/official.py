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
            title = (x.get("sTitle") or "").strip()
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
