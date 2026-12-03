"""In-app reader: pull the article body (paragraphs + images), translate it, and pick key points.

Output per item: docs/data/a/<id>.json  {"paras": [...ko], "imgs": [...], "points": [...ko], "orig_lang": "ja"}
Only an excerpt is stored (first paragraphs), with a link to the original.
"""
from __future__ import annotations

import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

import rules

MAX_PARAS = 12
MAX_CHARS = 1800
BODY_SEL = ["#entry", ".main-contents", "[itemprop=articleBody]", "article .article-body", "#article_body", ".article_body", ".article-body", ".articleBody", ".entry-content",
            ".post-content", ".news_view", ".news-body", "#newsContent", ".article_view", ".view_content", ".board_main_view", "#articleBody",
            ".article__body", ".c-article__body", ".p-article__body", ".article-content", ".content-body", ".news_text", ".txt_area", "article", "main"]
SKIP_IMG = re.compile(r"logo|icon|avatar|banner_|/ads?/|sprite|emoji|button|btn_|share|sns|badge|\.gif$|\.svg$|1x1|blank|spacer|loading|noimage|profile", re.I)
SKIP_TXT = re.compile(r"^(関連|関連記事|関連リンク|Related|【関連|▼|■関連|Copyright|©|\(C\)|ⓒ|무단|저작권|기자 \S+@|Source:|出典|画像一覧|写真一覧|广告|相关阅读|推荐阅读)", re.I)


def _best_node(soup: BeautifulSoup):
    best, score = None, 0
    for sel in BODY_SEL:
        for n in soup.select(sel)[:5]:
            txt = n.get_text(" ", strip=True)
            s = len(txt) + 200 * len(n.find_all("p"))
            if s > score:
                best, score = n, s
        if best is not None and score > 600 and sel not in ("article", "main"):
            break
    return best


def _img_src(im, base: str) -> str:
    p = im.find_parent("a")
    if p is not None and re.search(r"\.(jpe?g|png|webp)$", p.get("href", ""), re.I):
        return urljoin(base, p["href"])  # linked full-size image
    for a in ("data-src", "data-lazy-src", "data-original", "data-srcset", "srcset", "src"):
        v = im.get(a)
        if v:
            v = v.split(",")[-1].strip().split(" ")[0] if "srcset" in a else v
            if v.startswith("data:"):
                continue
            return urljoin(base, v)
    return ""


def decode(r) -> str:
    """Response text with the right charset (header, then <meta>, then detection)."""
    ct = r.headers.get("content-type", "")
    if "charset" in ct.lower():
        return r.text
    m = re.search(rb'<meta[^>]+charset=["\']?([\w-]+)', r.content[:4000], re.I)
    enc = m.group(1).decode() if m else (r.apparent_encoding or "utf-8")
    try:
        return r.content.decode(enc, errors="replace")
    except LookupError:
        return r.content.decode("utf-8", errors="replace")


def upsize(u: str) -> str:
    """Prefer full-size files over WordPress/CDN thumbnails."""
    u = re.sub(r"-\d{2,4}x\d{2,4}(\.(jpe?g|png|webp))", r"\1", u, flags=re.I)
    u = re.sub(r"/thumbnail/(\d+)\.jpg$", r"/thumbnail/\1.jpg", u)
    u = re.sub(r"_(s|m|thumb|small)\.(jpe?g|png|webp)$", r".\2", u, flags=re.I)
    u = re.sub(r"[?&](w|width|resize|h|height)=\d+", "", u)
    return u


def _famitsu(html_text: str) -> tuple[list[str], list[str]]:
    import json
    m = re.search(r'__NEXT_DATA__[^>]*>(.*?)</script>', html_text, re.S)
    if not m:
        return [], []
    try:
        pages = json.loads(m.group(1))["props"]["pageProps"]["articleDetailData"]["content"]
    except Exception:
        return [], []
    paras, imgs = [], []

    def text_of(c):
        if isinstance(c, str):
            return c
        if isinstance(c, list):
            return "".join(text_of(x.get("content", "")) for x in c if isinstance(x, dict))
        return ""
    for pg in pages:
        for blk in pg.get("contents", []):
            if blk.get("type") == "IMAGE" and blk.get("path"):
                imgs.append(blk["path"])
            elif blk.get("type") in ("STRING", "ITEMIZATION", "B"):
                t = BeautifulSoup(text_of(blk.get("content")).replace("<br />", "\n"), "lxml").get_text("\n")
                paras += [re.sub(r"\s+", " ", s).strip() for s in t.split("\n") if len(s.strip()) >= 18]
    return paras[:MAX_PARAS], imgs[:8]


