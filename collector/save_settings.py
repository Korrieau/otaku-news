"""Save notify mode / encrypted push subscription sent from the app (settings workflow)."""
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
mode = os.environ.get("MODE", "").strip()
sub = os.environ.get("SUB", "").strip()

if mode:
    if mode not in {"all", "hot", "morning", "off"}:
        raise SystemExit(f"bad mode: {mode!r}")
    p = ROOT / "settings.json"
    s = json.loads(p.read_text()) if p.exists() else {}
    s["mode"] = mode
    p.write_text(json.dumps(s, ensure_ascii=False, indent=1))
    print("mode saved:", mode)

if sub:
    blob = json.loads(sub)
    if set(blob) != {"epk", "iv", "c"} or not all(re.fullmatch(r"[A-Za-z0-9_-]+", str(v)) for v in blob.values()):
        raise SystemExit("bad subscription blob")
    (ROOT / "subscription.enc").write_text(json.dumps(blob))
    print("subscription saved")
