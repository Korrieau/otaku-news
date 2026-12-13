"""Rule-based filtering/classification + free machine translation (used when no Claude API key)."""
from __future__ import annotations

import re
from datetime import datetime, timedelta

import requests

from games import ANIME_IPS, COMPANIES, DEV_GAMES, EXCLUDED, GAMES, WIKI_EN
from sources import WATCH_GAMES, YOUTUBE

TAG_KO = {"二次元": "2차원", "美少女": "미소녀", "乙女": "여성향", "偶像": "아이돌", "国漫": "중국 애니", "漫改": "만화 원작", "卡牌": "카드", "养成": "육성",
          "开放世界": "오픈월드", "动作": "액션", "角色扮演": "RPG", "射击": "슈팅", "策略": "전략", "冒险": "어드벤처", "少前": "소녀전선", "模拟经营": "경영",
          "侦探": "탐정", "像素": "도트", "日系": "일본풍", "动漫": "애니", "回合制": "턴제", "战棋": "전략 시뮬", "放置": "방치형", "休闲": "캐주얼", "音乐": "리듬",
          "恋爱": "연애", "大世界": "오픈월드", "科幻": "SF", "幻想": "판타지", "女性向": "여성향", "剧情": "스토리", "格斗": "격투", "竞技": "대전",
          "多人联机": "멀티플레이", "多人": "멀티", "联机": "협동", "库洛游戏": "쿠로게임즈", "多人动作": "멀티 액션", "诡秘之主": "궤비지주", "摩托车": "바이크",
          "舰娘": "함선 소녀", "首发": "독점 출시", "高画质": "고화질", "自走棋": "오토체스", "动作角色扮演": "액션 RPG", "解谜": "퍼즐", "三消": "3매치",
          "肉鸽": "로그라이크", "Roguelike": "로그라이크", "塔防": "타워 디펜스", "音游": "리듬", "沙盒": "샌드박스", "生存": "서바이벌", "末日": "아포칼립스",
          "武侠": "무협", "仙侠": "선협", "国风": "중국풍", "治愈": "힐링", "可爱": "귀여움", "Q版": "SD", "3D": "3D", "2D": "2D", "单机": "싱글", "MMO": "MMO",
          "MMORPG": "MMORPG", "ARPG": "액션 RPG", "SLG": "전략", "TPS": "TPS", "FPS": "FPS", "赛车": "레이싱", "换装": "코디", "恋爱模拟": "연애 시뮬",
          "视觉小说": "비주얼 노블", "文字": "텍스트", "推理": "추리", "悬疑": "미스터리", "恐怖": "호러", "机甲": "메카", "魔幻": "판타지", "奇幻": "판타지",
          "收集": "수집", "首发": "첫 출시", "新版本更新": "신규 버전 업데이트", "预下载": "사전 다운로드", "公测": "정식 출시", "测试": "테스트", "上线": "출시", "预约": "사전 예약", "社交": "소셜", "女性": "여성향", "男性向": "남성향", "宠物": "펫", "钓鱼": "낚시", "跑酷": "러닝", "弹幕": "탄막", "横版": "횡스크롤"}


