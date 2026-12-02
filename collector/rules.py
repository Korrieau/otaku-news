"""Rule-based filtering/classification + free machine translation (used when no Claude API key)."""
from __future__ import annotations

import re
from datetime import datetime, timedelta

import requests

from sources import WATCH_GAMES, YOUTUBE

LANG = {"KR": "ko", "JP": "ja", "CN": "zh-CN", "GL": "en"}

# Game / IP names: original -> Korean official name. Applied before translation so names stay correct.
GLOSSARY = {
    "ウマ娘 プリティーダービー": "우마무스메 프리티 더비", "ウマ娘": "우마무스메", "ブルーアーカイブ": "블루 아카이브", "ブルアカ": "블루 아카이브",
    "アークナイツ：エンドフィールド": "명일방주: 엔드필드", "アークナイツ": "명일방주", "明日方舟：终末地": "명일방주: 엔드필드", "明日方舟": "명일방주",
    "终末地": "엔드필드", "エンドフィールド": "엔드필드", "原神": "원신", "崩壊：スターレイル": "붕괴: 스타레일", "崩坏：星穹铁道": "붕괴: 스타레일",
    "スターレイル": "스타레일", "ゼンレスゾーンゼロ": "젠레스 존 제로", "绝区零": "젠레스 존 제로", "崩壊3rd": "붕괴3rd", "崩坏3": "붕괴3rd",
    "鳴潮": "명조", "鸣潮": "명조", "勝利の女神：NIKKE": "승리의 여신: 니케", "プロジェクトセカイ": "프로젝트 세카이", "プロセカ": "프로세카",
    "Fate/Grand Order": "페이트 그랜드 오더", "アズールレーン": "벽람항로", "碧蓝航线": "벽람항로", "学園アイドルマスター": "학원 아이돌마스터",
    "学マス": "학원 아이돌마스터", "アイドルマスター": "아이돌마스터", "ホロライブ": "홀로라이브", "にじさんじ": "니지산지",
    "少女前线：蓝蝶契约": "소녀전선: 블루코버넌트", "少女前线2：追放": "소녀전선2: 망명", "少女前线2": "소녀전선2", "少女前线": "소녀전선", "ドールズフロントライン": "소녀전선",
    "重返未来：1999": "리버스: 1999", "重返未来1999": "리버스: 1999", "リバース：1999": "리버스: 1999", "ヘブンバーンズレッド": "헤븐 번즈 레드",
    "ヘブバン": "헤븐 번즈 레드", "グランブルーファンタジー": "그랑블루 판타지", "グラブル": "그랑블루 판타지", "ステラソラ": "스텔라 소라",
    "メメントモリ": "메멘토 모리", "パニシング：グレイレイヴン": "퍼니싱: 그레이 레이븐", "战双帕弥什": "퍼니싱: 그레이 레이븐", "異環": "이환", "异环": "이환",
    "无限大": "아난타", "白银之城": "실버 팰리스", "白銀の城": "실버 팰리스", "星布谷地": "쁘띠 플래닛",
    "蓝色星原：旅谣": "아주르 프로밀리아", "蓝色星原": "아주르 프로밀리아", "アズールプロミリア": "아주르 프로밀리아", "忘却前夜": "망각전야",
    "赤潮：零纪元": "적조: 제로 에라", "无期迷途": "무기미도", "無期迷途": "무기미도", "七つの大罪": "일곱 개의 대죄",
    "パールインブルー": "펄인블루", "アビスディア": "어비스디아", "铃兰之剑": "스워드 오브 콘발라리아", "鈴蘭の剣": "스워드 오브 콘발라리아",
    "ストリノヴァ": "스트리노바", "卡拉彼丘": "스트리노바", "解限机": "메카 브레이크", "米哈游": "미호요", "鹰角网络": "하이퍼그리프", "鹰角": "하이퍼그리프",
    "库洛游戏": "쿠로게임즈", "散爆网络": "선본 네트워크", "トリッカル": "트릭컬", "バンドリ": "뱅드림", "ガルパ": "뱅드림 걸즈 밴드 파티",
    "ラブライブ": "러브라이브", "あんさんぶるスターズ": "앙상블 스타즈", "あんスタ": "앙상블 스타즈", "崩坏：因缘精灵": "붕괴: 넥서스 아니마",
    "インフィニティニキ": "인피니티 니키", "无限暖暖": "인피니티 니키", "恋与深空": "러브 앤 딥스페이스", "女神异闻录：夜幕魅影": "페르소나5: 더 팬텀 X",
}
POSTFIX = {"말딸": "우마무스메", "가챠": "가챠"}

# Feeds whose whole output is subculture (no keyword check needed)
SUB_FEEDS = {"アニメ!アニメ!", "Crunchyroll", "Anime Corner", "MoguLive", "hololive", "QooApp", "TapTap"}
SUB_URL_HINTS = ("ruliweb.com/news/board/1004",)

_names = set()
for ch in YOUTUBE:
    n = re.sub(r"\s*\(.*?\)", "", ch["name"]).strip()
    if len(n) >= 2 and n not in {"SHIFT UP", "Cygames", "Aniplex", "KADOKAWAanime"}:
        _names.add(n.lower())
