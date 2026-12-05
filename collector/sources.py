"""Source list for the collector. Edit this file to add or remove sources.

region: KR, CN, JP, GL
"""

FEEDS = [
    # Korea
    {"name": "인벤", "url": "https://www.inven.co.kr/webzine/news/rss.php", "region": "KR", "domain": "inven.co.kr"},
    {"name": "루리웹", "url": "https://bbs.ruliweb.com/news/board/1004/rss", "region": "KR", "domain": "ruliweb.com"},  # mobile news
    {"name": "루리웹", "url": "https://bbs.ruliweb.com/news/board/1001/rss", "region": "KR", "domain": "ruliweb.com"},  # console news
    {"name": "게임메카", "url": "https://www.gamemeca.com/rss.php", "region": "KR", "domain": "gamemeca.com"},
    {"name": "게임플", "url": "https://www.gameple.co.kr/rss/allArticle.xml", "region": "KR", "domain": "gameple.co.kr"},
    {"name": "게임톡", "url": "https://www.gametoc.co.kr/rss/allArticle.xml", "region": "KR", "domain": "gametoc.co.kr"},
    # Japan
    {"name": "4Gamer", "url": "https://www.4gamer.net/rss/smartphone/smartphone_index.xml", "region": "JP", "domain": "4gamer.net"},
    {"name": "4Gamer", "url": "https://www.4gamer.net/rss/index.xml", "region": "JP", "domain": "4gamer.net"},
    {"name": "GAME Watch", "url": "https://game.watch.impress.co.jp/data/rss/1.0/gmw/feed.rdf", "region": "JP", "domain": "game.watch.impress.co.jp"},
    {"name": "巴哈姆特 GNN", "url": "https://gnn.gamer.com.tw/rss.xml", "region": "TW", "domain": "gnn.gamer.com.tw"},
    {"name": "電ファミ", "url": "https://news.denfaminicogamer.jp/feed", "region": "JP", "domain": "denfaminicogamer.jp"},
    {"name": "インサイド", "url": "https://www.inside-games.jp/rss/index.rdf", "region": "JP", "domain": "inside-games.jp"},
    {"name": "AUTOMATON", "url": "https://automaton-media.com/feed/", "region": "JP", "domain": "automaton-media.com"},
    # Anime / VTuber
    {"name": "アニメ!アニメ!", "url": "https://animeanime.jp/rss/index.rdf", "region": "JP", "domain": "animeanime.jp"},
    {"name": "Crunchyroll", "url": "https://cr-news-api-service.prd.crunchyrollsvc.com/v1/en-US/rss", "region": "GL", "domain": "crunchyroll.com"},
    {"name": "Anime Corner", "url": "https://animecorner.me/feed/", "region": "GL", "domain": "animecorner.me"},
    {"name": "MoguLive", "url": "https://www.moguravr.com/feed/", "region": "JP", "domain": "moguravr.com"},
    {"name": "hololive", "url": "https://hololive.hololivepro.com/news/feed/", "region": "JP", "domain": "hololivepro.com"},
    # Goods / figures (AmiAmi blocks automated access; its preorders are covered by these)
    {"name": "フィギュア速報", "url": "https://figsoku.net/feed", "region": "JP", "domain": "figsoku.net"},
    {"name": "Hobby Watch", "url": "https://hobby.watch.impress.co.jp/data/rss/1.0/hbw/feed.rdf", "region": "JP", "domain": "hobby.watch.impress.co.jp"},
    {"name": "電撃ホビー", "url": "https://hobby.dengeki.com/feed/", "region": "JP", "domain": "hobby.dengeki.com"},
    {"name": "FuRyu", "url": "https://www.furyu.jp/news/rss", "region": "JP", "domain": "furyu.jp"},
    {"name": "インサイド グッズ", "url": "https://www.inside-games.jp/rss/category/goods.rdf", "region": "JP", "domain": "inside-games.jp"},
    # Official press releases (goods, collabs, cafes, events) and collab trackers
    {"name": "PR TIMES", "url": "https://prtimes.jp/index.rdf", "region": "JP", "domain": "prtimes.jp"},
    {"name": "コラボカフェ", "url": "https://collabo-cafe.com/feed", "region": "JP", "domain": "collabo-cafe.com"},
    # China / Japan game industry & smartphone media
    {"name": "游戏陀螺", "url": "https://www.youxituoluo.com/feed", "region": "CN", "domain": "youxituoluo.com"},
    {"name": "AppBank", "url": "https://www.appbank.net/feed", "region": "JP", "domain": "appbank.net"},
    {"name": "Game*Spark", "url": "https://www.gamespark.jp/rss/index.rdf", "region": "JP", "domain": "gamespark.jp"},
    # China / Global
    {"name": "QooApp", "url": "https://news.qoo-app.com/feed", "region": "GL", "domain": "qoo-app.com"},
    {"name": "触乐", "url": "https://www.chuapp.com/feed", "region": "CN", "domain": "chuapp.com"},
    {"name": "机核", "url": "https://www.gcores.com/rss", "region": "CN", "domain": "gcores.com"},
    {"name": "游研社", "url": "https://www.yystv.cn/rss/feed", "region": "CN", "domain": "yystv.cn"},
    {"name": "Gematsu", "url": "https://www.gematsu.com/feed", "region": "GL", "domain": "gematsu.com"},
    {"name": "Siliconera", "url": "https://www.siliconera.com/feed/", "region": "GL", "domain": "siliconera.com"},
]

