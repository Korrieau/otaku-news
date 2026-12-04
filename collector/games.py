"""Subculture game dictionary. Each entry: Korean name first, then aliases (JP / CN / EN / abbreviations).

Every alias is used as a keyword to keep news about the game. The first name is the Korean display name.
Add a line to track a new game. Chinese TapTap titles tagged 二次元 are added automatically at runtime.
"""

GAMES = [
    # HoYoverse
    ["원신", "原神", "Genshin Impact", "Genshin"],
    ["붕괴: 스타레일", "崩壊：スターレイル", "崩坏：星穹铁道", "Honkai: Star Rail", "スタレ", "스타레일"],
    ["젠레스 존 제로", "ゼンレスゾーンゼロ", "绝区零", "Zenless Zone Zero", "ゼンゼロ", "젠존제"],
    ["붕괴3rd", "崩壊3rd", "崩坏3", "Honkai Impact 3rd"],
    ["붕괴: 넥서스 아니마", "崩坏：因缘精灵", "Honkai: Nexus Anima", "因缘精灵"],
    ["쁘띠 플래닛", "星布谷地", "Petit Planet", "プチプラネット"],
    ["미기", "未定事件簿", "Tears of Themis"],
    # Kuro / Hypergryph / Yostar
    ["명조", "鳴潮", "鸣潮", "Wuthering Waves"],
    ["퍼니싱: 그레이 레이븐", "パニシング：グレイレイヴン", "战双帕弥什", "Punishing: Gray Raven", "パニグレ"],
    ["명일방주", "アークナイツ", "明日方舟", "Arknights"],
    ["명일방주: 엔드필드", "アークナイツ：エンドフィールド", "明日方舟：终末地", "Arknights: Endfield", "エンドフィールド", "终末地", "엔드필드"],
    ["블루 아카이브", "ブルーアーカイブ", "ブルアカ", "蔚蓝档案", "Blue Archive", "블아"],
    ["벽람항로", "アズールレーン", "碧蓝航线", "Azur Lane", "アズレン"],
    ["아주르 프로밀리아", "アズールプロミリア", "蓝色星原：旅谣", "蓝色星原", "Azur Promilia"],
    ["스텔라 소라", "ステラソラ", "星塔旅人", "Stella Sora"],
    ["헤븐 번즈 레드", "ヘブンバーンズレッド", "ヘブバン", "炽焰天穹", "Heaven Burns Red"],
    ["작혼", "雀魂", "Mahjong Soul"],
    ["메멘토 모리", "メメントモリ", "memento mori"],
    # Korean-made
    ["승리의 여신: 니케", "勝利の女神：NIKKE", "胜利女神：妮姬", "NIKKE", "Goddess of Victory: Nikke", "니케"],
    ["트릭컬 리바이브", "トリッカル", "Trickcal", "트릭컬"],
    ["림버스 컴퍼니", "Limbus Company", "リンバスカンパニー", "边狱公司", "림버스"],
    ["브라운더스트2", "ブラウンダスト2", "Brown Dust 2", "브더2"],
    ["에픽세븐", "エピックセブン", "第七史诗", "Epic Seven", "에픽 세븐"],
    ["아우터플레인", "アウタープレーン", "Outerplane"],
    ["카운터사이드", "カウンターサイド", "Counter:Side", "CounterSide"],
    ["가디언 테일즈", "ガーディアンテイルズ", "坎公骑冠剑", "Guardian Tales"],
    ["카오스 제로 나이트메어", "カオスゼロナイトメア", "Chaos Zero Nightmare", "카제나"],
    ["로스트 소드", "ロストソード", "Lost Sword"],
    ["에버소울", "エバーソウル", "Eversoul"],
    ["라스트 오리진", "ラストオリジン", "Last Origin", "라스트오리진"],
    ["몬길: STAR DIVE", "モンギル", "Mongil: Star Dive", "몬길"],
    ["미래시: 보이지 않는 미래", "미래시", "MIRESI", "ミライシ", "未来视"],
    ["어비스디아", "アビスディア", "Abyssdia"],
    ["파레이돌리아", "Pareidolia", "프로젝트 RX"],
    ["펄인블루", "パールインブルー", "Pearl in Blue"],
    ["일곱 개의 대죄: 오리진", "七つの大罪：Origin", "Seven Deadly Sins: Origin"],
    ["블루 프로토콜: 스타 레조넌스", "ブループロトコル：スターレゾナンス", "星痕共鸣", "Blue Protocol: Star Resonance"],
    ["마비노기 모바일", "Mabinogi Mobile"],
    ["프로젝트 C", "프로젝트 스피릿"],
    # Japan
    ["페이트 그랜드 오더", "Fate/Grand Order", "FGO", "命运-冠位指定", "페그오"],
    ["프로젝트 세카이", "プロジェクトセカイ", "プロセカ", "世界计划", "Project SEKAI", "Hatsune Miku: Colorful Stage", "프세카"],
    ["우마무스메", "ウマ娘", "赛马娘", "Umamusume", "우마무스메 프리티 더비"],
    ["학원 아이돌마스터", "学園アイドルマスター", "学マス", "Gakuen Idolmaster", "학마스"],
    ["아이돌마스터 신데렐라 걸즈", "シンデレラガールズ", "デレステ", "Cinderella Girls"],
    ["아이돌마스터 샤이니 컬러즈", "シャイニーカラーズ", "シャニマス", "Shiny Colors", "샤니마스"],
    ["아이돌마스터 밀리언 라이브", "ミリシタ", "ミリオンライブ", "Million Live"],
    ["그랑블루 판타지", "グランブルーファンタジー", "グラブル", "碧蓝幻想", "Granblue Fantasy"],
    ["프린세스 커넥트", "プリンセスコネクト", "プリコネ", "公主连结", "Princess Connect", "프리코네"],
    ["섀도우버스", "シャドウバース", "Shadowverse"],
    ["뱅드림", "バンドリ", "ガルパ", "BanG Dream", "梦想协奏曲"],
    ["러브라이브", "ラブライブ", "Love Live", "スクフェス"],
    ["러브라이브! 하스노소라 여학원 스쿨 아이돌 클럽", "蓮ノ空女学院スクールアイドルクラブ", "蓮ノ空", "リンクラ"],
    ["마계 입문 이루마 군", "魔入りました！入間くん", "入間くん"],
    ["앙상블 스타즈", "あんさんぶるスターズ", "あんスタ", "偶像梦幻祭", "Ensemble Stars"],
    ["아이돌리시 세븐", "アイドリッシュセブン", "アイナナ", "IDOLiSH7"],
    ["D4DJ", "D4DJ"],
    ["몬스터 스트라이크", "モンスターストライク", "モンスト", "Monster Strike"],
    ["파즐 앤 드래곤", "パズル＆ドラゴンズ", "パズドラ", "Puzzle & Dragons"],
    ["어나더 에덴", "アナザーエデン", "Another Eden"],
    ["블리치 브레이브 소울즈", "BLEACH Brave Souls", "ブレソル"],
    ["이세계 퀄텟 / 코노스바", "このファン", "KonoSuba"],
    ["마기아 엑세드라", "マギアエクセドラ", "Magia Exedra", "まどマギ"],
    ["니어 오토마타", "NieR"],
    ["원펀맨", "ワンパンマン"],
    ["유희왕 마스터 듀얼", "遊戯王 マスターデュエル", "Master Duel"],
    ["테일즈 오브", "テイルズ オブ", "Tales of"],
    ["디즈니 트위스티드 원더랜드", "ツイステッドワンダーランド", "ツイステ", "Twisted-Wonderland"],
    ["도검난무", "刀剣乱舞", "Touken Ranbu"],
    ["홀로라이브 드림즈", "ホロライブドリームス", "ホロドリ", "hololive Dreams"],
    ["사쿠라 대전", "サクラ大戦"],
    ["시노비 넥서스 섬란 카구라", "閃乱カグラ", "シノビNEXUS", "Senran Kagura"],
    ["타이마닌", "対魔忍", "Taimanin"],
    ["페르소나5: 더 팬텀 X", "ペルソナ5：ザ・ファントム X", "女神异闻录：夜幕魅影", "Persona 5: The Phantom X", "P5X"],
    ["드래곤 퀘스트 워크", "ドラクエウォーク"],
    ["옥토패스 트래블러", "オクトパストラベラー", "Octopath Traveler"],
    ["단마치", "ダンまち", "DanMachi"],
    # China (and others)
    ["소녀전선", "ドールズフロントライン", "少女前线", "Girls' Frontline", "소전"],
    ["소녀전선2: 망명", "ドールズフロントライン2", "少女前线2：追放", "Girls' Frontline 2", "소전2"],
    ["소녀전선: 블루코버넌트", "少女前线：蓝蝶契约", "Girls' Frontline: The Lunasia Covenant", "블루코버넌트"],
    ["뉴럴 클라우드", "ニューラルクラウド", "少前：云图计划", "Neural Cloud"],
    ["리버스: 1999", "リバース：1999", "重返未来：1999", "Reverse: 1999"],
    ["무기미도", "無期迷途", "无期迷途", "Path to Nowhere"],
    ["듀엣 나이트 어비스", "デュエットナイトアビス", "二重螺旋", "Duet Night Abyss"],
    ["이환", "異環", "异环", "Neverness to Everness", "NTE"],
    ["아난타", "无限大", "Ananta", "Project Mugen"],
    ["인피니티 니키", "インフィニティニキ", "无限暖暖", "Infinity Nikki", "니키"],
    ["러브 앤 딥스페이스", "恋と深空", "恋与深空", "Love and Deepspace"],
    ["스트리노바", "ストリノヴァ", "卡拉彼丘", "Strinova"],
    ["백야극광", "白夜極光", "白夜极光", "Alchemy Stars"],
    ["음양사", "陰陽師", "阴阳师", "Onmyoji"],
    ["에테르 게이저", "エーテルゲイザー", "深空之眼", "Aether Gazer"],
    ["스노우브레이크", "スノウブレイク", "尘白禁区", "Snowbreak"],
    ["레조넌스 솔스티스", "レゾナンス", "雷索纳斯", "Resonance Solstice"],
    ["망각전야", "忘却前夜", "Morimens"],
    ["실버 팰리스", "白银之城", "白銀の城", "Silver Palace"],
    ["적조: 제로 에라", "赤潮：零纪元", "Red Tide"],
    ["교착전선", "交错战线", "Cross Core"],
    ["스워드 오브 콘발라리아", "鈴蘭の剣", "铃兰之剑", "Sword of Convallaria"],
    ["애쉬 에코즈", "白荆回廊", "Ash Echoes"],
    ["엑스아스트리스", "Exastris", "代号：鸢"],
    ["가디스 오더", "Goddess Order"],
    ["교향 시공", "交响", "超自然行动组"],
    ["데스티니 차일드", "デスティニーチャイルド", "Destiny Child"],
    # VTuber
    ["홀로라이브", "ホロライブ", "hololive", "hololive production", "ホロスターズ"],
    ["니지산지", "にじさんじ", "NIJISANJI"],
    ["스텔라이브", "Stellive", "스텔라이브"],
    ["이세계아이돌", "이세돌", "ISEGYE IDOL"],
    ["플레이브", "PLAVE"],
    ["VSPO!", "ぶいすぽっ", "VSPO"],
    ["Neo-Porte", "ネオポルテ"],
]

