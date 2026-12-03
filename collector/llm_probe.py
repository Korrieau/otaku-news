"""Diagnostics: free machine-translation endpoints reachable from Actions."""
import requests
S = ["『学園アイドルマスター』新シナリオ配信開始、1周年記念キャンペーンも", "《明日方舟：终末地》全新版本「熔火」前瞻特别节目12月5日开启"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0 Safari/537.36"}
try:
    tok = requests.get("https://edge.microsoft.com/translate/auth", headers=UA, timeout=15).text
    print("ms auth", len(tok))
    for fr in ("ja", "zh-Hans"):
        r = requests.post(f"https://api-edge.cognitive.microsofttranslator.com/translate?api-version=3.0&to=ko&from={fr}",
                          headers=dict(UA, Authorization="Bearer " + tok), json=[{"Text": S[0] if fr == "ja" else S[1]}], timeout=20)
        print("ms", fr, r.status_code, r.text[:300])
except Exception as ex:
    print("ms ERR", ex)