# Famitsu has no RSS; its home page embeds the article list (read by collect.py).
FAMITSU = {"name": "ファミ通", "url": "https://www.famitsu.com/", "region": "JP", "domain": "famitsu.com"}

# TapTap (China) ranking lists. Only games with one of TAPTAP_TAGS are used.
TAPTAP_LISTS = ["reserve", "new", "hot"]
TAPTAP_TAGS = {"二次元", "动漫", "美少女", "国漫", "日系"}

# Official YouTube channels (game companies, anime, VTuber). channel id starts with UC.
# Games whose Korean server runs behind the original get the original server's channel too.
YOUTUBE = [
    {"name": "메이넛", "id": "UCGweoHB8F5toE2eIh47UUJw", "agg": True},  # KR re-uploads of subculture game PVs (also a game-discovery source)
    # HoYoverse
    {"name": "원신", "id": "UCcum1rCJ5GJeQ_xv0xrohqg"},
    {"name": "붕괴: 스타레일", "id": "UCH33CJMcI0XZUpIhWRHiUuw"},
    {"name": "젠레스 존 제로", "id": "UCmry1hfaRHI_iTfxUMhC8mA"},
    {"name": "붕괴3rd", "id": "UCHnxdu0qphnV3vrERNtCqpw"},
    {"name": "Honkai: Nexus Anima", "id": "UCkkHvF8VV0YxTnDA-5dhIHg"},
    {"name": "호요버스", "id": "UC8_E5PotfVZPkS5K8gqCDyg"},
    # Kuro
    {"name": "명조", "id": "UCKuq0c-RXYaulECSuu5hFug"},
    {"name": "퍼니싱: 그레이 레이븐", "id": "UCD3ClCZBZ8VLg_PfYMGOJjA"},
    {"name": "퍼니싱 (글로벌)", "id": "UCa_AlVdHrJLOZzSKcoBhKOQ"},
    {"name": "쿠로게임즈", "id": "UCvuZ6oamhBF85Fkczwo_Fgw"},
    # Blue Archive
    {"name": "블루 아카이브", "id": "UCj0iColXMAjPA92rH-AXVGQ"},
    {"name": "블루 아카이브 (일본)", "id": "UCmgf8DJrAXFnU7j3u0kklUQ"},
    {"name": "넥슨게임즈", "id": "UC-6qtVCwR1osIN1SWl90yKw"},
    # Arknights
    {"name": "명일방주", "id": "UCnnbUv4urnbWgb_lgGUfeBw"},
    {"name": "명일방주 (일본)", "id": "UCvoQlzEzqa6vQA8hq9GNNug"},
    {"name": "명일방주 (Yostar)", "id": "UCR0J2NYGuC8epsa1O4DMmXQ"},
    {"name": "명일방주: 엔드필드", "id": "UCIf9gYpmmIJV7flBhUhuqYQ"},
    {"name": "엔드필드 (글로벌)", "id": "UCowPaVRBzg8CE6K4CB6LJfw"},
    {"name": "엔드필드 (일본)", "id": "UCGVCAOZvDH7_fmuRVxkusFQ"},
    {"name": "엔드필드 (중국어)", "id": "UCHgbMCAmdjqCQy38-_KlODg"},
    # NIKKE
    {"name": "승리의 여신: 니케", "id": "UCzoVPjV8FF2om0Zj3XRPwVw"},
    {"name": "니케 (일본)", "id": "UCvi81mltkpbF2UEvC_e864g"},
    {"name": "SHIFT UP", "id": "UC25YFZ8VvC2fcxGOtnFjbrQ"},
    # Fate/Grand Order
    {"name": "페이트 그랜드 오더", "id": "UCFBKpQALLtptBe_bj-HCJbQ"},
    {"name": "FGO (일본)", "id": "UCXBgKqFxSjKADEuMLkc1Bpg"},
    # Project SEKAI
    {"name": "프로젝트 세카이", "id": "UCjkDGfb1FFDggVrgTKWqRXA"},
    {"name": "프로세카 (일본)", "id": "UCdMGYXL38w6htx6Yf9YJa-w"},
    # Uma Musume / Cygames
    {"name": "우마무스메", "id": "UC3lnBCH3-c11JHhCiehd7Aw"},
    {"name": "우마무스메 (일본)", "id": "UCAWxPGGuIfWME2KTLUmSCHw"},
    {"name": "그랑블루 판타지", "id": "UCBV4S3kliBSKTFswcTEhC9w"},
    {"name": "Cygames", "id": "UCU3MNBzIn5j2j38OpYdSkog"},
    # Azur Lane
    {"name": "벽람항로 (일본)", "id": "UCnUzafAtfncBzTml2muIUEQ"},
    {"name": "벽람항로 (Yostar)", "id": "UCPeJaqP6WgxUVDcpYkXZKMQ"},
    {"name": "벽람항로", "id": "UCA9jMvLfGaR0i_DHDgp7wlg"},
    {"name": "아주르 프로밀리아", "id": "UC8Y1ecushe-u55Ggte9NS-w"},
    # Reverse: 1999
    {"name": "리버스: 1999", "id": "UCFEQZ0y9XtQ-nrt_If4qj2g"},
    {"name": "리버스: 1999 (일본)", "id": "UCCvWmzEdyZjGPOhfH9JtXhA"},
    # Heaven Burns Red / Stella Sora / memento mori
    {"name": "헤븐 번즈 레드", "id": "UC-QkTeq6BCQxFwHu25wNzSA"},
    {"name": "헤븐 번즈 레드 (일본)", "id": "UCtJM9OX9cWtRRxQzgvcOccA"},
    {"name": "스텔라 소라", "id": "UCiGaN1cLXHfwGk-MBniIwng"},
    {"name": "스텔라 소라 (일본)", "id": "UCB6Fa31Z6S5WKlHgj82avFQ"},
    {"name": "메멘토 모리", "id": "UCn2z54MD-LAAtmXbS0nNlpg"},
    {"name": "메멘토 모리 (일본)", "id": "UCQ_LN6ELte7ug9IeS1VP1bw"},
    # Korean-made
    {"name": "트릭컬 (에피드게임즈)", "id": "UCI37oS0O5OlmQNeiyIywEAQ"},
    {"name": "트릭컬 파티마", "id": "UC9Pt11s_3amTsdifavxsEvw"},
    {"name": "림버스 컴퍼니", "id": "UCpqyr6h4RCXCEswHlkSjykA"},
    {"name": "브라운더스트2", "id": "UCmnj4VhKgycXSq3-GrQhhgQ"},
    {"name": "에픽세븐", "id": "UC4dV8Fy1GiqjxU4OQ6ZoKWw"},
    {"name": "카오스 제로 나이트메어", "id": "UCniAsoSWiHsfeCJNJPZ0Jzg"},
    {"name": "로스트 소드", "id": "UCvb8orEp01kckmXnWLWMHSQ"},
    # Other subculture games
    {"name": "소녀전선2", "id": "UCmDodc4RZZHh8yRJP2aAuIQ"},
    {"name": "소녀전선2 (중화권)", "id": "UCQ77BFve8HwbVSPcQIyOJYg"},
    {"name": "소녀전선: 블루코버넌트", "id": "UCiA7Jc4leSjyuamSrC08zaQ"},
    {"name": "소녀전선: 블루코버넌트 (글로벌)", "id": "UC_2zhnY6rAwqK69Jog_WDkQ"},
    {"name": "스트리노바", "id": "UCYpDL_K9_l1vjCDGYqfRyIw"},
    {"name": "스트리노바 (글로벌)", "id": "UCkM1U9GSsmsQImoiPovJvHA"},
    {"name": "백은의 성 (일본)", "id": "UCPExL9t6aDyF7rT4NEtiPZw"},
    {"name": "쁘띠 플래닛", "id": "UC5Qv07LfJfNHQGDfSjalw2Q"},
    {"name": "홀로라이브 드림즈", "id": "UCawGfU44CZxd2ZVf_VGijbA"},
    {"name": "앙상블 스타즈", "id": "UCYT571rDpn5pttSwXxw2K5A"},
    {"name": "아이돌리 프라이드", "id": "UCOuzrlRFF7aSkooORw0XWRA"},
    {"name": "듀엣 나이트 어비스", "id": "UCZjxFT0V1okizB35J0f1C1Q"},
    {"name": "Ananta", "id": "UCseZPfAfZtmZwQfqwcklMXA"},
    {"name": "이환 (NTE)", "id": "UCIc-uir_VVR8D2RlUyP29Aw"},
    {"name": "페르소나5: 더 팬텀 X", "id": "UCJVvGWkPHv-jHxijkAyk2Og"},
    {"name": "에테르 게이저", "id": "UCOQQOafLaOY8TENJApgMKgw"},
    {"name": "러브 앤 딥스페이스", "id": "UCSYnLE11DE8q5Q9eqbG5eTw"},
    {"name": "무기미도", "id": "UCtJIA9gv6Jw5l6ObmMNJAww"},
    {"name": "무기미도 (글로벌)", "id": "UCvYsNXlwS6ZTkG0BzCGNjFQ"},
    {"name": "학원 아이돌마스터", "id": "UC2dXx-3RXeeP8hA5AGt8vuw"},
    {"name": "아이돌마스터", "id": "UCe3uJZIjfYwNNR0S6W3GvEA"},
    {"name": "뱅드림", "id": "UCN-bFIdJM0gQlgX7h6LKcZA"},
    {"name": "러브라이브! 하스노소라", "id": "UCxUgvwrVfqVpyak4cuKcevQ"},
    # New / upcoming
    {"name": "몬길: STAR DIVE", "id": "UCrn3H0BHw8GfkS1rSxB6VxA"},
    {"name": "몬길: STAR DIVE (글로벌)", "id": "UCsnkSQS7hdq8YNw1JFtpB6Q"},
    {"name": "미래시: 보이지 않는 미래", "id": "UCmtdlGhnYxhlWha33eU77vA"},
    {"name": "펄인블루 (일본)", "id": "UCb6mJcC7xh5ovM9Hjri_MWA"},
    {"name": "일곱 개의 대죄: 오리진", "id": "UCWVxnmAekZ2xQeO8jaE3F6A"},
    {"name": "망각전야 (Morimens)", "id": "UCmypF8gN8kHYBcbziVEQRcg"},
    {"name": "적조: 제로 에라", "id": "UCd9pCUFYwxWDVFIfWJbM6-Q"},
    {"name": "아주르 프로밀리아 (중화권)", "id": "UClvx9tI9765ChDFcpB4eIYA"},
    {"name": "교착전선", "id": "UCJiKNJla46FN6z59A0JPtug"},
    # Anime (Japanese studios / labels)
    {"name": "Aniplex", "id": "UC14QT5j2nQI8lKBCGtrrBQA"},
    {"name": "TOHO animation", "id": "UC14Yc2Qv92DMuyNRlHvpo2Q"},
    {"name": "MAPPA", "id": "UCjfAEJZdfbIjVHdo5yODfyQ"},
    {"name": "ufotable", "id": "UCRc3mprfrE8qaugB1VfQXiA"},
    {"name": "포니캐년 애니", "id": "UCb-ekPowbBlQhyt7ZXPiu5Q"},
    {"name": "반다이남코 필름웍스", "id": "UCQ5URCSs1f5Cz9rh-cDGxNQ"},
    {"name": "KING AMUSEMENT CREATIVE", "id": "UCR61XV4ROXhkcfLO31hTGuw"},
    {"name": "KADOKAWAanime", "id": "UCY5fcqgSrQItPAX_Z5Frmwg"},
    # VTuber
    {"name": "hololive", "id": "UCJFZiqLMntJufDCHc6bQixg"},
    {"name": "스텔라이브", "id": "UC2b4WRE5BZ6SIUWBeJU8rwg"},
    {"name": "니지산지 KR", "id": "UCStzBFfjwFYb0qSYHnzFZvw"},
]