# Companies / labels: keyword only (not used as display names)
COMPANIES = ['鹰角网络', 'Hypergryph', '米哈游', 'miHoYo', 'HoYoverse', '호요버스', '库洛游戏', 'Kuro Games', '쿠로게임즈', 'SHIFT UP', '시프트업', 'Project Spirits', '넥슨게임즈', 'NEXON Games', 'Yostar', '요스타', 'Cygames', 'サイゲームス']

# English titles from Wikipedia "List of gacha games" (keyword only)
WIKI_EN = ['A3!', 'Action Taimanin', 'Alchemy Stars', 'Another Eden', 'Arknights', 'Arknights: Endfield', 'Artery Gear: Fusion', 'Azur Lane', 'BanG Dream! Girls Band Party!', 'Bleach: Brave Souls', 'Blue Archive', 'Blue Protocol: Star Resonance', 'Brave Frontier', 'Chaos Zero Nightmare', 'D4DJ Groovy Mix', 'DanMachi: Memoria Freese', 'Disney Twisted-Wonderland', 'Dragalia Lost', 'Dragon Ball Z: Dokkan Battle', 'Duet Night Abyss', 'Ensemble Stars!! Music', 'Epic Seven', 'Fate/Grand Order', 'Final Fantasy Brave Exvius', 'Final Fantasy VII: Ever Crisis', 'Gakuen Idolmaster', 'Genshin Impact', "Girls' Frontline", "Girls' Frontline 2: Exilium", "Girls' Frontline: Neural Cloud", 'Goddess of Victory: Nikke', 'Granblue Fantasy', 'Heaven Burns Red', 'Hatsune Miku: Colorful Stage!', 'Hololive Dreams', 'Honkai Impact 3rd', 'Honkai: Star Rail', 'Identity V', 'Infinity Nikki', 'Kingdom Hearts χ', 'KonoSuba: Fantastic Days', 'Langrisser Mobile', 'Limbus Company', 'Love and Deepspace', 'Love Live! School Idol Festival', 'Magia Exedra', 'Magia Record', 'Naruto Shippuden: Ultimate Ninja Blazing', 'Neverness to Everness', 'Nier Reincarnation', 'Ni no Kuni: Cross Worlds', 'Onmyōji', 'Octopath Traveler: Champions of the Continent', 'One Piece Bounty Rush', 'One Piece Treasure Cruise', 'Path To Nowhere', 'Persona 5: The Phantom X', 'IDOLA: Phantasy Star Saga', 'Pokémon Masters EX', 'Princess Connect! Re:Dive', 'Punishing: Gray Raven', 'Reverse: 1999', 'Schoolgirl Strikers 2/Twinkle Melodies', 'SD Gundam Capsule Fighter Online', 'Seven Knights', 'Seven Knights 2', 'Shin Megami Tensei: Liberation Dx2', 'Shoujo Kageki Revue Starlight -Re LIVE-', 'SINoALICE', 'Solo Leveling: ARISE', 'Stella Sora', 'Sword Art Online: Integral Factor', 'Tears of Themis', 'The Seven Deadly Sins: Grand Cross', 'Tokyo 7th Sisters', 'Tokyo Afterschool Summoners', 'Touhou LostWord', 'Touken Ranbu: Online', 'Tower of Fantasy', 'The Alchemist Code', 'Trickcal: Chibi Go', 'Uma Musume: Pretty Derby', 'Uta no Prince-sama Shining Live', 'War of the Visions: Final Fantasy Brave Exvius', 'White Cat Project', 'Wuthering Waves', 'Zenless Zone Zero']