_names |= {k.lower() for k in GLOSSARY} | {v.lower() for v in GLOSSARY.values()} | {g.lower() for g in WATCH_GAMES}
STRONG_WORDS = {w.lower() for w in [
    "서브컬쳐", "서브컬처", "수집형", "미소녀", "버튜버", "vtuber", "가챠", "라노벨", "애니풍", "2차원", "블아", "명방", "프세카", "페그오",
    "美少女", "二次元", "ガチャ", "ライトノベル", "ラノベ", "Vtuber", "Vチューバー", "バーチャルYouTuber", "魔法少女", "ソシャゲ", "ギャルゲー",
    "gacha", "waifu", "vtuber", "light novel", "visual novel", "anime-style", "二次元", "抽卡", "动漫", "国漫", "番剧",
]}
SUB_WORDS = _names | STRONG_WORDS
BLACK = [w.lower() for w in [
    "점검", "출석", "할인", "세일", "핫딜", "セール", "値下げ", "メンテナンス", "sale", "discount", "deal", "% off", "bundle",
    "그래픽카드", "gpu", "cpu", "모니터", "노트북", "스마트폰 출시", "ssd", "グラボ", "ゲーミングpc",
    "뽀로로", "핑크퐁", "아기상어", "웹툰", "고포류", "포커", "맞고", "바카라", "카지노", "축구", "야구", "fifa", "efootball", "골프", "농구", "nba",
    "eスポーツ大会結果", "競馬", "パチンコ", "パチスロ", "スロット",
    "どこで見れる", "見放題", "どこで見られる", "グラビア", "子供用", "キッズ", "xr kaigi", "メタバース", "where to watch", "where to stream",
]]
ANIME_FEEDS = {"アニメ!アニメ!", "Crunchyroll", "Anime Corner"}
ANI_CORE = r"アニメ化|TVアニメ|新作アニメ|放送開始|放送決定|放送日|配信開始|劇場版|映画化|特報|PV|ティザー|キービジュアル|キャスト|声優|主題歌|[0-9０-９]期|第[0-9０-９]+期|続編|anime|season|premiere|trailer|teaser|cast|adaptation|announced|visual|theme song|film"
MERCH_RE = r"グッズ|ぬいぐるみ|ケース|カプセルトイ|ガシャポン|ガチャガチャ|プライズ|ビスケット|スナック|ウエハース|アパレル|コラボカフェ|メガネ|アイウェア|ステッカー|フィギュア|プラモ|くじ|文具|ボトル|mug|merch|figure|plush|manga to add|vote:|live-action"
VT_RE = r"VTuber|Vtuber|Vチューバー|バーチャル|ホロライブ|にじさんじ|hololive|nijisanji|버튜버|홀로라이브|니지산지"

CAT_RULES = [
    ("iss", r"논란|사과문|사과|환불|확률|소송|매출|순위|1위|해고|규제|불매|트럭|炎上|謝罪|返金|売上|セールスランキング|ランキング|訴訟|controvers|apolog|refund|lawsuit|layoff|revenue|sales|backlash|争议|道歉|流水"),
    ("new", r"신작|사전예약|사전등록|출시일|출시|론칭|정식 서비스|CBT|베타|테스트|최초 공개|발표|新作|事前登録|リリース|配信開始|配信日|正式サービス|発表|β|テスト|首曝|上线|预约|测试|公测|announce|launch|pre-?regist|release date|beta|reveal|playtest"),
    ("ani", r"애니|버튜버|VTuber|ホロライブ|にじさんじ|アニメ|声優|ライブ配信|anime|漫画|만화|라노벨|ラノベ|ライトノベル|manga|light novel|番剧|动画"),
    ("evt", r"콜라보|굿즈|행사|카페|팝업|전시|コラボ|グッズ|展示|ポップアップ|フェア|cafe|collab|merch|exhibition|AGF|코믹월드|コミケ|联动|周边|漫展"),
]
HOT3 = r"출시일|정식 출시|사전등록 시작|사전예약 시작|신작 발표|최초 공개|서비스 종료|配信日決定|リリース日|正式サービス開始|事前登録開始|新作発表|サービス終了|首曝|定档|上线时间|release date|launches|announced|shutting down|end of service"
HOT2 = r"测试|首测|생방송|주년|픽업|PV|트레일러|티저|CBT|테스트|업데이트 예고|논란|生放送|周年|ピックアップ|ティザー|トレーラー|PV公開|テスト|アップデート|直播|周年|pv|trailer|teaser|livestream|anniversary|beta|controvers"
CBT_RE = r"CBT|OBT|FGT|베타|테스트 모집|테스터|クローズドβ|βテスト|ネットワークテスト|テスト参加|测试|删档|不删档|playtest|closed beta|beta test"
LABELS = [(r"출시|発売|配信開始|リリース|上线|launch|release", "출시"), (r"생방송|生放送|直播|livestream|stream", "생방송"),
          (r"테스트|CBT|テスト|测试|beta|β", "테스트"), (r"업데이트|アップデート|更新|update", "업데이트"),
          (r"이벤트|イベント|活动|event", "이벤트"), (r"사전|事前|预约|pre-?regist", "사전등록")]