# Subculture games without an official channel yet (used to keep their news).
WATCH_GAMES = [
    "파레이돌리아", "프로젝트 RX", "프로젝트 C", "프로젝트 스피릿", "펄인블루", "몬길", "미래시", "어비스디아",
    "일곱 개의 대죄", "실버 팰리스", "망각전야", "쁘띠 플래닛", "아주르 프로밀리아", "이환", "아난타", "넥서스 아니마",
    "블루코버넌트", "엔드필드", "스텔라 소라", "트릭컬", "레조넌스",
]

# Google News searches for goods / collabs (big makers, prize makers, official game goods).
# (query, language-region). Results are filtered by rules.is_sub.
GNEWS = [
    ("グッドスマイルカンパニー フィギュア", "ja"), ("ねんどろいど 予約", "ja"), ("コトブキヤ フィギュア", "ja"),
    ("アルター フィギュア 予約", "ja"), ("マックスファクトリー figma", "ja"), ("ANIPLEX+ 限定 グッズ", "ja"),
    ("一番くじ 発売", "ja"), ("セガプライズ フィギュア", "ja"), ("タイトー プライズ フィギュア", "ja"),
    ("フリュー プライズ フィギュア", "ja"), ("あみあみ 予約開始 フィギュア", "ja"), ("アニメイト 限定 グッズ ゲーム", "ja"),
    ("コラボカフェ 開催 ゲーム", "ja"), ("ゲーム 公式グッズ 発売", "ja"),
    ("原神 グッズ", "ja"), ("ブルーアーカイブ グッズ", "ja"), ("ウマ娘 グッズ", "ja"), ("NIKKE グッズ", "ja"),
    ("プロセカ グッズ", "ja"), ("FGO グッズ", "ja"), ("スターレイル グッズ", "ja"), ("ホロライブ グッズ", "ja"),
    ("学マス グッズ", "ja"), ("アークナイツ グッズ", "ja"), ("鳴潮 グッズ", "ja"), ("ゼンゼロ グッズ", "ja"),
    ("서브컬처 굿즈 출시", "ko"), ("게임 콜라보 굿즈", "ko"), ("게임 팝업스토어 굿즈", "ko"), ("애니메이트 굿즈 게임", "ko"),
    # Anime / manga new titles (Japan & China first)
    ("アニメ化決定", "ja"), ("TVアニメ 放送決定", "ja"), ("劇場版 アニメ 公開決定", "ja"), ("新連載 マンガ 開始", "ja"),
    ("コミックス 第1巻 発売", "ja"), ("动画化 决定", "zh-CN"), ("新番 定档 动画", "zh-CN"),
    # Collabs by region
    ("ゲーム コラボ 開催", "ja"), ("アニメ コラボ 開催決定", "ja"), ("コラボカフェ", "ja"),
    ("게임 콜라보 이벤트", "ko"), ("서브컬처 콜라보 카페", "ko"), ("애니 콜라보 팝업", "ko"),
    ("二次元 手游 联动", "zh-CN"), ("联动 周边 游戏", "zh-CN"),
    ("手遊 聯動", "zh-TW"), ("動漫 聯名", "zh-TW"), ("二次元 聯名 活動", "zh-TW"),
    ("anime game collaboration event", "en"), ("gacha game collab", "en"), ("anime collab cafe merch", "en"),
    ("블루 아카이브 굿즈", "ko"), ("원신 굿즈", "ko"), ("니케 굿즈", "ko"), ("트릭컬 굿즈", "ko"), ("명일방주 굿즈", "ko"),
]