# Traditional Chinese (Taiwan) titles for major games
GAMES_TW = [
    ["블루 아카이브", "蔚藍檔案"], ["붕괴: 스타레일", "崩壞：星穹鐵道"], ["젠레스 존 제로", "絕區零"], ["승리의 여신: 니케", "勝利女神：妮姬"],
    ["우마무스메", "賽馬娘"], ["프로젝트 세카이", "世界計畫"], ["벽람항로", "碧藍航線"], ["소녀전선", "少女前線"], ["명일방주", "明日方舟"],
    ["페이트 그랜드 오더", "命運-冠位指定"], ["학원 아이돌마스터", "學園偶像大師"], ["프린세스 커넥트", "超異域公主連結"], ["붕괴3rd", "崩壞3rd"],
    ["원신", "原神"], ["명조", "鳴潮"], ["트릭컬 리바이브", "Trickcal"], ["에픽세븐", "第七史詩"], ["리버스: 1999", "重返未來：1999"],
]
GAMES += GAMES_TW

# Major anime / manga IPs (for collab, goods and anime news)
ANIME_IPS = [
    ["진격의 거인", "進撃の巨人", "進擊的巨人", "进击的巨人", "Attack on Titan"], ["귀멸의 칼날", "鬼滅の刃", "鬼滅之刃", "鬼灭之刃", "Demon Slayer"],
    ["주술회전", "呪術廻戦", "咒術迴戰", "咒术回战", "Jujutsu Kaisen"], ["체인소 맨", "チェンソーマン", "鏈鋸人", "Chainsaw Man"],
    ["원피스", "ONE PIECE", "航海王", "海贼王"], ["나루토", "NARUTO", "火影忍者"], ["드래곤볼", "ドラゴンボール", "七龍珠", "Dragon Ball"],
    ["죠죠의 기묘한 모험", "ジョジョ", "JOJO的奇妙冒險", "JoJo's Bizarre Adventure", "JOJO"], ["원펀맨", "ワンパンマン", "一拳超人", "One-Punch Man"],
    ["스파이 패밀리", "SPY×FAMILY", "間諜家家酒", "Spy x Family"], ["장송의 프리렌", "葬送のフリーレン", "葬送的芙莉蓮", "Frieren"],
    ["최애의 아이", "推しの子", "我推的孩子", "Oshi no Ko"], ["블루 록", "ブルーロック", "藍色監獄", "Blue Lock"],
    ["약사의 혼잣말", "薬屋のひとりごと", "藥師少女的獨語", "The Apothecary Diaries"], ["하이큐", "ハイキュー", "排球少年", "Haikyu"],
    ["하츠네 미쿠", "初音ミク", "初音未來", "Hatsune Miku"], ["에반게리온", "エヴァンゲリオン", "エヴァ", "福音戰士", "Evangelion"],
    ["건담", "ガンダム", "鋼彈", "高达", "Gundam"], ["세일러 문", "セーラームーン", "美少女戰士", "Sailor Moon"], ["명탐정 코난", "名探偵コナン", "名偵探柯南", "Detective Conan"],
    ["마법소녀 마도카 마기카", "まどか☆マギカ", "魔法少女小圓", "Madoka"], ["Re:제로", "リゼロ", "Re:從零開始", "Re:Zero"],
    ["전생했더니 슬라임이었던 건에 대하여", "転生したらスライムだった件", "轉生史萊姆", "Slime"], ["소드 아트 온라인", "ソードアート・オンライン", "刀劍神域", "Sword Art Online"],
    ["봇치 더 록", "ぼっち・ざ・ろっく", "孤獨搖滾", "Bocchi the Rock"], ["나의 히어로 아카데미아", "僕のヒーローアカデミア", "我的英雄學院", "My Hero Academia"],
    ["은혼", "銀魂", "Gintama"], ["동방 프로젝트", "東方Project", "東方", "Touhou"], ["포켓몬", "ポケモン", "寶可夢", "Pokémon"],
    ["그 비스크 돌은 사랑을 한다", "着せ恋", "その着せ替え人形は恋をする", "My Dress-Up Darling"],
    ["단다단", "ダンダダン", "膽大黨", "Dandadan"], ["카구야 님은 고백받고 싶어", "かぐや様", "Kaguya-sama"], ["봇치", "ぼっち"],
]
GAMES += [
    ["마법소녀의 마녀재판", "魔法少女ノ魔女裁判", "まのさば", "Manosaba", "Magical Girl Witch Trials"],
    ["마법소녀의 인습촌", "魔法少女ノ因習村"],
    ["바이스 슈발츠 온라인", "ヴァイスシュヴァルツ オンライン", "ヴァイスシュヴァルツオンライン", "ヴァイスシュヴァルツ", "Weiss Schwarz"],
    ["PUKEY GODDESS SHOT TRICK", "PUKEY GODDESS", "Drunken Goddess Reflux", "ゲロ女神"],
    ["어나더 에덴", "アナザーエデン", "アナデン", "Another Eden", "아나덴"], ["약사의 혼잣말", "薬屋のひとりごと", "Apothecary Diaries"],
    ["몬스터 헌터 나우", "モンハンNow", "モンハンNOW", "Monster Hunter Now", "몬헌 나우"], ["몬스터 헌터", "モンスターハンター", "モンハン", "Monster Hunter", "몬헌"],
    ["단간론파", "ダンガンロンパ", "Danganronpa"], ["슈타인즈 게이트", "シュタインズ・ゲート", "STEINS;GATE"],
    ["아틀리에 시리즈", "アトリエ", "Atelier"], ["페르소나", "ペルソナ", "Persona"], ["궤적 시리즈", "軌跡シリーズ", "Trails"],
    ["블루 프로토콜", "ブループロトコル", "Blue Protocol"], ["테일즈 오브", "テイルズ オブ", "Tales of"],
    ["이터널 리턴", "エターナルリターン", "永恒轮回", "Eternal Return"], ["모리멘스", "忘却前夜：Morimens", "Morimens"],
    ["에테리아: 리스타트", "Etheria: Restart", "解限机"], ["실버 앤 블러드", "Silver and Blood", "白银之城"],
    ["세븐나이츠 리버스", "Seven Knights Re:BIRTH", "セブンナイツ リバース", "세나 리버스"], ["세븐나이츠 키우기", "Seven Knights Idle Adventure"],
    ["클로저스", "Closers", "クローザーズ"], ["엘소드", "Elsword", "エルソード"], ["별이되어라2", "별이되어라 2", "Dragon Blaze 2"],
    ["아르케랜드", "Arcaland", "アルケランド"], ["블리치 브레이브 소울즈", "BLEACH Brave Souls", "ブレソル"],
    ["나 혼자만 레벨업: ARISE", "나혼렙 어라이즈", "俺だけレベルアップな件：ARISE", "Solo Leveling: ARISE"],
    ["신의 탑: 새로운 세계", "Tower of God: New World", "神之塔：NEW WORLD"], ["그랑사가", "Gran Saga", "グランサガ"],
    ["일곱 개의 대죄: 그랜드 크로스", "칠대죄 그크", "グラクロ", "Grand Cross"], ["데이트 어 라이브: 스피릿 플레지", "Spirit Pledge"],
    ["주술회전 팬텀 퍼레이드", "ファンパレ", "Jujutsu Kaisen Phantom Parade"],
    ["디스가이아", "ディスガイア", "Disgaea"], ["로드 오브 히어로즈", "Lord of Heroes"], ["드래곤볼 레전즈", "ドラゴンボール レジェンズ", "Dragon Ball Legends"],
    ["원피스 바운티 러시", "バウンティラッシュ", "One Piece Bounty Rush"], ["쿠키런: 킹덤", "Cookie Run: Kingdom", "クッキーラン：キングダム"],
    ["어나더 에덴", "アナザーエデン", "Another Eden"], ["옥토패스 트래블러", "オクトパストラベラー", "Octopath Traveler"],
    ["마기아 엑세드라", "マギアエクセドラ", "Magia Exedra"], ["샤이니 컬러즈", "シャニマス", "Shiny Colors"], ["아이돌리 프라이드", "IDOLY PRIDE"],
    ["원펀맨: 최강의 남자", "One Punch Man: The Strongest"], ["트위스티드 원더랜드", "Twisted-Wonderland", "ツイステ"],
]
GAMES += ANIME_IPS