def extract(html_text: str, url: str) -> tuple[list[str], list[str]]:
    if "famitsu.com" in url:
        return _famitsu(html_text)
    soup = BeautifulSoup(html_text, "lxml")
    for t in soup(["script", "style", "noscript", "iframe", "form", "nav", "header", "footer", "aside", "button", "figcaption"]):
        t.decompose()
    junk = re.compile(r"^(ad|ads|advert\w*|banner\w*|related\w*|recommend\w*|ranking\w*|share\w*|sns\w*|comments?|breadcrumbs?|author\w*|tags?)([-_]|$)", re.I)
    for t in soup.find_all(True):
        if t.attrs is None:
            continue
        toks = (t.get("class") or []) + ([t.get("id")] if t.get("id") else [])
        if any(junk.search(k) for k in toks) and len(t.get_text(" ", strip=True)) < 800:
            t.decompose()
    node = _best_node(soup)
    if node is None:
        return [], []
    for br in node.find_all("br"):
        br.replace_with("¶")
    paras: list[str] = []
    blocks = node.find_all(["p", "h2", "h3", "li", "blockquote"]) or [node]
    total = 0
    for b in blocks:
        if b.find_parent(["li", "blockquote"]) and b.name == "p":
            pass
        parts = [s.strip() for s in b.get_text(" ", strip=True).split("¶")]
        for p in parts:
            p = re.sub(r"\s+", " ", p).strip()
            if len(p) < 18 or SKIP_TXT.search(p) or p in paras or re.search(r"https?://", p):
                continue
            paras.append(p)
            total += len(p)
            if len(paras) >= MAX_PARAS or total >= MAX_CHARS:
                break
        if len(paras) >= MAX_PARAS or total >= MAX_CHARS:
            break
    imgs: list[str] = []
    for im in node.find_all("img"):
        src = _img_src(im, url)
        if not src or SKIP_IMG.search(src):
            continue
        try:
            w = int(re.sub(r"\D", "", str(im.get("width") or "0")) or 0)
        except ValueError:
            w = 0
        linked = im.find_parent("a") is not None and src == urljoin(url, im.find_parent("a").get("href", ""))
        if 0 < w < 240 and not linked:
            continue
        src = upsize(src)
        if src not in imgs:
            imgs.append(src)
        if len(imgs) >= 8:
            break
    return paras, imgs


KEY_RX = re.compile(r"출시|업데이트|추가|개최|발매|공개|시작|예정|가격|사전등록|사전 등록|콜라보|이벤트|기간|보상|한정|신규|결정|방송|개봉|발표|증정|판매|예약|무료|서비스|종료|연기")
DATE_RX = re.compile(r"\d{1,2}월 ?\d{1,2}일|\d{4}년|\d{1,2}/\d{1,2}|\d+(엔|원|위안|달러|%|명|만)|Ver\.?\s?\d|\d\.\d")


def key_points(paras_ko: list[str], title: str, n: int = 3) -> list[str]:
    """Extractive key points: sentences with dates/numbers/announcement verbs, original order kept."""
    sents = []
    for pi, p in enumerate(paras_ko):
        for s in re.split(r"(?<=[.!?。！？])\s+|(?<=다\.)\s*|(?<=요\.)\s*", p):
            s = s.strip(" ・-•")
            if 14 <= len(s) <= 140:
                sents.append((pi, s))
    tw = set(re.findall(r"[가-힣A-Za-z0-9]{2,}", title))
    scored = []
    for k, (pi, s) in enumerate(sents):
        sc = 2.0 * bool(DATE_RX.search(s)) + 0.8 * len(KEY_RX.findall(s)) + 0.4 * len(tw & set(re.findall(r"[가-힣A-Za-z0-9]{2,}", s)))
        sc += max(0, 1.2 - 0.15 * k)  # lead sentences matter
        if re.search(r"사진|이미지|출처|기자|관련 기사", s) or rules.FILLER.search(s):
            continue
        scored.append((sc, k, s))
    pick = sorted(scored, reverse=True)[: n * 2]
    out, seen = [], set()
    for sc, k, s in sorted(pick, key=lambda t: t[1]):
        key = s[:20]
        if sc <= 0.6 or key in seen:
            continue
        seen.add(key)
        out.append(s.rstrip(".") + ("" if s.endswith(("다", "요", ".", "!", "?")) else ""))
        if len(out) >= n:
            break
    return out


def build(html_text: str, url: str, lang: str, title_ko: str, cache: dict, use_llm: bool = False) -> dict | None:
    paras, imgs = extract(html_text, url)
    if not paras and not imgs:
        return None
    if lang != "ko":
        ko = rules.translate(paras, lang, cache, use_llm=use_llm)
        if paras and sum(1 for a, b in zip(paras, ko) if a == b) > len(paras) / 2:
            return None  # translation failed: retry next run
    else:
        ko = paras
    ko = [rules.summarize(p, "", 400) or p for p in ko]
    ko = [p for p in ko if len(p) >= 12]
    return {"paras": ko, "imgs": imgs, "points": key_points(ko, title_ko), "orig_lang": lang}