# Video groups for the app's video channel filter
ANIME_CH = {"Aniplex", "KADOKAWAanime", "TOHO animation", "MAPPA", "ufotable", "포니캐년 애니", "반다이남코 필름웍스", "KING AMUSEMENT CREATIVE"}
VTUBER_CH = {"hololive", "스텔라이브", "니지산지 KR", "hololive KR"}
for _c in YOUTUBE:
    _c["cat"] = "anime" if _c["name"] in ANIME_CH else "vtuber" if _c["name"] in VTUBER_CH else "game"


# Per-game update searches (Google News). (query, language, "upd") -> kept when the title names a known game.
UPDATE_GAMES = [
    ("원신", "原神"), ("붕괴: 스타레일", "スターレイル"), ("젠레스 존 제로", "ゼンレスゾーンゼロ"), ("명조", "鳴潮"),
    ("블루 아카이브", "ブルーアーカイブ"), ("승리의 여신 니케", "NIKKE"), ("명일방주", "アークナイツ"), ("엔드필드", "エンドフィールド"),
    ("우마무스메", "ウマ娘"), ("페이트 그랜드 오더", "FGO"), ("프로젝트 세카이", "プロセカ"), ("학원 아이돌마스터", "学マス"),
    ("트릭컬", None), ("림버스 컴퍼니", None), ("브라운더스트2", None), ("에픽세븐", None), ("카오스 제로 나이트메어", None),
    ("헤븐 번즈 레드", "ヘブバン"), ("벽람항로", "アズールレーン"), ("리버스 1999", "リバース1999"), ("소녀전선2", None),
    ("듀엣 나이트 어비스", None), ("이환", "異環"), ("아주르 프로밀리아", "アズールプロミリア"), ("홀로라이브 드림즈", "ホロライブドリームス"),
    ("그랑블루 판타지", "グラブル"), ("프린세스 커넥트", "プリコネ"), ("무기미도", None), ("스텔라 소라", "ステラソラ"),
    ("몬길 STAR DIVE", None), ("세븐나이츠 리버스", None), ("로스트 소드", None),
    ("카제나", None), ("페르소나5 X", None), ("소녀전선 블루코버넌트", None), ("스트리노바", None),
]
GNEWS += [(q, "ja", "upd") for q in ("学マス 開催", "学マス 実装", "学園アイドルマスター 新", "グラブル 開催", "グラブル イベント", "グランブルーファンタジー 開催", "プリコネR 開催", "プリンセスコネクト 開催", "プリコネ 新キャラ")]
GNEWS += [(f"{ko} 업데이트", "ko", "upd") for ko, ja in UPDATE_GAMES] + [(f"{ja} アップデート", "ja", "upd") for ko, ja in UPDATE_GAMES if ja]