# In-development / upcoming subculture games (2026-2027). Korean display name first.
DEV_GAMES = [
    # Korea
    ["아스트라에 오라티오", "Astrae Oratio"], ["리밋 제로 브레이커스", "Limit Zero Breakers"], ["프로젝트 스피릿", "Project Spirits"],
    ["파레이돌리아", "Pareidolia", "프로젝트 RX"], ["펄인블루", "パールインブルー", "Pearl in Blue"], ["미래시: 보이지 않는 미래", "미래시", "MIRESI", "ミライシ", "未来视"],
    ["몬길: STAR DIVE", "MONGIL: STAR DIVE"], ["어비스디아", "アビスディア", "Abyssdia"], ["일곱 개의 대죄: 오리진", "七つの大罪：Origin"],
    # Japan
    ["아르카나디아 글림 개더러즈", "アルカナディア", "Arcanadea"], ["도검난무 퍼즈기리", "刀剣乱舞ぱずぎり"], ["스파클링크 스타즈", "スパークリンクスターズ"],
    ["다이브로스 코어", "ダイブロス・コア"], ["테크로노스", "テクロノス"], ["아스터코드", "アスターコード", "ASTERCORD"], ["비 갠 뒤 맑은 소녀", "雨のちハレ女", "Rainy Day, Sunny Girl", "비 온 뒤 맑은 소녀"],
    ["마법소녀 인습촌", "魔法少女ノ因習村"], ["홀로라이브 드림즈", "ホロライブドリームス"],
    # China
    ["허환", "虚环", "Virtual Ring"], ["그녀의 메아리", "他予回声", "IDOL a TOUCH away"], ["시간의 종", "时之铃"],
    ["사랑의 침묵 법칙", "爱的缄默法则"], ["코드명 캐넌", "代号：坎农"], ["이인지하", "异人之下"], ["진혼가 왕의 귀환", "镇魂街王者归来"],
    ["오육칠: 암영교봉", "伍六七：暗影交锋"], ["궤비지주: 우자", "诡秘之主：愚者"], ["영혼조석: 식월", "灵魂潮汐：蚀月", "Soul Tide: Eclipse"], ["군성만카", "群星漫卡"],
    ["만물계약", "万物契约"], ["바르사푸라", "Varsapura"], ["오버필드", "开放空间", "Overfield"], ["무한대", "无限大", "Ananta"],
    ["붕괴: 넥서스 아니마", "崩坏：因缘精灵"], ["소녀전선: 블루코버넌트", "少女前线：蓝蝶契约"], ["실버 팰리스", "白银之城"],
    ["번 노아 블레이즈", "Burn Noah Blaze", "バーン・ノア・ブレイズ", "번 노어 블레이즈", "반 노아 블레이즈", "불완전 연소", "不完全燃烧", "Burn Nor Blaze"],
    ["바르사푸라", "雨雾之城"], ["프롬 스타더스트", "来自星尘", "Exodus from Stardust"], ["망월", "望月", "Moon Gaze", "Wang Yue", "Wangyue"],
    ["물화미신", "物华弥新"], ["신월동행", "新月同行"], ["교착전선", "交错战线"], ["피오라스 소울", "Fyoras Soul"],
    ["리와인딩 케이던스", "Rewinding Cadence"], ["쿠로 프로젝트 썬", "Project SUN"], ["쿠로 프로젝트 나미", "Project NAMI"],
    ["체이싱 칼레이도라이더", "追逐卡蕾多", "Chasing Kaleidorider", "칼레이도라이더", "칼레이도 라이더", "Kaleidorider", "Kaleido Rider"],
    ["테르비스", "Terbis"], ["스칼렛 타이드: 제로에라", "Scarlet Tide: ZeroERA"],
    ["프로젝트 2/3", "Project 2/3"], ["브링어", "Bringer"], ["슬립리스 와일즈", "Sleepless Wilds"], ["나 혼자만 레벨업: 카르마", "Solo Leveling: KARMA"],
    ["샹그릴라 프론티어: 일곱 거신", "Shangri-La Frontier: The Seven Colossi"], ["위스퍼본", "Whisperborne"], ["애저 헤이븐", "Azure Haven", "창람의 피난처", "苍蓝避风港"],
    ["나루토 모바일", "Naruto Mobile", "火影忍者手游"], ["스타투유", "StarToU"], ["메다로트 S", "Medabots S", "メダロットS"], ["가디언 메이든", "Guardian Maiden"],
    ["산리오 카와이 미 라이브", "Sanrio Kawaii Me Live"], ["씨 오브 렘넌츠", "Sea of Remnants"], ["체인소 맨 모바일", "Chainsaw Man Mobile"],
    ["데드 어카운트", "Dead Account: Two Blue Flames"], ["KOF: 레전드", "KOF: Legend"],
    ["코노스바 마치스바", "Konosuba: Machi-suba"], ["랑그릿사: 검의 바다", "Langrisser: Sea of Sword"], ["루민: 시공의 메아리", "Lumin Echo Of Spacetime"],
    ["무직전생: 메아리의 연대기", "Mushoku Tensei: Chronicle of Echoes"], ["노더스폴", "Nodusfall"], ["도원암귀: 크림슨 인페르노", "Tougen Anki: Crimson Inferno", "桃源暗鬼 Crimson Inferno", "도원안귀"],
    ["드래곤 퀘스트 RPG: 저주받은 나무와 선택받은 섬", "The Cursed Tree and the Chosen Isle"], ["시간의 종", "Time Bell", "Bell of Time"],
]
GAMES += DEV_GAMES

