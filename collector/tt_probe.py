"""Diagnostics: the headless-browser pass for TapTap's firewall works on an Actions runner."""
import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import official
t = time.time()
ok = official._tt_unblock("https://www.taptap.cn/webapiv2/feed/v7/by-group?group_id=71&type=official&limit=2")
print("unblock", ok, round(time.time() - t, 1), "s", official.TT_STATS, "cookies", sorted(official._TT_S.cookies.keys()))
