"""Try every configured translator once with sample titles and print what it returns (run by the llmcheck workflow)."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
import rules  # noqa: E402

SAMPLE = ["『学園アイドルマスター』新シナリオ配信開始、1周年記念キャンペーンも", "《明日方舟：终末地》全新版本「熔火」前瞻特别节目12月5日开启",
          "Honkai: Star Rail Version 4.0 livestream date announced"]
rules.TR_DEADLINE[0] = time.time() + 600
rules.LLM["budget"] = 40
for p in rules.PROVIDERS:
    if not os.environ.get(p["env"]):
        print(f"[{p['name']}] no key ({p['env']})")
        continue
    t = time.time()
    out = rules._call(p, SAMPLE, rules.LLM_SYS)
    st = rules._p_state(p)
    print(f"[{p['name']}] model={p['models'][st['mi']] if st['mi'] < len(p['models']) else '-'} ok={out is not None} {time.time() - t:.1f}s off={st['off']}")
    for line in out or []:
        print("   ", line)