# Korean names for new Chinese games auto-found on TapTap (machine translation of titles reads badly).
CN_KO = {
    "追逐卡蕾多": "체이싱 칼레이도라이더",
    "不完全燃烧": "번 노아 블레이즈",
    "绿梦：时空之声": "녹몽: 시공의 소리", "夜幕之下": "야막지하", "篮球少女：飞跃巅峰": "농구소녀: 비약의 정점", "绯月絮语": "비월서어",
    "乱涂彩世界": "난도채세계", "卡厄思梦境": "카오스 제로 나이트메어", "吉星派对": "아스트럴 파티", "米塔": "미타", "望月": "망월", "深渊之歌": "심연의 노래",
    "漫画群星：大集结": "만화군성: 대집결", "归环": "귀환", "暮色大师": "모색대사", "纸房子": "종이집", "凹凸世界：彩虹收藏家": "요철세계: 레인보우 컬렉터",
    "永恒与星辰与日常": "영원과 별과 일상", "本茶纲目": "본차강목", "魔法少女まどか☆マギカ Magia Exedra": "마법소녀 마도카☆마기카 마기아 엑세드라",
    "FAREIDOLIA": "페어리돌리아", "苍蓝避风港": "창람의 피난처", "咒术回战 幻影夜行": "주술회전 팬텀 퍼레이드", "幻想之都的黑猫": "환상 도시의 검은 고양이",
    "龙族：最后的旅行": "용족: 마지막 여행", "雪松": "설송", "空灵诗篇": "공령시편", "霓虹人生": "네온 라이프", "怪兽8号 The Game": "괴수 8호 THE GAME",
    "暂时叫它：天字七六": "천자칠육(가제)", "烣境": "회경", "星途天城": "성도천성", "终末余烬": "종말의 잔불", "爱丽丝的衣橱": "앨리스의 옷장",
    "约定之日": "약속의 날", "魔女之泉4": "마녀의 샘 4", "环外": "환외", "代号：UH": "코드네임 UH", "代号：夜莺": "코드네임 나이팅게일",
    "Project：Reborn": "프로젝트 리본", "叛逆神魂": "반역신혼", "夜光": "야광", "我的回合": "마이 턴", "黑潮：深海觉醒": "흑조: 심해 각성",
    "青空之刃": "청공의 칼날", "人形觉醒": "인형각성", "寻迹": "심적", "雏蜂：深渊天使": "추봉: 심연의 천사", "大存有链": "대존재사슬",
    "临界指令": "임계지령", "幻想神姬": "환상신희", "七星传セブンスフィア": "칠성전 세븐스피어", "伊妮莉丝": "이니리스", "临界存在少女": "임계존재소녀",
    "铸塔者": "주탑자", "幻象回忆": "환상회억", "幻境回溯": "환경회소", "露希尔：光与暗的天秤": "루시엘: 빛과 어둠의 천칭", "初体计划": "초체계획",
}
# Not subculture games (casual / tools / wuxia): never auto-track.
CN_SKIP = {"我在地府打麻将", "想成为Galgame领域大神！！！", "外婆的手账本", "啮齿动物44号观察记录", "神明也没猜到结局（TapTap测试版）",
           "狐仙美人养成日记", "嘟嘟脸恶作剧", "大侠立志传：侠道相逢"}

