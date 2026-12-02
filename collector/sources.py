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
YOUTUBE = [
    # Games (Korean official channels where they exist)
    {"name": "블루 아카이브", "id": "UCj0iColXMAjPA92rH-AXVGQ"},
    {"name": "넥슨게임즈", "id": "UC-6qtVCwR1osIN1SWl90yKw"},
    {"name": "원신", "id": "UCcum1rCJ5GJeQ_xv0xrohqg"},
    {"name": "붕괴: 스타레일", "id": "UCH33CJMcI0XZUpIhWRHiUuw"},
    {"name": "붕괴3rd", "id": "UCHnxdu0qphnV3vrERNtCqpw"},
    {"name": "젠레스 존 제로", "id": "UC7JVpBCT3Ckki9JuDgePzTw"},
    {"name": "Honkai: Nexus Anima", "id": "UCkkHvF8VV0YxTnDA-5dhIHg"},
    {"name": "호요버스", "id": "UC8_E5PotfVZPkS5K8gqCDyg"},
    {"name": "명조", "id": "UC0Bi5KMcECRVYis5Gb_ZYZQ"},
    {"name": "쿠로게임즈", "id": "UCvuZ6oamhBF85Fkczwo_Fgw"},
    {"name": "명일방주 (Yostar)", "id": "UCR0J2NYGuC8epsa1O4DMmXQ"},
    {"name": "명일방주: 엔드필드", "id": "UCIf9gYpmmIJV7flBhUhuqYQ"},
    {"name": "승리의 여신: 니케", "id": "UCzoVPjV8FF2om0Zj3XRPwVw"},
    {"name": "SHIFT UP", "id": "UC25YFZ8VvC2fcxGOtnFjbrQ"},
    {"name": "트릭컬 (에피드게임즈)", "id": "UCI37oS0O5OlmQNeiyIywEAQ"},
    {"name": "에픽세븐", "id": "UC4dV8Fy1GiqjxU4OQ6ZoKWw"},
    {"name": "우마무스메", "id": "UC3lnBCH3-c11JHhCiehd7Aw"},
    {"name": "Cygames", "id": "UCU3MNBzIn5j2j38OpYdSkog"},
    {"name": "소녀전선2", "id": "UCvb5TveG7ig90QXqsZ3SMaA"},
    {"name": "리버스: 1999", "id": "UCFEQZ0y9XtQ-nrt_If4qj2g"},
    {"name": "듀엣 나이트 어비스", "id": "UCZjxFT0V1okizB35J0f1C1Q"},
    {"name": "Ananta", "id": "UCseZPfAfZtmZwQfqwcklMXA"},
    {"name": "페르소나5: 더 팬텀 X", "id": "UCJVvGWkPHv-jHxijkAyk2Og"},
    {"name": "블루 프로토콜: 스타 레조넌스", "id": "UCZlmYGyCBdW98VjfWAgY-lQ"},
    {"name": "가디언 테일즈", "id": "UCoxTZ3AhKclE7GUmTNE1HrA"},
    {"name": "카운터사이드", "id": "UCvNBKDs5bGeftQOiQEadCqA"},
    # Anime
    {"name": "Aniplex", "id": "UC14QT5j2nQI8lKBCGtrrBQA"},
    {"name": "KADOKAWAanime", "id": "UCY5fcqgSrQItPAX_Z5Frmwg"},
    # VTuber
    {"name": "hololive", "id": "UCJFZiqLMntJufDCHc6bQixg"},
    {"name": "스텔라이브", "id": "UC2b4WRE5BZ6SIUWBeJU8rwg"},
    {"name": "니지산지 KR", "id": "UCStzBFfjwFYb0qSYHnzFZvw"},
]
