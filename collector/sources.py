"""Source list for the collector. Edit this file to add or remove sources.

region: KR, CN, JP, GL
"""

FEEDS = [
    # Korea
    {"name": "인벤", "url": "https://www.inven.co.kr/webzine/news/rss.php", "region": "KR", "domain": "inven.co.kr"},
    {"name": "루리웹", "url": "https://bbs.ruliweb.com/news/board/1004/rss", "region": "KR", "domain": "ruliweb.com"},  # mobile news
    {"name": "루리웹", "url": "https://bbs.ruliweb.com/news/board/1001/rss", "region": "KR", "domain": "ruliweb.com"},  # console news
    {"name": "게임메카", "url": "https://www.gamemeca.com/rss.php", "region": "KR", "domain": "gamemeca.com"},
    # Japan
    {"name": "4Gamer", "url": "https://www.4gamer.net/rss/smartphone/smartphone_index.xml", "region": "JP", "domain": "4gamer.net"},
    {"name": "4Gamer", "url": "https://www.4gamer.net/rss/index.xml", "region": "JP", "domain": "4gamer.net"},
    {"name": "電ファミ", "url": "https://news.denfaminicogamer.jp/feed", "region": "JP", "domain": "denfaminicogamer.jp"},
    {"name": "インサイド", "url": "https://www.inside-games.jp/rss/index.rdf", "region": "JP", "domain": "inside-games.jp"},
    {"name": "AUTOMATON", "url": "https://automaton-media.com/feed/", "region": "JP", "domain": "automaton-media.com"},
    # Anime / VTuber
    {"name": "アニメ!アニメ!", "url": "https://animeanime.jp/rss/index.rdf", "region": "JP", "domain": "animeanime.jp"},
    {"name": "Crunchyroll", "url": "https://cr-news-api-service.prd.crunchyrollsvc.com/v1/en-US/rss", "region": "GL", "domain": "crunchyroll.com"},
    {"name": "Anime Corner", "url": "https://animecorner.me/feed/", "region": "GL", "domain": "animecorner.me"},
    {"name": "MoguLive", "url": "https://www.moguravr.com/feed/", "region": "JP", "domain": "moguravr.com"},
    {"name": "hololive", "url": "https://hololive.hololivepro.com/news/feed/", "region": "JP", "domain": "hololivepro.com"},
    # China / Global
    {"name": "QooApp", "url": "https://news.qoo-app.com/feed", "region": "GL", "domain": "qoo-app.com"},
    {"name": "触乐", "url": "https://www.chuapp.com/feed", "region": "CN", "domain": "chuapp.com"},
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
    # Azur Lane (no Korean official channel found)
    {"name": "벽람항로 (일본)", "id": "UCnUzafAtfncBzTml2muIUEQ"},
    {"name": "벽람항로 (Yostar)", "id": "UCPeJaqP6WgxUVDcpYkXZKMQ"},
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
    {"name": "림버스 컴퍼니 (ProjectMoon)", "id": "UCpqyr6h4RCXCEswHlkSjykA"},
    {"name": "브라운더스트2", "id": "UCmnj4VhKgycXSq3-GrQhhgQ"},
    {"name": "에픽세븐", "id": "UC4dV8Fy1GiqjxU4OQ6ZoKWw"},
    {"name": "아우터플레인", "id": "UCj3n-ek2lSiQygcnV37GVTg"},
    {"name": "카운터사이드", "id": "UCvNBKDs5bGeftQOiQEadCqA"},
    {"name": "가디언 테일즈", "id": "UCoxTZ3AhKclE7GUmTNE1HrA"},
    {"name": "카오스 제로 나이트메어", "id": "UCniAsoSWiHsfeCJNJPZ0Jzg"},
    {"name": "로스트 소드", "id": "UCvb8orEp01kckmXnWLWMHSQ"},
    # Other subculture games
    {"name": "소녀전선2", "id": "UCmDodc4RZZHh8yRJP2aAuIQ"},
    {"name": "듀엣 나이트 어비스", "id": "UCZjxFT0V1okizB35J0f1C1Q"},
    {"name": "Ananta", "id": "UCseZPfAfZtmZwQfqwcklMXA"},
    {"name": "이환 (NTE)", "id": "UCIc-uir_VVR8D2RlUyP29Aw"},
    {"name": "페르소나5: 더 팬텀 X", "id": "UCJVvGWkPHv-jHxijkAyk2Og"},
    {"name": "블루 프로토콜: 스타 레조넌스", "id": "UCZlmYGyCBdW98VjfWAgY-lQ"},
    {"name": "인피니티 니키", "id": "UCb9j4NrCfwOZucU0VQunegA"},
    {"name": "애쉬 에코즈", "id": "UCwMWa-iUa4Tzg1bT7ZxWHew"},
    {"name": "실버 앤 블러드", "id": "UCUkcT3HFr70UbX-0YZjK2gQ"},
    {"name": "에테르 게이저", "id": "UCOQQOafLaOY8TENJApgMKgw"},
    {"name": "에테리아: 리스타트", "id": "UCTwfDhhMPdeHSvRrIwdDRlw"},
    {"name": "러브 앤 딥스페이스", "id": "UCSYnLE11DE8q5Q9eqbG5eTw"},
    {"name": "타워 오브 판타지", "id": "UC1NbDLZjc41RQk-pV94mu_A"},
    {"name": "Path to Nowhere", "id": "UCvYsNXlwS6ZTkG0BzCGNjFQ"},
    {"name": "학원 아이돌마스터", "id": "UC2dXx-3RXeeP8hA5AGt8vuw"},
    {"name": "아이돌마스터", "id": "UCe3uJZIjfYwNNR0S6W3GvEA"},
    {"name": "뱅드림", "id": "UCN-bFIdJM0gQlgX7h6LKcZA"},
    {"name": "러브라이브! 하스노소라", "id": "UCxUgvwrVfqVpyak4cuKcevQ"},
    # Anime
    {"name": "Aniplex", "id": "UC14QT5j2nQI8lKBCGtrrBQA"},
    {"name": "KADOKAWAanime", "id": "UCY5fcqgSrQItPAX_Z5Frmwg"},
    # VTuber
    {"name": "hololive", "id": "UCJFZiqLMntJufDCHc6bQixg"},
    {"name": "스텔라이브", "id": "UC2b4WRE5BZ6SIUWBeJU8rwg"},
    {"name": "니지산지 KR", "id": "UCStzBFfjwFYb0qSYHnzFZvw"},
]
