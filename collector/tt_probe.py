"""Diagnostics: TapTap calls in the same order as a collect run."""
import os, re, sys, json, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
import official, rules
from collect import TAPTAP_XUA
from games import GAMES
xua = urllib.parse.unquote(TAPTAP_XUA)
ng = official.taptap_new_games(xua)
print("new games", len(ng), official.TT_STATS)
covered = {g for g, *_ in official.HOYO_GAMES} | {g for g, _ in official.LOUNGES}
skip = covered | official.LEAD_JP | official.KR_SAME
rows, seen = [], set()
for g in GAMES:
    z = [a for a in g[1:] if re.search(r"[一-鿿]", a) and not re.search(r"[぀-ヿ]", a) and len(a) >= 2]
    if z and g[0] not in skip and g[0] not in seen and g[0] not in rules.ANIME_NAMES:
        seen.add(g[0]); rows.append((g[0], sorted(z, key=lambda a: -len(a))))
r = official.taptap_official(rows, xua, {}, per_game=5, max_games=140)
print("official", len(r), "games", len(rows), official.TT_STATS)