def is_sub(it: dict) -> bool:
    t = (it["title"] + " " + it.get("text", "")).lower()
    if any(b in t for b in BLACK):
        return False
    if it["src"] == "MoguLive":  # also covers VR/XR; keep only VTuber news
        return bool(re.search(VT_RE, t, re.I))
    if it["src"] in ANIME_FEEDS:  # anime news only: production / broadcast / cast, no merchandise
        title = it["title"]
        return bool(re.search(ANI_CORE, title, re.I)) and not re.search(MERCH_RE, title, re.I)
    if it["src"] in SUB_FEEDS or any(h in it.get("feed_url", "") for h in SUB_URL_HINTS):
        return True
    return any(w in t for w in SUB_WORDS)


def classify(it: dict) -> dict:
    t = it["title"]
    full = t + " " + it.get("text", "")
    cat = "upd"
    for c, rx in CAT_RULES:
        if re.search(rx, t, re.I):
            cat = c
            break
    else:
        if it["src"] in {"アニメ!アニメ!", "Crunchyroll", "Anime Corner", "MoguLive", "hololive"}:
            cat = "ani"
    imp = 3 if re.search(HOT3, t, re.I) else 2 if re.search(HOT2, t, re.I) else 1
    if it.get("_tt"):
        imp = max(imp, 2)
    cbt = bool(re.search(CBT_RE, full, re.I))
    ev, label = find_date(full)
    return {"cat": cat, "importance": imp, "cbt": cbt, "event_date": ev, "event_label": label,
            "points": [], "game": guess_game(full), "cbt_period": "", "cbt_platform": ""}


def guess_game(text: str) -> str:
    low = text.lower()
    for k, v in GLOSSARY.items():
        if k.lower() in low:
            return v
    for ch in YOUTUBE:
        n = re.sub(r"\s*\(.*?\)", "", ch["name"]).strip()
        if len(n) >= 3 and n.lower() in low:
            return n
    return ""


def find_date(text: str) -> tuple[str, str]:
    today = datetime.utcnow() + timedelta(hours=9)
    for rx in (r"(\d{1,2})월\s?(\d{1,2})일", r"(\d{1,2})月(\d{1,2})日", r"(?<![\d/])(\d{1,2})/(\d{1,2})(?![\d/])"):
        for m in re.finditer(rx, text):
            mo, d = int(m.group(1)), int(m.group(2))
            if not (1 <= mo <= 12 and 1 <= d <= 31):
                continue
            for y in (today.year, today.year + 1):
                try:
                    dt = datetime(y, mo, d)
                except ValueError:
                    break
                if today - timedelta(days=1) <= dt <= today + timedelta(days=150):
                    around = text[max(0, m.start() - 40): m.end() + 40]
                    label = next((lb for r, lb in LABELS if re.search(r, around, re.I)), "일정")
                    return dt.strftime("%Y-%m-%d"), label
    return "", ""


# ---------------------------------------------------------------- translation

def _apply_glossary(s: str) -> str:
    for k in sorted(GLOSSARY, key=len, reverse=True):
        s = s.replace(k, GLOSSARY[k])
    return s


def _gtx(lines: list[str], sl: str) -> list[str] | None:
    try:
        r = requests.post("https://translate.googleapis.com/translate_a/single",
                          params={"client": "gtx", "sl": sl, "tl": "ko", "dt": "t"},
                          data={"q": "\n".join(lines)}, timeout=20)
        r.raise_for_status()
        out = "".join(x[0] for x in r.json()[0] if x and x[0]).split("\n")
    except Exception:
        return None
    return out if len(out) == len(lines) else None


def translate(texts: list[str], sl: str, cache: dict) -> list[str]:
    """Translate to Korean, keeping order. Uses and fills `cache` (src text -> ko).
    Texts that could not be translated come back unchanged and are not cached (retried next run)."""
    if sl == "ko":
        return texts
    import time
    for t in texts:
        if t in GLOSSARY:
            cache[t] = GLOSSARY[t]
    todo = list(dict.fromkeys(t for t in texts if t and t not in cache))
    chunks, cur, size = [], [], 0
    for t in todo:
        n = len(t) + 1
        if cur and size + n > 4500:
            chunks.append(cur)
            cur, size = [], 0
        cur.append(t)
        size += n
    if cur:
        chunks.append(cur)
    for k, chunk in enumerate(chunks):
        if k:
            time.sleep(1.2)
        src = [_apply_glossary(t.replace("\n", " ")) for t in chunk]
        out = _gtx(src, sl)
        if out is None:
            time.sleep(4)
            out = _gtx(src, sl)
        if out is None:
            continue  # rate limited or failed: leave for next run
        for t, o in zip(chunk, out):
            for a_, b_ in POSTFIX.items():
                o = o.replace(a_, b_)
            cache[t] = o.strip()
    return [cache.get(t, t) for t in texts]