# Games the user does not want tracked (also blocks auto-discovery and the upcoming list)
EXCLUDED = {"카운터사이드", "스노우브레이크", "尘白禁区", "킹스레이드 리버스", "KING's RAID RE:VERSE", "King's Raid RE:VERSE", "킹스 레이드 리버스",
            "환상수호전 스타 리프", "Suikoden STAR LEAP", "하이큐!! ALL 챌린저스", "Haikyuu!! ALL Challengers", "하이큐!! FLY HIGH", "ハイキュー!! FLY HIGH",
            "농구소녀: 비약의 정점", "篮球少女：飞跃巅峰", "진혼가 왕의 귀환", "镇魂街王者归来",
            "가디언 테일즈", "블루 프로토콜: 스타 레조넌스", "인피니티 니키", "뉴럴 클라우드",
            "에버소울", "어비스디아", "테일즈 오브", "옥토패스 트래블러", "몬스터 헌터 나우", "신월동행", "아우터플레인"}
# titles to drop everywhere (user asked to stop tracking these; SAMANSA is a short-film app, not subculture)
EXCL_RX = r"소녀전선(?!\s*2|\s*[:：]|\s*블루|\s*뉴럴|\s*결전|\s*시리즈)|少女前线(?!\s*2|\s*[:：])|Girls'? ?Frontline(?! ?2|:)|소전1|카운터 ?사이드|카사\b|COUNTER ?: ?SIDE|カウンターサイド|스노우 ?브레이크|스노브|Snowbreak|尘白|スノウブレイク|킹스 ?레이드|King'?s ?Raid|스타 ?리프|STAR LEAP|하이큐!! ?(ALL|FLY)|Haikyuu!! ?(ALL|FLY)|농구 ?소녀|篮球少女|진혼가|镇魂街|SAMANSA|사만사|サマンサ|가디언 ?테일즈|가테\b|ガーディアンテイルズ|坎公骑冠剑|Guardian Tales|스타 ?레조넌스|Star Resonance|星痕共鸣|スターレゾナンス|인피니티 ?니키|Infinity Nikki|无限暖暖|インフィニティニキ|뉴럴 ?클라우드|Neural Cloud|云图计划|ニューラルクラウド|에버소울|EVERSOUL|エバーソウル|어비스디아|ABYSSDIA|テイルズ オブ|Tales of (Crown|the Rays|Arise)|테일즈 ?오브|옥토패스|OCTOPATH|オクトパス|몬스터 ?헌터 ?나우|Monster Hunter Now|モンハンNow|モンスターハンターNow|신월동행|新月同行|아우터 ?플레인|OUTERPLANE|アウタープレーン"
# game-only exclusions (their anime/manga news stays)
EXCL_GAME_RX = r"원펀맨|ワンパンマン|One ?Punch|죠죠|ジョジョ|JoJo"
