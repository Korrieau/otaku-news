"""Diagnostics: what TapTap answers to a burst of API calls from Actions."""
import os, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
import official
from collect import TAPTAP_XUA
xua = urllib.parse.unquote(TAPTAP_XUA)
s = official._TT_S
for i in range(70):
    r = s.get(f"{official.TT}/feed/v7/by-group", params={"group_id": 71, "type": "official", "limit": 10, "X-UA": xua}, timeout=15)
    ok = r.text.startswith("{")
    if not ok or i % 10 == 0:
        print(i, r.status_code, r.headers.get("content-type"), dict(list(r.cookies.items())[:3]), repr(r.text[:300]))
    if not ok:
        time.sleep(5)
        r2 = s.get(f"{official.TT}/feed/v7/by-group", params={"group_id": 71, "type": "official", "limit": 10, "X-UA": xua}, timeout=15)
        print("  after 5s", r2.status_code, repr(r2.text[:120]))
        if i > 40: break
    time.sleep(0.6)
