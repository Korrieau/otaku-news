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
    return (2 if x.get("image") else 0) + (1 if x.get("summary") else 0) + (1.5 if any(p in (x.get("domain") or "") for p in PREF) else 0) + (x.get("importance") or 0) * 0.3


def cluster(items: list[dict]) -> list[dict]:
    """Return items with near-duplicates removed; the kept item lists the others in `also`."""
    skip = {"TapTap", "bilibili"}
    arr = sorted(items, key=_ts)
    grams = [_grams(x.get("title", "")) for x in arr]
    gone = set()
    for i, a in enumerate(arr):
        if i in gone or a.get("src") in skip or not grams[i]:
            continue
        for j in range(i + 1, len(arr)):
            b = arr[j]
            if j in gone or b.get("src") in skip or not grams[j]:
                continue
            if _ts(b) - _ts(a) > 3 * 86400:
                break
            same_game = a.get("game") and a.get("game") == b.get("game")
            inter = len(grams[i] & grams[j])
            sim = inter / max(1, min(len(grams[i]), len(grams[j])))
            if sim >= (0.45 if same_game else 0.72) and a.get("goods") == b.get("goods"):
                keep, drop = (a, b) if _score(a) >= _score(b) else (b, a)
                also = keep.setdefault("also", [])
                for s in [drop.get("src")] + drop.get("also", []):
                    if s and s != keep.get("src") and s not in also:
                        also.append(s)
                keep["importance"] = max(keep.get("importance") or 0, drop.get("importance") or 0)
                if drop is a:
                    gone.add(i)
                    arr[i], arr[j] = b, a  # keep b's slot as the survivor
                    grams[i], grams[j] = grams[j], grams[i]
                    gone.discard(i); gone.add(j)
                else:
                    gone.add(j)
    return [x for k, x in enumerate(arr) if k not in gone]