# Official game goods / collab goods (major subculture titles). Kept when the title names the game and a goods word.
GOODS_GAMES = [("원신", "原神", "原神"), ("붕괴: 스타레일", "スターレイル", "星穹铁道"), ("젠레스 존 제로", "ゼンゼロ", "绝区零"), ("명조", "鳴潮", "鸣潮"),
               ("블루 아카이브", "ブルアカ", "蔚蓝档案"), ("니케", "NIKKE", "妮姬"), ("명일방주", "アークナイツ", "明日方舟"), ("우마무스메", "ウマ娘", None),
               ("페이트 그랜드 오더", "FGO", None), ("프로젝트 세카이", "プロセカ", None), ("학원 아이돌마스터", "学マス", None), ("홀로라이브", "ホロライブ", None),
               ("엔드필드", "エンドフィールド", "终末地"), ("트릭컬", None, None), ("림버스 컴퍼니", None, None), ("앙상블 스타즈", "あんスタ", None),
               ("벽람항로", "アズレン", "碧蓝航线"), ("헤븐 번즈 레드", "ヘブバン", None), ("러브 앤 딥스페이스", None, "恋与深空")]
GNEWS += [(f"{ja} 公式グッズ", "ja") for ko, ja, zh in GOODS_GAMES if ja] + [(f"{ja} コラボグッズ", "ja") for ko, ja, zh in GOODS_GAMES if ja]
GNEWS += [(f"{ko} 공식 굿즈", "ko") for ko, ja, zh in GOODS_GAMES] + [(f"{zh} 周边 官方", "zh-CN") for ko, ja, zh in GOODS_GAMES if zh]
GNEWS += [("ufotable cafe コラボ", "ja"), ("アニメイト コラボ グッズ ゲーム", "ja"), ("ローソン コラボ ゲーム", "ja"), ("ファミマ コラボ ゲーム", "ja"),
          ("GiGO コラボ", "ja"), ("一番くじ ゲーム", "ja"), ("POP UP PARADE ゲーム", "ja"), ("米哈游 官方周边", "zh-CN"), ("鹰角 官方周边", "zh-CN")]
