"""Near-duplicate clustering for news items (same story from several outlets)."""
from __future__ import annotations

import re
from datetime import datetime

STOP = set("의 가 이 은 는 을 를 에 와 과 및 등 도 로 으로 에서 공개 발표 개최 진행 시작 결정 소식 신규 업데이트 이벤트 기념 실시 출시 예정 안내 정보 게임".split())
PREF = ("official", "famitsu.com", "4gamer.net", "inven.co.kr", "gamemeca.com", "automaton-media.com", "inside-games.jp")


def _norm(t: str) -> str:
    t = re.sub(r"\[[^\]]*\]|【[^】]*】|\([^)]*\)", " ", t)
    return re.sub(r"[^\w가-힣]+", " ", t.lower()).strip()


def _grams(t: str) -> set:
    t = _norm(t)
    words = [w for w in t.split() if w not in STOP]
    s = "".join(words)
    return {s[i:i + 2] for i in range(len(s) - 1)} | {w for w in words if len(w) >= 2}


def _ts(x):
    try:
        return datetime.fromisoformat(x["published"].replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0


def _score(x) -> float:
    return (-3 if x.get("src") == "TapTap" else 0) + (3 if x.get("official") else 0) + (2 if x.get("image") else 0) + (1 if x.get("summary") else 0) + (1.5 if any(p in (x.get("domain") or "") for p in PREF) else 0) + (x.get("importance") or 0) * 0.3


EVT = {"launch": r"출시|발매|릴리스|정식 서비스|配信開始|リリース|発売|上线|公测|launch|release", "predl": r"사전 ?다운로드|事前ダウンロード|预下载|pre-?load",
       "prereg": r"사전 ?등록|사전 ?예약|事前登録|预约|pre-?regist", "agf": r"AGF", "live": r"특별 방송|생방송|예고 프로그램|예고 방송|生放送|特別番組|予告番組|前瞻|特别节目|livestream",
       "collab": r"콜라보|コラボ|联动|collab"}


def _tags(x) -> set:
    t = (x.get("title") or "") + " " + (x.get("title_orig") or "")
    tags = {k for k, rx in EVT.items() if re.search(rx, t, re.I)}
    tags |= {"v" + m for m in re.findall(r"(?<!\d)(\d\.\d{1,2})(?![\d.])", t)}
    if x.get("event_date"):
        tags.add("d" + x["event_date"])
    return tags


def cluster(items: list[dict]) -> list[dict]:
    """Return items with near-duplicates removed; the kept item lists the others in `also`."""
    skip = {"bilibili"}
    arr = sorted(items, key=_ts)
    grams = [_grams(x.get("title", "")) for x in arr]
    tags = [_tags(x) for x in arr]
    ts = [_ts(x) for x in arr]
    par = list(range(len(arr)))
    # rare words (a new character, a sub-title, a rival game) shared by two titles usually mean the same story
    words = [{w for w in _norm(x.get("title", "")).split() if len(w) >= 3 and w not in STOP and not w.isdigit()} for x in arr]
    df: dict = {}
    for ws in words:
        for w in ws:
            df[w] = df.get(w, 0) + 1

    def root(k):
        while par[k] != k:
            par[k] = par[par[k]]
            k = par[k]
        return k
    for i, a in enumerate(arr):
        if a.get("src") in skip or a.get("shop") or not grams[i]:
            continue
        for j in range(i + 1, len(arr)):
            b = arr[j]
            if ts[j] - ts[i] > 3 * 86400:
                break
            if b.get("src") in skip or b.get("shop") or not grams[j] or bool(a.get("goods")) != bool(b.get("goods")):
                continue
            same_game = a.get("game") and a.get("game") == b.get("game")
            both_off = a.get("official") and b.get("official")
            if (a.get("official") or b.get("official")) and not same_game:
                continue  # an official notice only ever merges with news of its own game (else whole notices vanish into other games' clusters)
            same_event = not both_off and bool(same_game and ts[j] - ts[i] <= 2 * 86400 and tags[i] & tags[j])
            if "TapTap" in (a.get("src"), b.get("src")) and not same_event:
                continue
            sim = len(grams[i] & grams[j]) / max(1, min(len(grams[i]), len(grams[j])))
            gname = _norm(a.get("game") or "").replace(" ", "")
            rare = {w for w in words[i] & words[j] if df.get(w, 0) <= 5 and w not in gname}
            same_story = bool(rare) and ts[j] - ts[i] <= 2 * 86400 and sim >= 0.22 and (same_game or not (a.get("game") or b.get("game")))
            if both_off:  # templated notices ("12/3 update" vs "11/26 update", "13.2b hotfix" vs "13.2d") are different posts
                nums = lambda x: re.findall(r"\d+[a-z]?", (x.get("title_orig") or x.get("title") or "").lower())
                if sim >= 0.8 and nums(a) == nums(b):
                    par[root(j)] = root(i)
                continue
            if same_event or same_story or sim >= (0.45 if same_game else 0.72):
                par[root(j)] = root(i)
    groups: dict = {}
    for k in range(len(arr)):
        groups.setdefault(root(k), []).append(arr[k])
    out = []
    for g in groups.values():
        keep = max(g, key=_score)
        also = [s for s in keep.get("also", []) if s != keep.get("src")]
        for d in g:
            if d is keep:
                continue
            for s in [d.get("src")] + d.get("also", []):
                if s and s != keep.get("src") and s not in also:
                    also.append(s)
            keep["importance"] = max(keep.get("importance") or 0, d.get("importance") or 0)
            if not keep.get("event_date") and d.get("event_date"):
                keep["event_date"], keep["event_label"] = d["event_date"], d.get("event_label", "")
        if also:
            keep["also"] = also
            if len(also) >= 2:  # reported by 3+ outlets -> at least notable
                keep["importance"] = max(keep.get("importance") or 0, 2)
        out.append(keep)
    return out