def tag_ko(tags) -> str:
    """Korean tag list; tags without a Korean entry are left out so no Chinese text shows."""
    return ", ".join(dict.fromkeys(TAG_KO.get(t) or t for t in tags if t in TAG_KO or (t and not re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", t))))
LANG = {"KR": "ko", "JP": "ja", "CN": "zh-CN", "TW": "zh-TW", "GL": "en", "US": "en"}

# Game / IP names: original -> Korean official name. Applied before translation so names stay correct.
GLOSSARY = {
    "フリュー": "후류", "FuRyu": "후류",
    "サザビー": "사자비", "ドッカ〜ン": "돗카~앙", "どっか〜ん": "돗카~앙", "库洛游戏": "쿠로게임즈",
    "阴阳师": "음양사", "陰陽師": "음양사", "狼人杀": "늑대인간 게임",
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
    "ゲームフリーク": "게임프리크", "任天堂": "닌텐도", "株式会社ポケモン": "주식회사 포켓몬", "スクウェア・エニックス": "스퀘어 에닉스", "スクエニ": "스퀘어 에닉스",
    "バンダイナムコ": "반다이남코", "カプコン": "캡콤", "コナミ": "코나미", "セガ": "세가", "アトラス": "아틀러스", "サイゲームス": "사이게임즈", "ブシロード": "부시로드",
    "アニプレックス": "애니플렉스", "グッドスマイルカンパニー": "굿스마일 컴퍼니", "コトブキヤ": "코토부키야", "ねんどろいど": "넨도로이드", "一番くじ": "이치방쿠지",
    "アニメイト": "애니메이트", "ホヨバース": "호요버스", "雨のちハレ女": "비 온 뒤 맑은 소녀", "鳴潮": "명조", "ガンホー": "겅호", "コーエーテクモ": "코에이 테크모",
    "モンスターハンター": "몬스터 헌터", "ポケモン": "포켓몬", "ポケットモンスター": "포켓몬스터", "ニンテンドースイッチ": "닌텐도 스위치",
    "インフィニティニキ": "인피니티 니키", "无限暖暖": "인피니티 니키", "恋与深空": "러브 앤 딥스페이스", "女神异闻录：夜幕魅影": "페르소나5: 더 팬텀 X",
}
POSTFIX = {"MIRESI": "미래시", "플류": "후류", "후류우": "후류", "말딸": "우마무스메", "캐라": "캐릭터", "코라보": "콜라보", "아프데": "업데이트", "실장": "추가", "존나게": "존 제로", "시크릿 이벤트": "이벤트",
           "상반!": "출시!", "게임 괴물": "게임프리크", "게임괴물": "게임프리크", "몽한": "몬헌", "온라인 상태": "출시", "릴리스": "출시", "전송 개시": "서비스 개시", "배신 개시": "서비스 개시", "배신": "서비스", "의상!": "추가!", "피겨화": "피규어화", "피겨": "피규어", "가챠": "뽑기"}

# Feeds whose whole output is subculture (no keyword check needed)
SUB_FEEDS = {"アニメ!アニメ!", "Crunchyroll", "Anime Corner", "MoguLive", "hololive", "QooApp", "TapTap"}
SUB_URL_HINTS = ("ruliweb.com/news/board/1004",)

# Google News results are kept only from these publishers (fixed source list)
TRUSTED = (
    # JP game / anime / hobby
    "famitsu.com", "4gamer.net", "inside-games.jp", "automaton-media.com", "dengekionline.com", "news.denfaminicogamer.jp", "gamer.ne.jp",
    "animeanime.jp", "natalie.mu", "animatetimes.com", "gamespark.jp", "prtimes.jp", "collabo-cafe.com", "hobby.watch.impress.co.jp",
    "game.watch.impress.co.jp", "hobby.dengeki.com", "figsoku.net", "hobbyjapan.co.jp", "news.walkerplus.com", "mantan-web.jp", "anime.eiga.com",
    "oricon.co.jp", "gamebiz.jp", "mogura.vr.com", "moguravr.com", "appbank.net", "goodsmile.com", "shop.hololivepro.com", "nijisanji-store.com", "yostar.store", "alter-web.jp", "1kuji.com", "aniplexplus.com", "kotobukiya.co.jp", "kotobukiya.co.jp",
    "amiami.jp", "amiami.com", "miyoushe.com", "shop.yostar.co.jp", "bushiroad-store.com", "kurobbs.com", "store.gryphline.com", "skland.com", "artplex.co.kr", "movic.jp", "goodsmile.com", "furyu.jp", "bandai.co.jp", "1kuji.com", "akiba-souken.com", "animageplus.jp", "spice.eplus.jp", "webnewtype.com", "cinematoday.jp",
    # KR
    "youtube.com", "inven.co.kr", "gamemeca.com", "gameple.co.kr", "gametoc.co.kr", "thisisgame.com", "ruliweb.com", "hoyoverse.com", "game.naver.com", "steampowered.com", "onstove.com", "netmarble.com", "forum.nexon.com", "bluearchive.jp", "news.fate-go.jp", "bang-dream.bushimo.jp", "umamusume.jp", "pjsekai.sega.jp", "nppa.gov.cn", "gcores.com", "yystv.cn",
    # CN / TW
    "17173.com", "gamelook.com.cn", "youxituoluo.com", "chuapp.com", "gcores.com", "taptap.cn", "biligame.com", "bilibili.com", "news.gamersky.com",
    "gnn.gamer.com.tw", "gamer.com.tw", "3dmgame.com", "gamersky.com", "4gamers.com.tw", "toy-people.com", "qooapp.com",
    # EN
    "siliconera.com", "gematsu.com", "crunchyroll.com", "animecorner.me", "animenewsnetwork.com", "automaton-media.com",
)


def trusted_domain(d: str) -> bool:
    d = (d or "").lower()
    return any(d == t or d.endswith("." + t) for t in TRUSTED)


HANGUL = re.compile(r"[\uac00-\ud7a3]")


def _is_ascii(w: str) -> bool:
    return all(ord(c) < 128 for c in w)


# Game dictionary -> glossary (JP/CN alias -> Korean name) and keyword sets
for _g in GAMES:
    for _a in _g[1:]:
        if not _is_ascii(_a) and not HANGUL.search(_a) and len(_a) >= 2:
            GLOSSARY.setdefault(_a, _g[0])
ABBR = {"崩铁": "붕괴: 스타레일", "星铁": "붕괴: 스타레일", "绝区": "젠레스 존 제로", "鸣潮": "명조", "方舟": "명일방주", "碧蓝档案": "블루 아카이브", "蔚蓝档案": "블루 아카이브",
        "碧蓝航线": "벽람항로", "少前2": "소녀전선2", "少前": "소녀전선", "尘白": "스노우브레이크", "无期迷途": "무기미도", "战双": "퍼니싱: 그레이 레이븐", "重返未来": "리버스: 1999",
        "恋与深空": "러브 앤 딥스페이스", "无限暖暖": "인피니티 니키", "异环": "이환", "终末地": "엔드필드", "米哈游": "미호요", "鹰角": "하이퍼그리프", "库洛": "쿠로 게임즈",
        "スタレ": "스타레일", "ブルアカ": "블루 아카이브", "グラブル": "그랑블루 판타지", "プリコネ": "프린세스 커넥트", "ウマ娘": "우마무스메", "プロセカ": "프로젝트 세카이",
        "デレステ": "데레스테", "シャニマス": "샤니마스", "学マス": "학원 아이돌마스터", "ヘブバン": "헤븐 번즈 레드", "メガニケ": "승리의 여신: 니케", "アズレン": "벽람항로",
        "アークナイツ": "명일방주", "エンドフィールド": "엔드필드", "鳴潮": "명조", "ゼンゼロ": "젠레스 존 제로", "原神": "원신", "モンスト": "몬스터 스트라이크", "パズドラ": "퍼즐앤드래곤",
        "モンハンNow": "몬헌 나우", "モンハン": "몬헌", "ポケポケ": "포켓몬 카드 게임 포켓", "アイマス": "아이돌마스터", "あんスタ": "앙상블 스타즈", "まどマギ": "마법소녀 마도카☆마기카"}
TERMS = {"知更鸟": "로빈", "流萤": "반디", "黄泉": "황천", "砂金": "어벤츄린", "飞霄": "비소", "大黑塔": "마담 헤르타", "遐蝶": "캐스토리스", "白厄": "파이논",
        "上线": "출시", "开服": "서버 오픈", "公测": "정식 출시", "定档": "출시일 확정", "首曝": "최초 공개", "预约": "사전예약", "预下载": "사전 다운로드", "测试": "테스트",
        "版本": "버전", "卡池": "픽업", "限定": "한정", "免费领": "무료 획득", "S级": "S급", "A级": "A급", "登录": "로그인", "签到": "출석", "皮肤": "스킨", "新角色": "신규 캐릭터",
        "アプデ": "업데이트", "实装": "추가", "実装": "추가", "复刻": "복각", "復刻": "복각", "联动": "콜라보", "コラボ": "콜라보", "前瞻": "사전 방송", "生放送": "생방송", "周年": "주년"}
for _k, _v in ABBR.items():
    GLOSSARY.setdefault(_k, _v)
_kw = set()
for _g in GAMES:
    _kw.update(_g)
for _ch in YOUTUBE:
    _kw.add(re.sub(r"\s*\(.*?\)", "", _ch["name"]).strip())
_kw |= set(COMPANIES) | set(WIKI_EN) | set(WATCH_GAMES) | set(GLOSSARY) | set(GLOSSARY.values())
STRONG_WORDS = [
    "서브컬쳐", "서브컬처", "수집형", "미소녀", "버튜버", "가챠", "라노벨", "애니풍", "2차원", "블아", "명방", "프세카", "페그오",
    "美少女", "二次元", "ガチャ", "ライトノベル", "ラノベ", "Vtuber", "VTuber", "Vチューバー", "バーチャルYouTuber", "魔法少女", "ソシャゲ", "ギャルゲー",
    "美少女ゲーム", "ノベルゲーム", "ビジュアルノベル", "ギャルゲ", "乙女ゲーム", "恋愛ADV", "推理ADV", "議論アドベンチャー", "アドベンチャーゲーム", "ADV",
    "ブシロード", "Acacia", "Alliance Arts", "ニトロプラス", "TYPE-MOON", "Key作品", "日本一ソフトウェア", "コンパイルハート", "アイディアファクトリー", "オトメイト",
    "スパイク・チュンソフト", "ガスト", "角川ゲームス", "KADOKAWA Game", "フリュー", "Yostar", "ヨースター", "アニプレックス", "アトラス",
    "TCG", "トレーディングカードゲーム", "カードゲーム", "デジタルカードゲーム", "아드벤처", "비주얼 노벨", "미연시", "乙女游戏", "视觉小说", "galgame",
    "모에", "의인화", "萌え", "擬人化", "にじさんじ", "VOLTACTION", "magical girl", "otome", "gacha", "waifu", "light novel", "visual novel", "anime-style", "抽卡", "动漫", "国漫", "番剧",
]
_kw |= set(STRONG_WORDS)
for _k, _v in TERMS.items():  # generic words: glossary only, never subculture keywords
    GLOSSARY.setdefault(_k, _v)
EXTRA_KW: set = set()  # filled at runtime (TapTap 二次元 titles)


def _compile(words):
    asc = sorted({w for w in words if w and _is_ascii(w) and len(w) >= 3}, key=len, reverse=True)
    cjk = sorted({w.lower() for w in words if w and not _is_ascii(w) and len(w) >= 2}, key=len, reverse=True)
    rx = re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(re.escape(w) for w in asc) + r")(?![A-Za-z0-9])", re.I) if asc else None
    return rx, cjk


_RX, _CJK = _compile(_kw)


NEWISH = {g[0] for g in DEV_GAMES}


def register_games(entries) -> int:
    """Add auto-discovered games ([korean name, alias...]) to the dictionary used for tagging, glossary and relevance."""
    known = {a.lower() for g in GAMES for a in g}
    n = 0
    for e in entries:
        e = [a for a in e if a and 2 <= len(a) <= 40]
        if not e or e[0].lower() in known or any(a in EXCLUDED or re.search(r"킹스 ?레이드|King'?s ?Raid|스타 ?리프|STAR LEAP|하이큐|Haikyu", a, re.I) for a in e):
            continue
        GAMES.append(e)
        NEWISH.add(e[0])
        known.update(a.lower() for a in e)
        for a in e[1:]:
            if not _is_ascii(a) and not HANGUL.search(a):
                GLOSSARY.setdefault(a, e[0])
        n += 1
    if n:
        add_runtime_keywords([a for e in entries for a in e])
    return n


def add_runtime_keywords(words):
    global _RX, _CJK
    EXTRA_KW.update(w for w in words if w)
    _RX, _CJK = _compile(_kw | EXTRA_KW)


def mentions_game(text: str) -> bool:
    low = text.lower()
    return bool(_RX and _RX.search(text)) or any(w in low for w in _CJK)


BLACK = [w.lower() for w in [
    "仮面ライダー", "가면라이더", "ウルトラマン", "울트라맨", "スーパー戦隊", "슈퍼전대", "슈퍼 전대", "特撮", "특촬", "ゴジラ", "고질라", "godzilla",
    "kamen rider", "ultraman", "牙狼", "メタルヒーロー", "假面骑士", "奥特曼",
    "점검", "출석", "할인", "세일", "핫딜", "セール", "値下げ", "メンテナンス", "sale", "discount", "deal", "% off", "bundle",
    "그래픽카드", "gpu", "cpu", "모니터", "노트북", "스마트폰 출시", "ssd", "グラボ", "ゲーミングpc",
    "뽀로로", "핑크퐁", "아기상어", "웹툰", "고포류", "포커", "맞고", "바카라", "카지노", "축구", "야구", "fifa", "efootball", "골프", "농구", "nba",
    "eスポーツ大会結果", "競馬", "パチンコ", "パチスロ", "スロット",
    "포코피아", "ポコピア", "pokopia", "pokémon pokopia", "천마", "무협", "武侠", "云游戏", "雲遊戲", "클라우드 게임", "クラウドゲーム", "免安装", "앵그리버드", "angry birds", "愤怒的小鸟", "アングリーバード", "spades", "solitaire", "솔리테어", "nfl", "monopoly", "모노폴리", "roblox", "로블록스", "fortnite festival",
    "どこで見れる", "見放題", "どこで見られる", "グラビア", "子供用", "キッズ", "xr kaigi", "メタバース", "where to watch", "where to stream",
]]
ANIME_FEEDS = {"アニメ!アニメ!", "Crunchyroll", "Anime Corner"}
ANI_CORE = r"アニメ化|TVアニメ|新作アニメ|放送開始|放送決定|放送日|配信開始|劇場版|映画化|特報|PV|ティザー|キービジュアル|キャスト|声優|主題歌|[0-9０-９]期|第[0-9０-９]+期|続編|anime|season|premiere|trailer|teaser|cast|adaptation|announced|visual|theme song|film"
MERCH_RE = r"グッズ|ぬいぐるみ|ケース|カプセルトイ|ガシャポン|ガチャガチャ|プライズ|ビスケット|スナック|ウエハース|アパレル|コラボカフェ|メガネ|アイウェア|ステッカー|フィギュア|プラモ|くじ|文具|ボトル|mug|merch|figure|plush|manga to add|vote:|live-action"
VT_RE = r"VTuber|Vtuber|Vチューバー|バーチャル|ホロライブ|にじさんじ|hololive|nijisanji|버튜버|홀로라이브|니지산지"

# Offline events (subculture / game): shows, conventions, fan events, concerts, pop-ups, exhibitions
EVENT_RE = (r"AGF|アニメジャパン|AnimeJapan|애니메 ?재팬|ジャンプフェスタ|Jump ?Festa|점프 ?페스타|東京ゲームショウ|도쿄 ?게임 ?쇼|\bTGS\b|G-?STAR|지스타|코믹월드|"
            r"コミケ|コミックマーケット|Comiket|코미케|일러스타 ?페스|ワンフェス|ワンダーフェスティバル|원더 ?페스티벌|WonFes|BitSummit|ChinaJoy|차이나조이|"
            r"Bilibili ?World|BilibiliWorld|BW20\d\d|萤火虫|漫展|Anime ?Expo|\bPAX\b|gamescom|게임스컴|ニコニコ超会議|超会議|オンリーイベント|"
            r"오프라인 ?(행사|이벤트|팬)|팬 ?미팅|팬 ?페스|팬 ?콘서트|팬 ?페스티벌|ファンフェス|ファンミーティング|ファン感謝祭|感謝祭|リアルイベント|オフラインイベント|"
            r"ライブツアー|ワンマンライブ|콘서트|오케스트라|オーケストラ|コンサート|팝업 ?스토어|ポップアップ ?(ストア|ショップ)|POP ?UP ?(STORE|SHOP)|"
            r"原画展|展示会|전시회|원화전|체험회|試遊会|쇼케이스|ショーケース|博览会|嘉年华|线下活动|见面会|快闪店|演唱会|音乐会|서브컬처 ?페스|애니 ?페스|게임 ?페스티벌|"
            r"부스 ?(운영|참가|출전)|ブース出展|出展決定")
EVENT_GENERIC = r"개최 ?(확정|결정)|開催決定|開催概要|행사 개최|イベント開催|活动举办"
# "Must-see" news: launches, major updates, big events, big issues
ANIME_REVEAL = r"애니(메이션)?화|アニメ化|劇場版|극장판|动画化|TV ?애니|TVアニメ|anime adaptation"
MUST_MINOR = r"설명|모아보기|미리보기|OST|사운드트랙|サントラ|기원|픽업|ピックアップ|卡池|복각|復刻|웹 ?이벤트|웹이벤트|배경화면|壁紙|이벤트 안내|이벤트 알림|코스튬|스킨|패키지|쿠폰|확률|점검|패치 ?안내|보상|당첨|결과|굿즈|グッズ|판매|販売|최신 버전|클라이언트|부스|ブース|굿즈샵|출전|참가 안내"
MUST_ANNIV_KIND = r"업데이트|기념|이벤트|방송|페스|축제|콘서트|アップデート|記念|イベント|生放送|フェス|更新|活动|直播|前瞻|update|celebrat|stream|fes"
BIG_EVENT = r"AGF ?20\d\d|애니메 ?재팬|アニメジャパン|AnimeJapan|ジャンプフェスタ|東京ゲームショウ|TGS ?20|G-?STAR|지스타|コミケ|Comiket|코미케|ワンフェス|ChinaJoy|Bilibili ?World|BW ?20\d\d|게임스컴|gamescom|Anime ?Expo|일러스타 ?페스|코믹월드"
OWN_EVENT = r"페스티벌|팬 ?미팅|팬미팅|오프라인 ?(행사|이벤트)|콘서트|단독 ?(부스|행사)|フェス(?!タ)|ファンミーティング|ライブ ?(開催|決定)|オーケストラ|嘉年华|音乐会|线下|fan ?meeting|concert|festival|orchestra"
MUST_LAUNCH = r"출시일|정식 ?출시|정식 ?서비스|그랜드 ?오픈|사전 ?다운로드|서비스 ?개시|配信日決定|配信開始|リリース日|正式サービス|サービス開始|事前ダウンロード|公测|上线时间|定档|首发|release date|launches|out now"
MUST_REVEAL = r"신작 ?(발표|공개)|최초 ?공개|新作発表|新作.*発表|首曝|애니(메이션)?화 ?결정|アニメ化決定|続編.*決定|劇場版.*決定|announced"
MUST_UPD = r"\d\.\d+ ?버전.{0,30}(업데이트|특별 ?방송|예고)|버전 ?업데이트 ?(안내|공지|예고)|(Ver\.? ?\d[\d.]*|バージョン ?\d[\d.]*).{0,20}(アップデート|update)|\d\.\d+ ?版本.{0,10}(更新|前瞻)|대규모 ?업데이트|大型アップデート|大型更新|신규 ?(시즌|챕터|지역|스토리)|新章|新地图|버전 ?특별 ?방송|특별 ?방송 ?예고|前瞻特别节目|生放送.{0,6}(決定|告知|配信)"
MUST_ISSUE = r"서비스 ?종료|섭종|운영 ?종료|サービス終了|配信終了|停服|停运|end of service|shutting down|소송|訴訟|起诉|lawsuit|분쟁|纠纷|사과문|공식 ?사과|謝罪|道歉|환불|返金|退款|불매|보이콧|트럭 ?시위|炎上|대규모 ?논란"


GOODS_SUB = (r"アニメ|애니|ゲーム|게임|VTuber|버튜버|ホロライブ|にじさんじ|初音ミク|하츠네 미쿠|ミク|ボカロ|보컬로이드|美少女|미소녀|キャラ|캐릭터|イラスト|일러스트|"
             r"ねんどろいど|넨도로이드|figma|POP UP PARADE|プライズ|프라이즈|一番くじ|제일복권|コラボ|콜라보|原作|원작|劇場版|극장판|二次元|动漫|手办|周边")
GOODS_NONSUB = (r"DC ?コミック|DC 코믹스|マーベル|Marvel|마블|スター・ウォーズ|스타워즈|Star Wars|トランスフォーマー|트랜스포머|たまごっち|다마고치|"
                r"ミニカー|미니카|鉄道|プラレール|トミカ|토미카|リカちゃん|シルバニア|실바니안|メタル|메탈 카드|LEGO|레고|ディズニー|디즈니|サンリオ|산리오|"
                r"スーパーマン|슈퍼맨|バットマン|배트맨|スパイダーマン|스파이더맨|ゴジラ|고질라|ウルトラマン|울트라맨|仮面ライダー|가면라이더|戦隊|전대|"
                r"トイ・ストーリー|ピクサー|Pixar|Mrs\. ?GREEN APPLE|サラブレッド|競馬|아이돌 그룹|K-?POP|チェゴシム|ミッフィー|スヌーピー|リラックマ|すみっコ")
NOT_MUST = r"다시보기|준비 완료|앞으로 \d+일|D-\d+|가이드|튜닝|축전 공개|고찰|팬들|반응|요약|정리|분석|인터뷰|대담|리포트|리뷰|매출|순위|랭킹|セルラン|インタビュー|対談|レポート|レビュー|ランキング|分析|采访|评测|排行|销量|interview|review|ranking|analysis"


def importance(title: str, cat: str, official: bool = False, n_src: int = 1, game: str = "") -> int:
    """3 = must-see: a new game revealed for the first time, a major issue, an anniversary update, a big offline event,
    a big update (new version / special program / new chapter / launch of a tracked game). 2 = notable, 1 = normal."""
    t = title
    if re.search(NOT_MUST, t, re.I) or cat == "gds":
        return 2 if n_src >= 3 else 1
    is_game = bool(game) and game not in ANIME_NAMES
    tracked = is_game and game in TRACKED
    minor = re.search(MUST_MINOR, t, re.I)
    # 1) a new game shown for the first time (not anime adaptations)
    if re.search(MUST_REVEAL, t, re.I) and not re.search(ANIME_REVEAL, t, re.I) and cat != "ani":
        return 3
    # 2) major issues (disputes, end of service, lawsuits, boycotts)
    if cat == "iss" and re.search(MUST_ISSUE, t, re.I) and (is_game or n_src >= 2):
        return 3
    if is_game and not minor:
        # 3) anniversary updates / programs
        if re.search(r"\d+ ?주년|\d+ ?周年|\d+(st|nd|rd|th) ?anniversary|\d+\.5 ?주년|半周年|반주년", t, re.I) and re.search(MUST_ANNIV_KIND, t, re.I):
            return 3
        # 5) big updates: version update notice / special program / new chapter, launch of a tracked game
        if re.search(MUST_UPD, t, re.I) and (official or tracked):
            return 3
        if re.search(MUST_LAUNCH, t, re.I) and (official or tracked) and not re.search(r"연기|延期|推迟|혜택|모음|iOS|안드로이드|체험판|体験版|試玩|demo|테스트|テスト|测试|β", t, re.I):
            return 3
    # 4) big offline events: the event itself or a game's own festival / concert (not every booth preview)
    if cat == "off" and not minor:
        if re.search(BIG_EVENT, t, re.I) and not is_game:
            return 3
        if is_game and (official or n_src >= 2) and re.search(OWN_EVENT, t, re.I):
            return 3
    if re.search(ANIME_REVEAL, t, re.I) or n_src >= 3 or re.search(HOT2, t, re.I):
        return 2
    return 1


# Issues = disputes / controversies / service trouble (not rankings or sales)
ISSUE_RE = (r"논란|분쟁|갈등|소송|고소|고발|법적 대응|가처분|(?<!연기 )(?<!지연 )사과문|공식 사과|해명|환불|보상 요구|불매|보이콧|트럭 시위|트럭|항의|규탄|성명|"
            r"서비스 종료|섭종|운영 중단|운영 종료|판호|제재|징계|정지 처분|해고|구조조정|권고사직|임금 체불|노조|파업|표절|도용|저작권 침해|"
            r"AI 사용|AI 일러스트|확률 조작|확률 논란|핵 |불법 프로그램|롤백|먹튀|폐업|인수|매각|철수|"
            r"炎上|騒動|(?<!延期の)(?<!延期に関する)謝罪|返金|訴訟|提訴|サービス終了|配信終了|運営終了|不正|規約違反|盗作|"
            r"争议|道歉|维权|退款|起诉|诉讼|纠纷|停服|停运|裁员|欠薪|抄袭|"
            r"controvers|apolog|refund|lawsuit|sued|layoff|backlash|boycott|end of service|shutting down|plagiar|dispute")
CAT_RULES = [
    ("iss", ISSUE_RE),
    ("new", r"発売日|発売決定|体験版|デモ版|デモ配信|Steamページ|ウィッシュリスト|신작|사전예약|사전등록|출시일|출시|론칭|정식 서비스|CBT|베타|테스트|최초 공개|발표|新作|事前登録|リリース|配信開始|配信日|正式サービス|発表|β|テスト|首曝|上线|预约|测试|公测|announce|launch|pre-?regist|release date|beta|reveal|playtest"),
    ("ani", r"애니|버튜버|VTuber|ホロライブ|にじさんじ|アニメ|声優|ライブ配信|anime|漫画|만화|라노벨|ラノベ|ライトノベル|manga|light novel|番剧|动画"),
    ("evt", r"콜라보|굿즈|행사|카페|팝업|전시|コラボ|グッズ|展示|ポップアップ|フェア|cafe|collab|merch|exhibition|AGF|코믹월드|コミケ|联动|周边|漫展"),
]
HOT3 = r"출시일|정식 출시|사전등록 시작|사전예약 시작|신작 발표|최초 공개|서비스 종료|配信日決定|リリース日|正式サービス開始|事前登録開始|新作発表|サービス終了|首曝|定档|上线时间|release date|launches|announced|shutting down|end of service"
HOT2 = r"测试|首测|생방송|주년|픽업|PV|트레일러|티저|CBT|테스트|업데이트 예고|논란|生放送|周年|ピックアップ|ティザー|トレーラー|PV公開|テスト|アップデート|直播|周年|pv|trailer|teaser|livestream|anniversary|beta|controvers"
CBT_RE = r"CBT|OBT|FGT|베타|테스트 모집|테스터|クローズドβ|βテスト|ネットワークテスト|テスト参加|测试|删档|不删档|playtest|closed beta|beta test"
LABELS = [(r"출시|発売|配信開始|リリース|上线|launch|release", "출시"), (r"생방송|生放送|直播|livestream|stream", "생방송"),
          (r"테스트|CBT|テスト|测试|beta|β", "테스트"), (r"업데이트|アップデート|更新|update", "업데이트"),
          (r"이벤트|イベント|活动|event", "이벤트"), (r"사전|事前|预约|pre-?regist", "사전등록")]


GOODS_FEEDS = {"フィギュア速報", "Hobby Watch", "電撃ホビー", "FuRyu", "インサイド グッズ"}
GOODS_RE = r"グッズ|フィギュア|ねんどろいど|figma|ぬいぐるみ|ぬい|プライズ|一番くじ|くじ|アクスタ|アクリルスタンド|缶バッジ|タペストリー|抱き枕|予約開始|受注|発売決定|スケール|POP UP PARADE|굿즈|피규어|넨도로이드|아크릴|인형|figure|nendoroid|plush|merch|scale figure|周边|手办|谷子|吧唧"
ANINEW_RE = r"アニメ化|放送決定|放送開始|公開決定|新作アニメ|新連載|連載開始|第1巻|1巻発売|애니화|애니메이션화|신작 애니|신연재|动画化|定档|新番|anime adaptation|new anime"
GUIDE_DOMAINS = ("appmedia.jp", "game8.jp", "gamewith.jp", "altema.jp", "kamigame.jp", "gamerch.com", "wikiwiki.jp", "seesaawiki.jp", "game-i.daa.jp", "dotgg.gg", "prydwen.gg")
GUIDE_RE = r"활용 가이드|육성 가이드|공략 가이드|^\[정보\]|いつ[開実始]|されるか|される[？?]|実装予定キャラ|予想|予測|育成要素|優先度|まとめ|徹底解説|やり方|入手方法|우선도|육성 요소|정리|공략법|예상|攻略|ランキング｜|最強|おすすめ|とは｜|まとめ｜|マップナビ|リセマラ|評価|公略|공략|티어|리세마라|추천 캐릭|최강|덱 추천|tier list|guide|best team|攻略站"
WORK_RE = r"《|『|動畫|動漫|遊戲|手遊|二次元|anime|game|manga|アニメ|ゲーム|漫画|マンガ|애니|게임|만화|VTuber|ホロライブ|にじさんじ"
FIG_RE = r"フィギュア|ねんどろいど|figma|プライズ|一番くじ|スケールフィギュア|POP UP PARADE|アクスタ|アクリルスタンド|피규어|넨도로이드|figure|nendoroid"
COLLAB_RE = r"聯動|聯名|联名|collaboration|コラボ|×|✕|タイアップ|コラボカフェ|콜라보|컬래버|협업|联动|collab|crossover|tie-in"
KIDS_RE = r"ハリー・ポッター|Harry Potter|해리 포터|ディズニー|ピクサー|絵本|ノンタン|그림책|논탄|しまじろう|トミカ|プラレール|ミッフィー|信用卡|クレジットカード|신용카드|スヌーピー|PEANUTS|サンリオ|ハローキティ|ディズニー|スター・ウォーズ|ちいかわ|すみっコ|リラックマ|アンパンマン|뽀로로|핑크퐁|산리오|짱구|snoopy|sanrio|disney|star wars"


def is_sub(it: dict) -> bool:
    title = it["title"]
    t = (title + " " + it.get("text", "")).lower()
    if any(b in t for b in BLACK) or re.search(KIDS_RE, title, re.I):
        return False
    if it.get("gq") == "upd":  # per-game update search: keep when the title names a known (non-anime) game
        return mentions_game(title) and not re.search(GOODS_RE + "|" + GUIDE_RE, title, re.I)
    if it.get("gn") and BIG_EVENT_RE.search(title):
        return True  # news about a big show (코믹월드, 코미케, AGF ...)
    if it.get("gn") and re.search(ANINEW_RE, title, re.I):
        return mentions_game(title)  # anime adaptation / new series of a known work only
    if it.get("gn"):  # Google News goods/collab search: figure/prize words, or goods/collab about a known game
        if re.search(FIG_RE, title, re.I):
            return True
        if re.search(COLLAB_RE, title, re.I) and re.search(WORK_RE, title, re.I):
            return mentions_game(title)  # collab of a known game / anime work only
        return bool(re.search(GOODS_RE + "|" + COLLAB_RE, title, re.I)) and mentions_game(title)
    if it["src"] == "PR TIMES":  # all press releases: keep goods/collab/anime-game announcements about a known work
        tt = title + " " + it.get("text", "")[:200]
        return bool(re.search(GOODS_RE + "|" + COLLAB_RE + "|" + ANI_CORE + "|事前登録|リリース|配信開始|生放送", title, re.I)) and \
            (mentions_game(tt) or bool(re.search(r"ゲーム|게임|VTuber|ホロライブ|にじさんじ", title)))
    if it["src"] == "コラボカフェ":  # cafe / pop-up / book news: known works only (no Pingu, no manga volumes of unknown series)
        return mentions_game(title)
    if it["src"] in GOODS_FEEDS:
        return bool(re.search(GOODS_RE, title, re.I)) or mentions_game(title)
    if it["src"] == "MoguLive":  # also covers VR/XR; keep only VTuber news
        return bool(re.search(VT_RE, title, re.I))
    if it["src"] in ANIME_FEEDS:  # anime production news, anime goods and collabs
        return bool(re.search(ANI_CORE + "|" + GOODS_RE + "|" + COLLAB_RE, title, re.I)) and not re.search(r"manga to add|vote:|live-action", title, re.I)
    if it["src"].startswith("루리웹"):  # mixed board: game/subculture titles only (drops IT/politics news)
        return bool(mentions_game(title) or re.search(ANI_CORE + "|" + VT_RE, title, re.I))
    if it["src"] in SUB_FEEDS or any(h in it.get("feed_url", "") for h in SUB_URL_HINTS):
        return True
    if it["src"] in NONGAME_SRC:  # general entertainment media: a known work must be named
        return mentions_game(title)
    return mentions_game(title + " " + it.get("text", "")[:300]) or bool(re.search(r"TVアニメ|アニメ[「『]|TV ?애니메이션|애니메이션 [「『\"]|劇場版|극장판|动画|anime series", title, re.I))


# ---------- summary: clean, sentence-cut extract ----------
BOILER = [r"The post .*? appeared first on .*$", r"(続きを読む|続きはこちら|全文を読む|Read more|Continue reading|阅读全文|더보기|기사 원문|원문 보기).*$",
          r"\(c\)\s?.*$", r"©.*$", r"Copyright.*$", r"【画像】|【写真】|\[画像\]|画像はこちら|写真提供.*?[。\s]", r"^\s*(>>|>|■|●|◆|・|-|\*)+\s*",
          r"\[[^\]]{0,80}\]\s*$", r"関連記事.*$", r"「[^」]{1,20}」\s?(で|に|から)見る", r"「[^」]{1,20}」\s?(으로|로|에서)\s?본다", r"\b\d{6,}\b", r"(「[^」]{1,15}」\s*){2,}", r"^\d{1,2}(時|시)\s",
          r"(再販)?予約(開始|受付中?)\s?■?", r"(재판매 )?예약 ?(개시|접수)\s?■?", r"^\d{4}(年|년)\s?\d{1,2}(月|월)\s?\d{1,2}(日|일)\s?",
          r"관련 ?기사.*$", r"▲[^▲]*?\((사진|이미지|자료)\s?(제공|출처)?\s?[:=：][^)]*\)", r"\((사진|이미지|자료)\s?(제공|출처)?\s?[:=：][^)]*\)", r"^\s*\[[^\]]{1,30}\]\s*", r"무단 ?전재.*$", r"ⓒ.*$", r"\S+@\S+\.\S+"]
SENT_END = re.compile(r"(?<=[。！？!?])\s*|(?<=[.!?])\s+|(?<=다\.)\s*|(?<=요\.)\s*|\s*>>\s*")


FILLER = re.compile(r"자세한 (내용|사항|정보|건|것)|자세히|확인해 ?(주세요|주시기|보세요|봐|보자)|확인하세요|확인할 수 있|참고해|참고 바랍|공식 (사이트|홈페이지|X|트위터|카페|라운지)(에서|를|을)|아래(의|와|를)|다음과 같|문의|많은 관심|기대해 ?(주세요|주시기)|기대 바랍|"
                    r"詳しくは|詳細は|チェックして|ご確認|お楽しみに|以下の|详情|请关注|敬请期待|for more|check out|stay tuned|사진=|이미지=|출처=")


def summarize(text: str, title: str = "", n: int = 150) -> str:
    """First meaningful 1-2 full sentences. Never cut mid-sentence (a long first sentence is kept whole up to 260 chars)."""
    s = re.sub(r"\s+", " ", text or "").strip()
    s = re.sub(r"https?://\S+|www\.\S+|\S+\.(com|net|jp|kr|cn)/\S*", " ", s)
    if re.search(r"\bhttps?\b", s):
        return ""
    s = re.sub(r"\s*(>>|■|◆|●)\s*", "。" if re.search(r"[\u3040-\u9fff]", s) else ". ", s).lstrip("。. ")
    for p in BOILER:
        s = re.sub(p, " ", s, flags=re.I).strip()
    s = re.sub(r"\s+", " ", s).strip(" .。,、，")
    if title:  # drop a leading repeat of the title
        t = re.sub(r"\s+", " ", title).strip()
        if t and s.startswith(t):
            s = s[len(t):].lstrip(" :：-—|")
    sents = [x.strip(" ・-") for x in SENT_END.split(s) if x and len(x.strip()) > 4]
    out = ""
    for x in sents:
        if re.fullmatch(r"[\W\d\s]+", x) or (title and x in title) or FILLER.search(x):
            continue
        if not out:
            out = x
        elif len(out) + len(x) + 1 <= n:
            out += (" " if re.search(r"[A-Za-z0-9.]$", out) else "") + x
        else:
            break
        if len(out) >= n * 0.6:
            break
    if len(out) > 260:  # one huge run-on block (no sentence marks): cut at the last clause boundary
        cut = out[:260]
        sp = max(cut.rfind("。"), cut.rfind(". "), cut.rfind("다. "), cut.rfind("、"), cut.rfind("，"), cut.rfind(", "))
        out = cut[:sp + 1].rstrip(" ,、，") if sp > 120 else ""
    return out


def tidy(s: str) -> str:
    """Clean an already-translated summary: drop captions/boilerplate/filler; keep whole sentences only."""
    s = summarize(s, "", 200)
    if len(re.sub(r"[\d\s.,:年月日時시월일년「」『』…]", "", s)) < 12:
        return ""
    s = s.rstrip("…").rstrip()
    if s.endswith(("。", ".", "!", "?", "！", "？", "다", "요", "」", "』", ")")):
        return s
    ends = [m.end() for m in re.finditer(r"[。！？!?]|(?<=[다요])\.|\.(?=\s)", s)]
    return s[:ends[-1]] if ends and ends[-1] > len(s) * 0.35 else s


def join_points(pts: list[str]) -> str:
    """Card summary from key points: one or two whole sentences."""
    pts = [p for p in pts if p and not FILLER.search(p)]
    if not pts:
        return ""
    out = pts[0]
    if len(pts) > 1 and len(out) < 90:
        out += " " + pts[1]
    return out


UPD_RE = (r"アップデート|大型更新|版本更新|新版本|版本前瞻|前瞻特别节目|[Vv]er\.?\s?\d|バージョン\s?\d|업데이트|패치 ?노트|신규 캐릭터|新キャラ|実装|픽업|ピックアップ|"
          r"생방송|生放送|特别节目|新章|新シーズン|새 시즌|시즌 ?\d|周年|주년|周年|patch notes|version \d|\bupdate\b|新卡池|卡池|限定|신규 이벤트 스토리|メインストーリー|메인 스토리")


# content type signals (shared idea with the app's game tab filter)
GAME_EV = re.compile(r"ゲーム|게임|游戏|手游|遊戲|RPG|SLG|アプリ|スマホ|모바일|Steam|스팀|Switch|PS5|PS4|Xbox|PC版|사전 ?등록|사전예약|事前登録|配信開始|"
                     r"ガチャ|가챠|뽑기|픽업|ピックアップ|업데이트|アップデート|版本|公测|测试|CBT|ベータ|베타|クエスト|퀘스트|e스포츠|eスポーツ|gacha|game", re.I)
ANI_EV = re.compile(r"Netflix|넷플릭스|全\d+話|전 ?\d+화|イメージソング|이미지 송|アニメ(?!調|風)|애니메이션(?! ?[풍조])|애니(?!메이션)|anime|劇場版|극장판|映画|영화|ドラマ|드라마|放送|방송 ?(시작|결정|개시|일)|방영|連載|연재|漫画|マンガ|만화|"
                    r"コミックス|코믹스|単行本|단행본|小説|소설|ラノベ|라노벨|声優|성우|VTuber|버튜버|ホロライブ|にじさんじ|홀로라이브|니지산지|番剧|动画|动漫", re.I)
NONGAME_SRC = {"PR TIMES", "コラボカフェ", "ナタリー", "アニメイトタイムズ", "アニメ!アニメ!", "アニメ！アニメ！", "Anime Corner", "Crunchyroll",
               "オリコンニュース", "エンタメ特化型情報メディア スパイス", "アニメージュプラス", "MoguLive", "フィギュア速報", "玩具人 TOY PEOPLE",
               "Hobby Watch", "電撃ホビー", "電撃ホビーウェブ"}
MANGA_EV = re.compile(r"最新刊|最終巻|第\d+巻|최신권|최종권|제\d+권|\d+권 발매|新連載|連載開始|신연재|연재 시작|単行本|단행본|コミックス|코믹스|試し読み|マンガ誌|만화 잡지|コミカライズ|코미컬라이즈", re.I)
VT_NAMES = {"홀로라이브", "니지산지", "홀로라이브 드림즈"}
CAFE_EV = re.compile(r"コラボカフェ|콜라보 ?카페|ポップアップ|팝업|POP ?UP|カフェ|카페|快闪|主题咖啡|コラボグッズ|콜라보 굿즈", re.I)


# Offline events worth listing: big game / subculture shows, plus a tracked game's own fan event / concert
BIG_EVENT_RE = re.compile(r"AGF|애니메이션 ?게임 ?페스티벌|Anime ?Game ?Festival|지스타|G-?STAR|도쿄 ?게임 ?쇼|東京ゲームショウ|\bTGS\b|Tokyo ?Game ?Show|"
                          r"코미케|コミケ|コミックマーケット|Comiket|冬コミ|夏コミ|겨울 ?코미|서울 ?코믹 ?월드|서코|코믹월드|일러스타 ?페스|일코|"
                          r"Anime ?Expo|애니메 ?엑스포|アニメエキスポ|Anime ?NYC|AnimeJapan|애니메 ?재팬|アニメジャパン|Jump ?Festa|점프 ?페스타|ジャンプフェスタ|"
                          r"Bilibili ?World|BW ?20\d\d|빌리빌리 ?월드|비리비리 ?월드|Bilibili ?Macro ?Link|\bBML\b|ChinaJoy|차이나 ?조이|게임스컴|gamescom|"
                          r"ワンフェス|ワンダーフェスティバル|원더 ?페스|WonFes|ニコニコ超会議|超会議|BitSummit|플레이엑스포|PlayX4|The Game Awards", re.I)
FAN_EVENT_RE = re.compile(r"온리전|온리 ?이벤트|オンリー|only ?event|팬 ?페스|ファンフェス|팬 ?미팅|ファンミーティング|페스티벌|フェスティバル|嘉年华|カーニバル|carnival|"
                          r"오케스트라|オーケストラ|콘서트|コンサート|심포니|シンフォニー|交响|音乐会|라이브 ?투어|ライブツアー|오프라인 ?(행사|이벤트)|"
                          r"オフラインイベント|リアルイベント|感謝祭|감사제|\bFes\b|페스\b|展览|전시회", re.I)
TALK_RE = re.compile(r"対談|대담|インタビュー|인터뷰|interview|访谈|专访|座談会|좌담", re.I)
COLLAB_WORD = re.compile(r"聯動|聯名|联名|collaboration|コラボ|タイアップ|콜라보|컬래버|협업|联动|collab|crossover|tie-in", re.I)


def is_collab(t: str) -> bool:
    """A real collaboration: an interview "A × B" or "game × AGF" booth news is not one."""
    if not re.search(COLLAB_RE, t, re.I) or TALK_RE.search(t):
        return False
    return bool(COLLAB_WORD.search(t)) or not BIG_EVENT_RE.search(t)


def fix_cat(x: dict) -> str:
    """Category with content checks: anime / manga / VTuber / cafe news without any game evidence is not game news."""
    cat = x.get("cat") or "upd"
    t = (x.get("title_orig") or "") + " " + (x.get("title") or "")
    game = x.get("game") or ""
    if cat == "off" and x.get("official") and not BIG_EVENT_RE.search(t) and not (FAN_EVENT_RE.search(t) and not CAFE_EV.search(t)):
        return "upd"  # an official in-game notice that merely mentions an event word
    if x.get("official") or x.get("shop") or cat in ("iss", "gds"):
        return cat
    if cat == "off" and not BIG_EVENT_RE.search(t) and not (FAN_EVENT_RE.search(t) and not CAFE_EV.search(t) and game and game not in ANIME_NAMES and game not in VT_NAMES):
        # small events (pop-up stores, cafes, anime screenings) are not 행사: collab / game news / anime instead
        cat = "evt" if (CAFE_EV.search(t) or is_collab(t)) else "upd" if game and game not in ANIME_NAMES else "ani"
    if x.get("src") in NONGAME_SRC and cat in ("upd", "new", "off") and (not game or game in ANIME_NAMES or game in VT_NAMES):
        return "evt" if CAFE_EV.search(t) else "ani"  # entertainment media without a real game is never game news
    has_game = bool(game) and game not in ANIME_NAMES and game not in VT_NAMES and not game.startswith("[") \
        and not (len(game) <= 2 and ANI_EV.search(t))  # short names (e.g. 미타) hit inside people's names
    if cat in ("upd", "new", "off", "evt") and not has_game and MANGA_EV.search(t):
        return "ani"
    if cat in ("upd", "new", "off") and not has_game and not GAME_EV.search(t):
        if CAFE_EV.search(t):
            return "evt"
        if ANI_EV.search(t):
            return "ani"
    return cat


def classify(it: dict) -> dict:
    t = it["title"]
    full = t + " " + it.get("text", "")
    goods = it["src"] in GOODS_FEEDS or bool(re.search(GOODS_RE, t, re.I)) or (it.get("gn") and bool(re.search(FIG_RE, t, re.I)))
    collab = is_collab(t)
    cat = "upd"
    for c, rx in CAT_RULES:
        if re.search(rx, t, re.I):
            cat = c
            break
    else:
        if it["src"] in ANIME_FEEDS | {"MoguLive", "hololive"}:
            cat = "ani"
    is_off = (bool(re.search(EVENT_RE, t, re.I)) or (bool(re.search(EVENT_GENERIC, t)) and not collab and not goods)) and not re.search(r"コラボカフェ|콜라보 ?카페|联名|聯名", t)
    if is_off and cat != "iss":
        cat = "off"
    elif collab:
        cat = "evt"
    elif goods:
        cat = "gds"
    cbt = bool(re.search(CBT_RE, full, re.I))
    ev, label = find_date(full)
    tg = guess_game(t)
    imp = importance(t, cat, game=tg or "")
    upd = is_update(t, tg) and not goods and (it.get("gq") == "upd" or bool(re.search(UPD_RE, t, re.I)))
    cat = fix_cat({"cat": cat, "title": t, "game": tg or "", "official": it.get("_off")})
    return {"cat": cat, "importance": imp, "cbt": cbt, "event_date": ev, "event_label": label, "goods": goods, "collab": collab, "upd": upd,
            "points": [], "game": tg or guess_game(full), "cbt_period": "", "cbt_platform": ""}


ANIME_NAMES = {g[0] for g in ANIME_IPS}
TRACKED = {g[0] for g in GAMES} - ANIME_NAMES  # games we follow (launches / updates of these can be must-see)
UPD_EXCL = (r"AGF|애니메이트|アニメイト|순위|랭킹|ランキング|1위|인터뷰|インタビュー|리뷰|レビュー|체험기|プレイレポ|후기|소감|훌륭|분석|전망|출전|부스|ブース|"
            r"굿즈|グッズ|피규어|フィギュア|만화|コミカライズ|통계|统计|新游|신작 \d+|\d+개의 신규|이용자협회|협회|매출|売上|流水|토크|대담|対談|사원번호|채용|"
            r"카페|カフェ|팝업|ポップアップ|콜라보 카페|전시|展示|콘서트|ライブ|라이브 공연|오케스트라|애니메이션화|アニメ化|코스프레|コスプレ")


def is_update(title: str, game: str = "") -> bool:
    """A real in-game update: names a tracked (non-anime) game in the title, not a guide/ranking/review/event/goods piece."""
    game = game or guess_game(title)
    return bool(game) and game not in ANIME_NAMES and not re.search(GUIDE_RE + "|" + UPD_EXCL, title, re.I)


def guess_game(text: str) -> str:
    """The tracked game named earliest in the text (a new game's own name beats a famous title cited later)."""
    low = text.lower()
    best, pos, blen = "", 10 ** 9, 0
    for g in GAMES:
        for a in g:
            if len(a) < 2:
                continue
            if _is_ascii(a):
                m = re.search(r"(?<![A-Za-z0-9])" + re.escape(a) + r"(?![A-Za-z0-9])", text, re.I)
                i = m.start() if m else -1
            else:
                i = low.find(a.lower())
            if i >= 0:
                # an upcoming / newly found game beats a famous title cited in the same headline ("by the Wuthering Waves team")
                i_ = i - 10 ** 6 if g[0] in NEWISH else i
                if i_ < pos or (i_ == pos and len(a) > blen):  # same spot: the longer name wins (소녀전선2 over 소녀전선)
                    best, pos, blen = g[0], i_, len(a)
    return best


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

_GKEYS: list = []


def _apply_glossary(s: str) -> str:
    """Swap known names for tokens the translator leaves alone (ZZG<n>Q); _restore puts the Korean names back."""
    global _GKEYS
    if len(_GKEYS) != len(GLOSSARY):
        _GKEYS = sorted(GLOSSARY, key=len, reverse=True)
    for k in _GKEYS:
        if k in s:
            s = s.replace(k, f" ZZG{_GKEYS.index(k)}Q ")
    return s


def _restore(s: str) -> str:
    s = re.sub(r"ZZG(\d+)Q", lambda m: GLOSSARY[_GKEYS[int(m.group(1))]] if int(m.group(1)) < len(_GKEYS) else "", s, flags=re.I)
    return re.sub(r"\s{2,}", " ", s).replace(" 」", "」").replace("「 ", "「").replace("『 ", "『").replace(" 』", "』").replace("《 ", "《").replace(" 》", "》").strip()


import time as _time
T0 = _time.time()
TR_DEADLINE = [T0 + 22 * 60]  # collect.py resets this; past it, translation calls fail fast (run must finish in time)


def tr_time_left() -> bool:
    return _time.time() < TR_DEADLINE[0]


def _gtx(lines: list[str], sl: str) -> list[str] | None:
    """Free Google endpoint; falls back to the second public endpoint when the first is rate limited."""
    if not tr_time_left():
        return None
    try:
        r = requests.post("https://translate.googleapis.com/translate_a/single",
                          params={"client": "gtx", "sl": sl, "tl": "ko", "dt": "t"},
                          data={"q": "\n".join(lines)}, timeout=20)
        r.raise_for_status()
        out = "".join(x[0] for x in r.json()[0] if x and x[0]).split("\n")
        if len(out) == len(lines):
            return out
    except Exception:
        pass
    try:
        r = requests.post("https://clients5.google.com/translate_a/t", params={"client": "dict-chrome-ex", "sl": sl, "tl": "ko"},
                          data=[("q", ln) for ln in lines], timeout=25)
        r.raise_for_status()
        js = r.json()
        out = [(x[0] if isinstance(x, list) else x) for x in js]
        if len(out) == len(lines) and all(isinstance(o, str) for o in out):
            return out
    except Exception:
        pass
    return None


_CLAUDE_STATE = {"ok": None, "fails": 0}
CLAUDE_SYS = ("너는 서브컬쳐 게임·애니 뉴스 번역가다. 입력은 JSON 문자열 배열이다. 각 항목을 자연스러운 한국어 기사 제목/문장으로 번역한다. "
              "게임·캐릭터·작품·회사 이름은 한국에서 쓰는 정식 명칭을 쓰고(예: ウマ娘=우마무스메, 原神=원신, 学マス=학원 아이돌마스터, 着せ恋=그 비스크 돌은 사랑을 한다), "
              "모르면 원문 발음대로 음역한다. 인명은 음역한다. 이미 한국어인 부분은 그대로 둔다. 의역은 하되 사실을 바꾸지 않는다. "
              "출력은 입력과 같은 개수·순서의 JSON 문자열 배열 하나만. 다른 말, 코드블록 금지.")


def _claude_ready() -> bool:
    import os
    import shutil
    if _CLAUDE_STATE["ok"] is None:
        _CLAUDE_STATE["ok"] = bool(os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")) and bool(shutil.which("claude"))
    return _CLAUDE_STATE["ok"] and _CLAUDE_STATE["fails"] < 3


def _claude_tr(lines: list[str]) -> list[str] | None:
    """Translate with Claude Haiku through the Claude Code CLI (subscription token). None on failure."""
    import json as _json
    import subprocess
    cmd = ["claude", "-p", _json.dumps(lines, ensure_ascii=False), "--model", "haiku", "--output-format", "json",
           "--system-prompt", CLAUDE_SYS, "--max-turns", "1"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
        res = _json.loads(r.stdout)
        text = res.get("result", "") if isinstance(res, dict) else ""
        text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            out = _json.loads(text[text.find("["): text.rfind("]") + 1])
        except ValueError:
            if len(lines) > 1:  # model broke the JSON (quotes inside titles): translate the halves separately
                LLM["used"] -= 1
                h = len(lines) // 2
                a, b = _llm_tr(lines[:h]), _llm_tr(lines[h:])
                return a + b if a is not None and b is not None else None
            raise
        if isinstance(out, list) and len(out) == len(lines) and all(isinstance(x, str) for x in out):
            return out
        print("claude translate: size mismatch", len(out) if isinstance(out, list) else type(out))
    except Exception as ex:
        print("claude translate failed:", type(ex).__name__, (r.stderr[:200] if "r" in locals() else ""))
    _CLAUDE_STATE["fails"] += 1
    return None


KANA = re.compile(r"[\u3040-\u30ff]")
HANZI = re.compile(r"[\u4e00-\u9fff]")


def detect_lang(t: str, default: str) -> str:
    """Language of one text: kana -> ja, hanzi only -> zh, mostly hangul -> ko, latin -> en."""
    if KANA.search(t):
        return "ja"
    hz, hg = len(HANZI.findall(t)), len(HANGUL.findall(t))
    if hz and hz >= hg:
        return default if default.startswith("zh") else "zh-TW" if re.search(r"[們這為與點說開戰鬥體會個來後時動畫遊戲寶聯]", t) else "zh-CN"
    if hg and hg > hz:
        return "ko"
    return "en" if default in ("ja", "ko") or default.startswith("zh") else default


# ---------------------------------------------------------------- LLM translation: several free providers, tried in order
# Each provider is an OpenAI-compatible chat endpoint. A provider is used only when its key is present:
#   gemini      GEMINI_API_KEY      (Google AI Studio, free tier)
#   gemini2     GEMINI_API_KEY_2    (optional: a second Google account's key, separate free quota)
#   groq        GROQ_API_KEY        (optional, free tier)
#   cerebras    CEREBRAS_API_KEY    (optional, free tier)
#   openrouter  OPENROUTER_API_KEY  (optional, ":free" models)
#   mistral     MISTRAL_API_KEY     (optional, free "Experiment" plan)
# Overloaded or out-of-quota models are skipped right away (next model, then next provider); Google MT is the last resort.
LLM = {"budget": int(__import__("os").environ.get("LLM_BUDGET", "40")), "used": 0, "off": False, "ok": 0, "fails": 0}
LLM_SYS = ("너는 한국 서브컬처(게임·애니·버튜버·굿즈) 뉴스 전문 번역가다. 입력은 JSON 문자열 배열이다. 각 항목을 한국 게임 매체 기사처럼 자연스러운 한국어로 번역한다.\n"
           "규칙: 1) 게임·작품·캐릭터·회사 이름은 한국 정식 명칭을 쓴다(용어집 우선). 한국 정식명이 없으면 원어 발음대로 한글 음역한다. "
           "2) 한자·가나·영어 원문을 남기지 않는다(Ver., PV, CBT 같은 약어와 숫자는 유지). 3) 일본 인명은 일본어 읽기로 음역한다(예: 黛冬優子=마유즈미 후유코). "
           "4) 「」『』는 그대로 둔다. 5) 사실·숫자·날짜를 바꾸지 않는다. 6) 문장을 자르거나 요약하지 않는다.\n"
           "출력은 입력과 같은 개수·순서의 JSON 문자열 배열 하나만. 다른 말, 코드블록 금지.")
PROVIDERS = [
    {"name": "gemini", "env": "GEMINI_API_KEY", "url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
     "models": ["gemini-2.5-flash", "gemini-2.5-flash-lite"], "gap": 4},
    {"name": "gemini2", "env": "GEMINI_API_KEY_2", "url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
     "models": ["gemini-2.5-flash", "gemini-2.5-flash-lite"], "gap": 4},  # key of a second Google account: its own free quota
    {"name": "groq", "env": "GROQ_API_KEY", "url": "https://api.groq.com/openai/v1/chat/completions",
     "models": ["llama-3.3-70b-versatile", "qwen/qwen3-32b"], "gap": 3},
    {"name": "cerebras", "env": "CEREBRAS_API_KEY", "url": "https://api.cerebras.ai/v1/chat/completions",
     "models": ["qwen-3-235b-a22b-instruct-2507", "llama-3.3-70b", "gpt-oss-120b"], "gap": 3},
    {"name": "openrouter", "env": "OPENROUTER_API_KEY", "url": "https://openrouter.ai/api/v1/chat/completions",
     "models": ["deepseek/deepseek-chat-v3-0324:free", "meta-llama/llama-3.3-70b-instruct:free"], "gap": 4},
    {"name": "mistral", "env": "MISTRAL_API_KEY", "url": "https://api.mistral.ai/v1/chat/completions",
     "models": ["mistral-small-latest", "mistral-medium-latest"], "gap": 3},
]
_SKIP_MODEL = re.compile(r"image|tts|audio|live|embed|vision|thinking|learnlm|exp\b|computer|robotics|native|guard|whisper|ocr|moderation|search|realtime|transcribe|codestral|coder", re.I)


def _p_state(p: dict) -> dict:
    return p.setdefault("st", {"mi": 0, "off": False, "busy": 0, "fails": 0, "last": 0.0, "ok": 0, "used": 0, "listed": False})


def _list_models(p: dict) -> None:
    """Replace the static model list with what the account can use now (model names change over time)."""
    import os
    st = _p_state(p)
    if st["listed"]:
        return
    st["listed"] = True
    key = os.environ.get(p["env"], "")
    try:
        if p["name"].startswith("gemini"):
            r = requests.get("https://generativelanguage.googleapis.com/v1beta/models", params={"key": key, "pageSize": 200}, timeout=20)
            ms = [m["name"].split("/", 1)[-1] for m in r.json().get("models", []) if "generateContent" in (m.get("supportedGenerationMethods") or [])]
            ms = [n for n in ms if n.startswith("gemini") and not _SKIP_MODEL.search(n)]

            def key_(n):
                v = re.search(r"gemini-(\d+(?:\.\d+)?)", n)
                tier = 0 if re.search(r"flash(?!-lite)", n) else 1 if "flash-lite" in n else 3 if "pro" in n else 2
                return (tier, -(float(v.group(1)) if v else 0), "preview" in n or "latest" in n, len(n))
            ms.sort(key=key_)
        else:
            r = requests.get(p["url"].replace("/chat/completions", "/models"), headers={"Authorization": f"Bearer {key}"}, timeout=20)
            avail = {m.get("id") for m in (r.json().get("data") or [])}
            ms = [m for m in p["models"] if m in avail] or p["models"]
        if ms:
            p["models"] = ms[:8]
    except Exception as ex:  # noqa: BLE001
        print("llm", p["name"], "model list fail", type(ex).__name__)
    print("llm", p["name"], "models:", ", ".join(p["models"][:5]))


def _active() -> list[dict]:
    import os
    return [p for p in PROVIDERS if os.environ.get(p["env"]) and not _p_state(p)["off"]]


def llm_ready() -> bool:
    if LLM["off"] or LLM["used"] >= LLM["budget"]:
        return False
    return bool(_active())


def _call(p: dict, lines: list[str], sysmsg: str) -> list[str] | None:
    """One batch on one provider. Rotates through the provider's models on quota / overload errors."""
    import json as _json
    import os
    import time as _tm
    st = _p_state(p)
    _list_models(p)
    while not st["off"] and st["mi"] < len(p["models"]):
        if not tr_time_left() or LLM["used"] >= LLM["budget"]:
            return None
        model = p["models"][st["mi"]]
        gap = _tm.time() - st["last"]
        if gap < p["gap"]:  # free tiers allow only a few requests per minute
            _tm.sleep(p["gap"] - gap)
        st["last"] = _tm.time()
        LLM["used"] += 1
        st["used"] += 1
        try:
            r = requests.post(p["url"], headers={"Authorization": f"Bearer {os.environ[p['env']]}", "Content-Type": "application/json"},
                              json={"model": model, "temperature": 0.2,
                                    "messages": [{"role": "system", "content": sysmsg},
                                                 {"role": "user", "content": _json.dumps(lines, ensure_ascii=False)}]}, timeout=90)
        except Exception as ex:  # noqa: BLE001
            print("llm", p["name"], "net fail", type(ex).__name__)
            st["fails"] += 1
            if st["fails"] >= 3:
                st["off"] = True
            return None
        if r.status_code == 401 or (r.status_code == 403 and p["name"].startswith("gemini") and "model" not in r.text.lower()):
            print("llm", p["name"], "off:", r.status_code, r.text[:160].replace("\n", " "))
            st["off"] = True
            return None
        if r.status_code in (400, 403, 404, 413, 422, 429):  # model gone / out of quota / too big: next model
            print("llm", p["name"], "skip model:", model, r.status_code, r.text[:100].replace("\n", " "))
            st["mi"] += 1
            continue
        if r.status_code >= 500:  # overloaded: next model now, provider off after repeated trouble
            st["busy"] += 1
            print("llm", p["name"], "busy:", model, r.status_code)
            if st["busy"] >= 6:
                st["off"] = True
                return None
            st["mi"] = (st["mi"] + 1) % len(p["models"])
            continue
        try:
            text = r.json()["choices"][0]["message"]["content"].strip()
        except Exception:  # noqa: BLE001
            print("llm", p["name"], "bad body", r.status_code, r.text[:160].replace("\n", " "))
            st["fails"] += 1
            if st["fails"] >= 3:
                st["off"] = True
            return None
        text = re.sub(r"(?s)<think>.*?</think>", "", text)  # reasoning models
        text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            out = _json.loads(text[text.find("["): text.rfind("]") + 1])
        except ValueError:
            out = None
        if isinstance(out, list) and len(out) == len(lines) and all(isinstance(x, str) for x in out) and _good_ko(lines, out):
            st["ok"] += 1
            LLM["ok"] += 1
            return out
        print("llm", p["name"], "bad output", model, (len(out) if isinstance(out, list) else "no list"), "for", len(lines))
        st["fails"] += 1
        if st["fails"] >= 4:
            st["off"] = True
        return None
    st["off"] = True
    return None


def _good_ko(src: list[str], out: list[str]) -> bool:
    """Reject answers that are mostly untranslated (kana / hanzi left) or empty."""
    bad = 0
    for a, b in zip(src, out):
        b = b.strip()
        if not b:
            bad += 1
            continue
        jp = len(KANA.findall(b)) + len(HANZI.findall(b))
        if jp > max(3, len(b) * 0.25) and len(HANGUL.findall(b)) < len(b) * 0.3:
            bad += 1
    return bad <= max(0, len(out) // 5)


def _llm_tr(lines: list[str]) -> list[str] | None:
    """Translate one batch with the first provider that answers well. None when all fail (caller falls back to Google)."""
    if not llm_ready() or not tr_time_left():
        return None
    gl = {k: v for k, v in GLOSSARY.items() if len(k) >= 2 and any(k in ln for ln in lines)}
    terms = "\n".join(f"{k}={v}" for k, v in list(gl.items())[:60])
    sysmsg = LLM_SYS + (f"\n용어집:\n{terms}" if terms else "")
    for p in _active():
        out = _call(p, lines, sysmsg)
        if out is not None:
            return out
        if len(lines) > 6 and not _p_state(p)["off"]:  # broken JSON on a big batch: halves on the same provider
            h = len(lines) // 2
            a = _call(p, lines[:h], sysmsg)
            b = _call(p, lines[h:], sysmsg) if a is not None else None
            if a is not None and b is not None:
                return a + b
    if not _active():
        LLM["off"] = True
    return None


def llm_report() -> str:
    return " | ".join(f"{p['name']} {_p_state(p)['ok']}/{_p_state(p)['used']}{' off' if _p_state(p)['off'] else ''}"
                      for p in PROVIDERS if _p_state(p)["used"] or _p_state(p)["listed"])


def _llm_batches(chunk: list[str], max_chars: int = 2200) -> list[list[str]]:
    out, cur, n = [], [], 0
    for t in chunk:
        if cur and (n + len(t) > max_chars or len(cur) >= 40):
            out.append(cur)
            cur, n = [], 0
        cur.append(t)
        n += len(t)
    if cur:
        out.append(cur)
    return out


def translate(texts: list[str], sl: str, cache: dict, llm_only: bool = False, use_llm: bool = True) -> list[str]:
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
        if cur and (size + n > 4500 or len(cur) >= 40):
            chunks.append(cur)
            cur, size = [], 0
        cur.append(t)
        size += n
    if cur:
        chunks.append(cur)
    use_claude = _claude_ready()
    # split chunks by the real language of each text (feeds mix JP / CN / EN)
    split = []
    for c in chunks:
        groups: dict = {}
        for t in c:
            groups.setdefault(detect_lang(t, sl), []).append(t)
        split += [(lg, g) for lg, g in groups.items()]
    for k, (lg, chunk) in enumerate(split):
        if lg == "ko":
            for t in chunk:
                cache[t] = t
            continue
        if k and not use_claude and tr_time_left():
            time.sleep(1.0)
        src = [_apply_glossary(t.replace("\n", " ")) for t in chunk]
        out = _claude_tr(src) if use_claude else None
        if out is not None:
            for t, o in zip(chunk, out):
                cache[t] = _restore(o)
            continue
        rest = []
        for b in (_llm_batches(chunk) if use_llm else [chunk]):
            o2 = None if not use_llm else _llm_tr([t.replace("\n", " ") for t in b])
            if o2 is None:
                rest += b
                continue
            for t, o in zip(b, o2):
                cache[t] = o.strip()
        if not rest or llm_only:
            continue
        chunk = rest
        src = [_apply_glossary(t.replace("\n", " ")) for t in chunk]
        out = _gtx(src, lg)
        if out is None and tr_time_left():
            time.sleep(4)
            out = _gtx(src, lg)
        if out is None:
            continue  # rate limited or failed: leave for next run
        for t, o in zip(chunk, out):
            o = _restore(o)
            for a_, b_ in POSTFIX.items():
                o = o.replace(a_, b_)
            o = re.sub(r"(\d+)\s?월\s?(\d+)\s?일", r"\1월 \2일", o)
            o = re.sub(r"(\d+)\s?년\s?(\d+)월", r"\1년 \2월", o)
            cache[t] = o.strip()
    _fix_residual(cache, [t for t in dict.fromkeys(texts) if t and t in cache])
    return [cache.get(t, t) for t in texts]


RESID = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff\u3400-\u4dbf][\u3040-\u30ff\u4e00-\u9fff\u3400-\u4dbf・ー〜]*")


def _fix_residual(cache: dict, keys: list):
    """Outputs that still contain Chinese/Japanese: retranslate the whole text with sl=auto, then translate leftover word fragments."""
    resid = lambda v: sum(len(m.group(0)) for m in RESID.finditer(v))  # noqa: E731
    bad = [k for k in keys if resid(cache.get(k, "")) >= 2]
    if not bad:
        return
    for i in range(0, len(bad), 40):
        chunk = bad[i:i + 40]
        out = _gtx([_apply_glossary(k.replace("\n", " ")) for k in chunk], "auto")
        if out:
            for k, o in zip(chunk, out):
                o = _restore(o)
                for a_, b_ in POSTFIX.items():
                    o = o.replace(a_, b_)
                if HANGUL.search(o) and resid(o) < resid(cache[k]):
                    cache[k] = o.strip()
    frags = sorted({m.group(0) for k in bad for m in RESID.finditer(cache.get(k, "")) if len(m.group(0)) >= 2 and not re.search(r"\d", m.group(0))})
    if not frags:
        return
    done: dict = {}
    for lg in ("ja", "auto", "zh-CN"):  # names the first pass keeps in kanji: try other source languages until no CJK is left
        todo_f = [f for f in frags if f not in done]
        if not todo_f:
            break
        out = _gtx([_apply_glossary(f) for f in todo_f], lg) or []
        done.update({f: _restore(o).strip() for f, o in zip(todo_f, out) if o and not RESID.search(_restore(o))})
    for k in bad:
        cache[k] = re.sub(r"\s{2,}", " ", RESID.sub(lambda m: done.get(m.group(0), m.group(0)), cache[k])).strip()

SUB_NEW_RE = re.compile(r"미소녀|美少女|서브컬처|サブカル|애니메이션 ?(풍|조)|アニメ調|アニメ風|二次元|二次元|수집형|가챠|ガチャ|gacha|anime-style|RPG|育成|육성|캐릭터 수집|キャラ", re.I)
MAJOR_VT = re.compile(r"홀로라이브|ホロライブ|hololive|니지산지|にじさんじ|NIJISANJI|스텔라이브|stellive|이세계아이돌|이세돌|VSPO|ぶいすぽ", re.I)


def _anime_keys(rows: list, top: int = 50) -> list:
    """Title keys of the season's most popular anime (first 6 letters, no spaces)."""
    hot = sorted([a for a in rows if a.get("popularity")], key=lambda a: -a["popularity"])[:top]
    keys = []
    for a in hot:
        for t in (a.get("title"), a.get("title_ko")):
            k = re.sub(r"[\s\W_]+", "", re.split(r"[第（(]|제\d|\d기|Season", t or "")[0])[:6]
            if len(k) >= 3:
                keys.append(k)
    return keys


def is_minor(x: dict, anime_keys: list) -> bool:
    """Small or unrelated news nobody here follows: unknown anime, untracked games with a single report, small events."""
    if x.get("official") or x.get("shop") or x.get("goods"):
        return False
    t = (x.get("title_orig") or "") + " " + (x.get("title") or "")
    game, cat = x.get("game") or "", x.get("cat")
    if cat == "ani":
        if game in ANIME_NAMES or MAJOR_VT.search(t):
            return False
        flat = re.sub(r"[\s\W_]+", "", t)
        return not any(k in flat for k in anime_keys)
    if game and not game.startswith("[") and game not in ANIME_NAMES:
        return False  # a tracked game
    if game in ANIME_NAMES and cat in ("evt", "off"):
        return False  # collab / event of a major anime IP
    also = len(x.get("also") or [])
    if cat == "off":
        return not BIG_EVENT_RE.search(t)
    if cat == "new" or x.get("src") in ("TapTap", "bilibili"):
        return not (SUB_NEW_RE.search(t) or also >= 2 or x.get("src") in ("TapTap", "bilibili", "QooApp"))
    if cat == "iss":
        return (x.get("importance") or 0) < 2 and also < 1
    return also < 2  # untracked game / general industry news: only when 3+ outlets carry it


# ---------- schedule: only real dates of subculture games (launch, test, pre-registration, update, broadcast, big show) ----------
NOT_SUB_GAMES = {"포켓몬", "몬스터 헌터", "몬스터 헌터 나우", "이터널 리턴", "파즐 앤 드래곤", "동방 프로젝트", "건담", "은혼", "명탐정 코난",
                 "에반게리온", "세일러 문", "단다단", "카구야 님은 고백받고 싶어", "약사의 혼잣말", "슈타인즈 게이트", "마법소녀 마도카 마기카"}
SUB_TAG_RE = re.compile(r"2차원|미소녀|애니|일본풍|여성향|아이돌|중국 애니|만화 원작|二次元|美少女|动漫|日系|乙女|偶像|国漫|漫改")
SCHED_JUNK = re.compile(r"판매량|販売数|売上|매출|ランキング|랭킹|순위|설문|アンケート|다시보기|(?<!프)리뷰|레뷰|모집|채용|돌파|재생 수|스트리밍 플랫폼|사운드트랙|OST|쿠폰 ?(기간|만료)|유효 ?기간|週間|주간 추정|"
                        r"エイプリル|특설전|特設展|특전|特典|ZOZO|스탬프 ?랠리|スタンプラリー|타이야키|위스키|ウイスキー|과자|お菓子|코알라|경품|景品|"
                        r"팬미팅 로버트|어벤져스|アベンジャーズ|Avengers|マーベル|마블", re.I)
SCHED_KIND = re.compile(r"출시|정식|론칭|launch|테스트|CBT|OBT|베타|β|사전 ?(등록|예약)|예약|업데이트|버전|[Vv]er\.?\s?\d|패치|점검|생방송|방송|특별 ?방송|"
                        r"발표|공개|예고|PV|픽업|가챠|이벤트|시즌|주년|콘서트|오케스트라|페스|서버 ?오픈|오픈|개최|재개|라운지|토크|대회|開始|配信|公测|上线|定档|测试|更新|版本", re.I)


def sched_ok(x: dict) -> bool:
    """Whether an item's event_date belongs in the app's schedule."""
    if not x.get("event_date") or x.get("goods") or x.get("cat") in ("gds", "ani", "evt") or x.get("collab"):
        return False
    t = (x.get("title_orig") or "") + " " + (x.get("title") or "") + " " + (x.get("event_label") or "")
    if x.get("src") in NONGAME_SRC or CAFE_EV.search(t) or SCHED_JUNK.search(t) or MANGA_EV.search(t):
        return False
    if x.get("cat") == "off":  # shows: big ones and a tracked game's own fan event / concert only
        return bool(BIG_EVENT_RE.search(t) or (x.get("game") and FAN_EVENT_RE.search(t)))
    g = x.get("game") or ""
    if not g or g.startswith("[") or g in NOT_SUB_GAMES or g in VT_NAMES or g in {a[0] for a in ANIME_IPS}:
        return False
    if x.get("src") == "TapTap":  # TapTap release calendar: anime-style games only
        return bool(SUB_TAG_RE.search(x.get("summary") or ""))
    if not x.get("official") and ANI_EV.search(t) and not GAME_EV.search(t):
        return False
    return bool(SCHED_KIND.search(t))


_MOJI = re.compile(r"[ÃÂãâäåæçèéêë][\x80-\xbf]|ã[\u0080-ÿ]{2}")


def fix_mojibake(s: str) -> str:
    """UTF-8 text that was decoded as Latin-1 somewhere upstream (e.g. 'ã\x83\x97ã\x83ã'): decode it back."""
    if not s or not _MOJI.search(s):
        return s
    try:
        return s.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        try:
            return s.encode("cp1252").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return s