GNEWS += [("体験版 配信開始 ADV", "ja"), ("ノベルゲーム 発売日決定", "ja"), ("美少女 ゲーム Steam 発売", "ja"), ("Steam 体験版 アニメ調", "ja"),
          ("TCG デジタル 配信", "ja"), ("ブシロード 新作 ゲーム", "ja"), ("インディー ゲーム 魔法少女", "ja")]
# Press-release / collab tracker searches (wider than the RSS window)
GNEWS += [("코믹월드 서울", "ko"), ("AGF 애니메이션 게임 페스티벌", "ko"), ("지스타 서브컬처", "ko"), ("일러스타 페스", "ko"),
          ("コミケ 企業ブース ゲーム", "ja"), ("ジャンプフェスタ ゲーム", "ja"), ("AnimeJapan ゲーム 出展", "ja"), ("BilibiliWorld 游戏", "zh-CN")]
GNEWS += [(q, "ja") for q in ("site:prtimes.jp コラボ ゲーム", "site:prtimes.jp コラボ アニメ", "site:prtimes.jp コラボカフェ", "site:prtimes.jp 公式グッズ ゲーム",
                              "site:prtimes.jp グッズ アニメ 発売", "site:prtimes.jp ポップアップストア アニメ", "site:prtimes.jp フィギュア 予約開始",
                              "site:prtimes.jp 一番くじ", "site:prtimes.jp VTuber コラボ", "site:collabo-cafe.com コラボ", "site:collabo-cafe.com グッズ",
                              "コラボ 開催決定 ゲーム", "コラボグッズ 受注", "コラボキャンペーン アニメ ローソン", "コラボ ファミリーマート アニメ",
                              "コラボ セブンイレブン アニメ", "ポップアップストア 開催 アニメ", "POP UP SHOP ゲーム 開催")]
GNEWS += [(q, "ko") for q in ("서브컬처 팝업스토어", "게임 팝업스토어 오픈", "애니 팝업스토어 오픈", "콜라보 카페 오픈 게임", "콜라보 굿즈 예약", "편의점 콜라보 애니",
                              "애니메이트 콜라보", "게임 공식 굿즈 예약 판매")]
GNEWS += [(q, "zh-CN") for q in ("联动 官宣 二次元", "联动周边 预售", "快闪店 二次元 游戏", "官方周边 预售 游戏")]
# Offline events (conventions, fan events, concerts, pop-ups)
GNEWS += [(q, "ja") for q in ("AGF 出展 ゲーム", "アニメジャパン 出展", "ジャンプフェスタ 出展", "東京ゲームショウ 出展 ゲーム", "コミケ 企業ブース ゲーム", "ワンダーフェスティバル 新作",
                              "BitSummit 出展", "リアルイベント 開催 ゲーム", "ファンミーティング 開催 ゲーム", "周年 イベント 開催 アニメ", "ライブ 開催決定 アイドルマスター",
                              "ホロライブ ライブ 開催", "原画展 開催 アニメ", "オーケストラ コンサート ゲーム 開催", "ポップアップストア 開催 ゲーム")]
GNEWS += [(q, "ko") for q in ("지스타 서브컬처 부스", "AGF 부스 게임", "코믹월드 개최", "일러스타 페스", "서브컬처 페스티벌", "게임 오프라인 행사 개최", "게임 팬 페스티벌",
                              "애니 오프라인 행사", "게임 오케스트라 콘서트", "버튜버 오프라인 콘서트", "서브컬처 팝업스토어 오픈")]
GNEWS += [(q, "zh-CN") for q in ("BilibiliWorld 二次元", "ChinaJoy 二次元 展台", "萤火虫漫展", "二次元 线下活动 游戏", "游戏 周年 线下 嘉年华", "游戏 音乐会 二次元")]

# Fast Chinese news: licences, first reveals, launch dates, tests of anime-style games
GNEWS += [(q, "zh-CN") for q in ("版号 二次元", "版号 过审 手游 二次元", "二次元 新游 首曝", "二次元 手游 定档", "二次元 手游 公测",
                                 "二次元 手游 测试 招募", "二次元 新作 PV 首曝", "米哈游 新游戏", "鹰角 新作", "库洛 新作", "网易 二次元 新游",
                                 "腾讯 二次元 新游", "叠纸 新作", "散爆 新作", "二次元 停服", "二次元 手游 争议")]

# JP / CN media without a usable RSS feed: Google News site: searches (rules.is_sub filters off-topic hits)
GNEWS += [(q, "ja") for q in ("site:dengekionline.com スマホゲーム", "site:dengekionline.com 新作 ゲーム", "site:gamer.ne.jp 新作 アプリ",
                             "site:famitsu.com スマホ 新作", "site:famitsu.com アニメ 調 RPG", "site:gamebiz.jp 二次元 新作", "site:automaton-media.com 中国 新作",
                             "site:gamespark.jp 中国 新作 RPG", "site:inside-games.jp 新作 スマホ", "site:animeanime.jp ゲーム 新作")]
GNEWS += [(q, "zh-CN") for q in ("site:gamersky.com 二次元 手游", "site:17173.com 二次元 新游", "site:gamelook.com.cn 二次元", "site:youxituoluo.com 二次元",
                                "site:gcores.com 二次元 游戏", "site:yystv.cn 二次元", "site:news.gamersky.com 前瞻 版本", "site:17173.com 版本 前瞻",
                                "二次元 手游 前瞻直播", "二次元 手游 版本更新 新角色", "二次元 手游 测试招募", "二次元 新游 PV 首曝", "二次元 手游 周年庆")]
GNEWS += [(q, "zh-TW") for q in ("二次元 手遊 新作", "手遊 動漫風 上市", "巴哈 二次元 手遊 改版")]
# collab goods / cafe (JP, CN, KR)
GNEWS += [(q, "ja") for q in ("コラボカフェ ゲーム 開催決定", "コラボカフェ アプリ 開催", "コラボグッズ 受注 ゲーム", "ポップアップストア ゲーム 開催",
                             "一番くじ ゲーム 発売", "プライズ ゲーム キャラ 登場", "site:collabo-cafe.com ゲーム", "site:animatetimes.com コラボカフェ",
                             "公式ショップ 新商品 ゲーム", "受注生産 グッズ ゲーム")]
GNEWS += [(q, "zh-CN") for q in ("联动咖啡厅 游戏", "主题咖啡 联动 二次元", "官方周边 上新", "游戏 联名 周边 上线", "谷子 新品 游戏 官方", "一番赏 游戏")]
GNEWS += [(q, "ko") for q in ("콜라보 카페 게임 오픈", "공식 굿즈 출시 게임", "팝업스토어 게임 개최", "굿즈 사전예약 게임")]
