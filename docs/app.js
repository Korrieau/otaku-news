/* OTAKU NEWS app v3 — RECRUIT (ANANTA) design system: dark bars, light Scope cards, Chaos File cover, 5 bottom tabs, PC side menu + detail pane */
(function () {
  "use strict";
  const REPO = "Korrieau/otaku-news";
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const store = { get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} } };

  // ---------- boot screen ----------
  const boot = $("#boot"), bootW = $("#bootW"), bootPct = $("#bootPct");
  let bootP = 0;
  function setBoot(p) { if (!boot || p <= bootP) return; bootP = p; bootW.style.setProperty("--p", p + "%"); bootPct.textContent = Math.round(p) + "%"; if (p >= 100) setTimeout(() => { boot.classList.add("out"); setTimeout(() => boot.remove(), 200); }, 180); }
  setBoot(12); setTimeout(() => setBoot(100), 3200);

  // ---------- constants ----------
  const CAT = { new: "신작", upd: "게임 소식", up2: "업데이트", iss: "이슈", ani: "애니·버튜버", evt: "콜라보", off: "행사", gds: "굿즈" };
  const RGN = { KR: "한국", CN: "중국", JP: "일본", TW: "대만", US: "미국", GL: "글로벌" };
  const catOf = (x) => (x.cat === "gds" || x.goods || /굿즈|피규어|グッズ|フィギュア|周边|手办/.test((x.title_orig || "") + x.title)) ? "gds" : (x.official || (x.upd === true && (x.cat === "upd" || !CAT[x.cat])) ? "up2" : CAT[x.cat] ? x.cat : "upd");
  const ANIME_SRC = new Set(["アニメ!アニメ!", "Crunchyroll", "Anime Corner"]);
  const RX = {
    vt: /VTuber|Vtuber|Vチューバー|バーチャル|ホロライブ|にじさんじ|hololive|nijisanji|버튜버|홀로라이브|니지산지|스텔라이브|이세계아이돌|VSPO|ぶいすぽ/i,
    manga: /漫画|マンガ|コミック|コミックス|連載|単行本|巻|만화|웹툰|연재|단행본|manga|comic|漫畫|连载/i,
    anime: /アニメ|TVアニメ|劇場版|放送|애니|극장판|anime|动画|動畫|新番/i,
  };
  const NAV = [["home", "홈", "HOME", "i-home"], ["news", "소식", "NEWS", "i-news"], ["update", "업데이트", "UPDATE", "i-upd"], ["sched", "일정", "SCHEDULE", "i-cal"], ["my", "내 게임", "MY GAME", "i-star"]];
  const TABS = {
    news: [["game", "게임"], ["new", "신작"], ["goods", "굿즈"], ["collab", "콜라보"], ["event", "행사"], ["anime", "애니"], ["manga", "만화"], ["video", "영상"], ["vtuber", "버튜버"], ["issue", "이슈"]],
    update: [["game", "게임별"], ["latest", "최신순"], ["official", "공식 공지"]],
    sched: [["all", "전체"], ["launch", "출시·테스트"], ["upd", "업데이트"], ["evt", "행사"], ["anime", "애니 방영"]],
    my: [["follow", "팔로우"], ["all", "전체 게임"]],
  };
  const ALIAS = { game: "news/game", new: "news/new", goods: "news/goods", collab: "news/collab", event: "news/event", anime: "news/anime", manga: "news/manga", video: "news/video", vtuber: "news/vtuber", issue: "news/issue", shop: "news/goods", animanga: "news/anime", media: "news/video", calendar: "sched", today: "home" };
  const SUB = { news: "game", update: "game", sched: "all", my: "follow" };

  let FEED = { items: [], videos: [], charts: [], briefing: [], anime: [], ranks: {} };
  const ST = { gameRg: "all", gameName: "", newSeg: "plan", aniSeg: "rank", updGame: "", wday: null, mangaSeg: "rank", goodsMk: "all", colRg: "all", evRg: "all", vidCat: "all" };

  // ---------- personal state (this phone only) ----------
  const jget = (k, d) => { try { return JSON.parse(store.get(k) || "") || d; } catch (e) { return d; } };
  const ME = { follow: new Set(jget("on-follow", [])), read: new Set(jget("on-read", [])) };
  const SEEN0 = +(store.get("on-last") || 0) || Date.now() - 24 * 3600e3;
  const saveFollow = () => store.set("on-follow", JSON.stringify([...ME.follow]));
  function markRead(id) { if (!id || ME.read.has(id)) return; ME.read.add(id); store.set("on-read", JSON.stringify([...ME.read].slice(-1500))); }
  const isNew = (x) => new Date(x.published).getTime() > SEEN0 && !ME.read.has(x.id);
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") store.set("on-last", String(Date.now())); });
  window.addEventListener("pagehide", () => store.set("on-last", String(Date.now())));

  // ---------- helpers ----------
  function ago(iso) {
    const s = (Date.now() - new Date(iso).getTime()) / 1000;
    if (s < 3600) return Math.max(1, Math.round(s / 60)) + "분 전";
    if (s < 86400) return Math.round(s / 3600) + "시간 전";
    return Math.round(s / 86400) + "일 전";
  }
  const kstDate = (d = new Date()) => new Date(d.getTime() + 9 * 3600e3).toISOString().slice(0, 10);
  const kstNow = () => new Date(Date.now() + 9 * 3600e3);
  const WD = ["일", "월", "화", "수", "목", "금", "토"];
  const wdOf = (d) => WD[new Date(d + "T12:00:00Z").getUTCDay()];
  const dayDiff = (d, today) => Math.round((new Date(d + "T00:00:00+09:00") - new Date(today + "T00:00:00+09:00")) / 864e5);
  const md = (d) => `${+d.slice(5, 7)}.${+d.slice(8, 10)}`;
  const dLabel = (n) => n === 0 ? "오늘" : n === 1 ? "내일" : n > 0 ? "D-" + n : "진행 중";
  const hhmm = (d) => `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
  const px = (u, w) => /^https?:\/\//.test(u) && !/\.gif(\?|$)/i.test(u) && !/wsrv\.nl|ytimg\.com|githubusercontent/.test(u) ? `https://wsrv.nl/?url=${encodeURIComponent(u.replace(/^https?:\/\//, ""))}&w=${w}&output=webp&q=78&we` : u;
  let TH = {};
  const setTH = () => { TH = {}; FEED.items.concat(Object.values(FEED.covers || {}), Object.values(FEED.icons || {})).forEach((x) => { if (x && x.th && x.image) TH[x.image] = "th/" + x.th + ".webp"; }); };
  const imgSrc = (src, w = 520) => { if (!src) return ""; return TH[src] || px(src.replace(/^http:\/\//, "https://"), w); };
  const img = (src, min = 0, alt2 = "") => {
    if (!src) return "";
    const own = TH[src];
    src = src.replace(/^http:\/\//, "https://");
    const w = px(src, min >= 300 ? 900 : 520);
    const p = own || w, alts = [...new Set([own ? w : "", w !== src ? src : "", alt2].filter((u) => u && u !== p && !/\s/.test(u)))].join(" ");
    return `<img src="${esc(p)}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" data-fb data-min="${min}"${alts ? ` data-alt="${esc(alts)}"` : ""}>`;
  };
  // big spots (cover, detail hero): full-size picture, not the 640px thumbnail
  const bigSrc = (src) => src ? px(src.replace(/^http:\/\//, "https://"), 1280) : "";
  // cover art: try the big copy, then our own thumbnail, then the original; set it only once one actually loads
  function setArt(el, src) {
    if (!el) return;
    const cands = [...new Set([bigSrc(src), TH[src], src && src.replace(/^http:\/\//, "https://")].filter(Boolean))];
    const tok = (el._artTok = (el._artTok || 0) + 1);
    const tryN = (i) => { if (i >= cands.length || el._artTok !== tok) return; const im = new Image(); im.referrerPolicy = "no-referrer";
      im.onload = () => { if (el._artTok !== tok) return; if (im.naturalWidth < 200 && i + 1 < cands.length) return tryN(i + 1); el.style.setProperty("--art", `url("${cands[i]}")`); };
      im.onerror = () => tryN(i + 1); im.src = cands[i]; };
    tryN(0);
  }
  const bigImg = (src) => { if (!src) return ""; const b = bigSrc(src), alts = [TH[src], src.replace(/^http:\/\//, "https://")].filter((u) => u && u !== b).join(" "); return `<img src="${esc(b)}" alt="" decoding="async" referrerpolicy="no-referrer" data-fb data-min="200"${alts ? ` data-alt="${esc(alts)}"` : ""}>`; };
  document.addEventListener("error", (e) => {
    const t = e.target;
    if (t.tagName !== "IMG" || !t.hasAttribute("data-fb")) return;
    if (t.dataset.alt) { const [a, ...rest] = t.dataset.alt.split(" "); if (rest.length) t.dataset.alt = rest.join(" "); else t.removeAttribute("data-alt"); t.src = a; return; }
    const pic = t.closest(".g-pic"); if (pic && !pic.closest(".g-logo")) pic.remove(); else t.remove();
  }, true);
  document.addEventListener("load", (e) => {
    const t = e.target;
    if (t.tagName === "IMG" && t.hasAttribute("data-fb") && t.naturalWidth < (+t.dataset.min || 0)) { const pic = t.closest(".g-bd .g-pic"); pic ? pic.remove() : t.remove(); }
  }, true);
  const ORIG_PAREN = /\s*[(（][^()（）]*[぀-ヿ一-鿿][^()（）]*[)）]/g;
  const ko = (s) => String(s || "").replace(ORIG_PAREN, "").trim();
  const nm = (o) => ko(o.title_ko || o.title);
  const initial = (s) => { const t = String(s || "N").replace(/[^\p{L}\p{N}]/gu, ""); return esc(t.slice(0, /[A-Za-z]/.test(t[0]) ? 2 : 1).toUpperCase() || "N"); };

  // ---------- shared UI parts (RECRUIT classes) ----------
  const H = (koT, en, extra = "") => `<h2 class="g-h"><span class="g-h-ko">${koT}</span>${extra}<span class="g-h-en">${en}</span></h2>`;
  const more = (go, label) => `<button class="g-more-b" data-go="${go}">${label}</button>`;
  const empty = (t, s = "") => `<div class="g-empty"><b>${t}</b>${s ? `<br>${s}` : ""}</div>`;
  const count = (n, label = "건 · 최신순") => `<div class="g-count"><span class="g-n">${n}</span>${label}</div>`;
  const seg = (id, opts, cur) => `<div class="g-seg" data-seg="${id}">${opts.map(([k, l]) => `<button data-v="${esc(k)}" aria-pressed="${k === cur}">${esc(l)}</button>`).join("")}</div>`;
  const chips = (id, opts, cur) => `<div class="g-qf" data-chip="${id}">${opts.map(([k, l, n]) => `<button class="g-qc" data-v="${esc(k)}" aria-pressed="${k === cur}">${esc(l)}${n != null ? ` <b>${n}</b>` : ""}</button>`).join("")}</div>`;
  const ctl = (...parts) => `<div class="o-ctl">${parts.join("")}</div>`;
  let GAME_IMG = {}, GAME_ICON = {};
  function logo(o, cls = "") {
    // official App Store icon of the game, else the source's icon, else the first letter
    const g = o.game && !/^\[/.test(o.game) ? o.game : "";
    const ic = g && (GAME_ICON[g] || GAME_IMG[g]);
    if (ic) return `<span class="g-logo ${cls}"><b>${initial(g)}</b>${img(ic, 0)}</span>`;
    if (o.icon) return `<span class="g-logo ${cls}"><b>${initial(o.name || o.title)}</b>${img(o.icon, 0)}</span>`;
    return `<span class="g-logo src ${cls}"><b>${initial(g || o.src || o.title)}</b>${o.domain ? `<img src="icons/src/${esc(o.domain)}.png" alt="" loading="lazy" data-fb>` : ""}</span>`;
  }

  // ---------- cards ----------
  const normT = (t) => String(t || "").replace(/[\s:·・!！\-]/g, "").toLowerCase();
  function cleanTitle(x) {
    const t = x.title || "", m = t.match(/^\s*[\[【]([^\]】]{1,30})[\]】]\s*/);
    if (!m) return t;
    const a = normT(m[1]), g = normT(x.game);
    const isG = (g && (a.includes(g) || g.includes(a))) || (a.length > 1 && Object.keys(GAME_IMG).some((k) => { const n = normT(k); return n.length > 1 && (a === n || a.includes(n)); }));
    return isG && t.length > m[0].length + 4 ? t.slice(m[0].length) : t;
  }
  let IMG_N = {};
  const thumbOf = (x) => (x.image && !(IMG_N[x.image] >= 3 && !x.shop) ? x.image : "") || GAME_IMG[x.game] || x.image || "";
  // post card: same slots on every card (logo · name · place · time | picture · title · summary), colour only for state
  function post(x) {
    const c = catOf(x), im = thumbOf(x), g = x.game && !/^\[/.test(x.game) ? x.game : "";
    const badge = x.importance >= 3 ? '<em class="g-dd hot">중요</em>' : x.official ? '<em class="g-dd soon">공식</em>' : `<em class="g-dd">${CAT[c]}</em>`;
    const fx = [x.summary ? esc(x.summary) : "", (x.also || []).length ? `<i class="g-lm">외 ${x.also.length}곳 보도</i>` : ""].filter(Boolean).join('<i class="g-sp">·</i>');
    return `<li class="g-row${ME.read.has(x.id) ? " read" : ""}"><div class="g-post" data-id="${esc(x.id)}" role="button" tabindex="0">
      <div class="g-ph">${logo(x)}<span class="g-pm"><b><span>${esc(g || x.src)}</span>${x.official ? '<i class="g-ver"></i>' : ""}</b><small><span class="g-lc">${esc(g ? `${RGN[x.region] || x.region || ""} · ${x.src}` : RGN[x.region] || x.region || "")}</span><span class="g-pd">${ago(x.published)}</span></small></span>${badge}</div>
      <div class="g-bd">${im ? `<span class="g-pic">${img(im, 110)}${isNew(x) ? '<em class="g-new">NEW</em>' : ""}</span>` : ""}<span class="g-tx"><span class="g-tr"><h3 class="g-pt">${esc(cleanTitle(x))}</h3></span>${fx ? `<span class="g-fx">${fx}</span>` : ""}</span></div></div></li>`;
  }
  let PAGE_N = 1;
  const list = (arr, n = 60) => arr.length ? `<ul class="g-list">${arr.slice(0, n * PAGE_N).map(post).join("")}</ul>` : empty("아직 소식이 없어요", "다음 수집 때 채워집니다");

  // goods: what it is, whose it is, where it stands, price
  const G_TYPE = [["kuji", "제일복권", /一番くじ|くじ|제일복권|이치방쿠지/i], ["prize", "프라이즈", /プライズ|프라이즈|クレーンゲーム/i],
    ["popup", "팝업·카페", /ポップアップ|팝업|カフェ|카페|ストア|스토어|ショップ|pop ?up/i], ["collab", "콜라보", /コラボ|콜라보|联动|聯動|联名|collab/i],
    ["fig", "피규어", /フィギュア|피규어|スケール|스케일|ねんどろいど|넨도로이드|figma|POP UP PARADE|アクスタ/i]];
  const gType = (x) => { const t = (x.title_orig || "") + " " + x.title; const m = G_TYPE.find(([, , r]) => r.test(t)); return m ? m : ["etc", "굿즈"]; };
  const G_STAT = [[/予約開始|予約受付|受注|예약 ?(개시|접수|시작)|수주|预售|预约/i, "예약 중"], [/発売決定|발매 ?결정|商品化|상품화|立体化|입체화/i, "발매 결정"],
    [/発売|발매|販売開始|판매 ?(개시|시작)|出荷|출하/i, "발매"], [/開催|개최|オープン|오픈/i, "진행"]];
  const gStat = (x) => { const t = (x.title_orig || "") + " " + x.title; const m = G_STAT.find(([r]) => r.test(t)); return m ? m[1] : ""; };
  const gTitle = (t) => (t || "").replace(/【[^】]*】/g, " ").replace(/\[[^\]]*(예약|발매|출하|공개|추가)[^\]]*\]/g, " ").replace(/\s{2,}/g, " ").trim();
  const CUR = { KRW: "₩", JPY: "¥", USD: "$", CNY: "¥" };
  function gPrice(x) {
    if (!x.price) return "";
    const n = Number(x.price), cur = x.cur || "JPY", sym = CUR[cur] || "";
    const fx = (FEED.fx || {})[cur], won = cur !== "KRW" && fx ? Math.round(n * fx) : 0;
    const wonTxt = won ? (won >= 10000 ? `약 ${(won / 10000).toFixed(won >= 100000 ? 0 : 1)}만원` : `약 ${Math.round(won / 100) * 100}원`) : "";
    return `<span class="o-pr"><b>${sym}${n.toLocaleString()}${x.price_from ? "~" : ""}</b>${cur === "CNY" ? "<small>위안</small>" : ""}${wonTxt ? `<small>${wonTxt}</small>` : ""}</span>`;
  }
  const cvSub = (x) => `${x.official ? "공식 공지" : CAT[catOf(x)]} · ${RGN[x.region] || x.region || ""} · ${ago(x.published)}`;
  const cvJob = (x) => (x.game && !/^\[/.test(x.game) ? x.game + " · " : "") + cleanTitle(x);
  const coverOf = (x) => ((FEED.covers || {})[x.game] || {}).image || thumbOf(x);
  function gcard(x) {
    const [, tl] = gType(x), st = x.status || gStat(x), d = x.event_date || x.event_date_x;
    return `<div class="o-gc" data-id="${esc(x.id)}" role="button" tabindex="0"><span class="o-gi">${img(x.image, 200)}<span class="o-gt">${esc(tl)}</span>${st ? `<span class="o-gs${/예약/.test(st) ? " hot" : ""}">${esc(st)}</span>` : ""}</span>
      ${x.game ? `<span class="o-ip">${esc(x.game)}</span>` : ""}<h3>${esc(gTitle(x.title))}</h3>${gPrice(x)}<em>${d ? `${esc(x.event_label || "발매")} ${md(d)} · ` : ""}${esc(x.src)}</em></div>`;
  }
  function vcard(v, i) {
    return `<div class="o-vc" data-v="${i}" role="button" tabindex="0"><span class="o-vt">${img(v.thumb, 0, v.thumb_fb || "")}</span><b>${esc(v.title)}</b><small>${esc(v.ch)} · ${ago(v.published)}</small></div>`;
  }

  // ---------- classification (same rules as the collector) ----------
  let ANIME_IPS = new Set();
  const GAME_EV = /ゲーム|게임|游戏|手游|RPG|アプリ|スマホ|모바일|Steam|스팀|사전 ?등록|事前登録|配信開始|ガチャ|가챠|픽업|업데이트|アップデート|版本|公测|CBT|베타|game/i;
  const NONGAME_EV = /アニメ(?!調|風)|애니메이션(?! ?[풍조])|anime|劇場版|극장판|映画|영화|ドラマ|드라마|방영|放送|連載|연재|漫画|マンガ|만화|コミックス|코믹스|単行本|단행본|VTuber|버튜버|ホロライブ|にじさんじ|홀로라이브|니지산지|コラボカフェ|콜라보 ?카페|ポップアップ|팝업|POP ?UP|番剧|动画/i;
  const GOODS_T = /굿즈|피규어|グッズ|フィギュア|周边|手办|아크릴 ?스탠드|넨도로이드|ねんどろいど/;
  const MANGA_EV = /最新刊|最終巻|第\d+巻|최신권|최종권|제\d+권|新連載|連載開始|신연재|연재 시작|単行本|단행본|コミックス|코믹스|試し読み|マンガ誌|コミカライズ/;
  const VT_NAMES = new Set(["홀로라이브", "니지산지", "홀로라이브 드림즈"]);
  const NONGAME_SRC = new Set(["PR TIMES", "コラボカフェ", "ナタリー", "アニメイトタイムズ", "アニメ!アニメ!", "アニメ！アニメ！", "Anime Corner", "Crunchyroll", "オリコンニュース", "エンタメ特化型情報メディア スパイス", "アニメージュプラス", "MoguLive", "フィギュア速報", "玩具人 TOY PEOPLE", "Hobby Watch", "電撃ホビー", "電撃ホビーウェブ"]);
  const nonGame = (x) => {
    if (x.official) return false;
    const t = (x.title_orig || "") + x.title;
    const g = x.game && !ANIME_IPS.has(x.game) && !VT_NAMES.has(x.game) && !/^\[/.test(x.game) && !(x.game.length <= 2 && NONGAME_EV.test(t));
    if (g) return NONGAME_SRC.has(x.src) && (MANGA_EV.test(t) || !GAME_EV.test(t) || /コラボ|콜라보|×|POP ?-?UP|팝업|ポップアップ|カフェ|카페|스탬프 랠리|スタンプラリー/i.test(t));
    if (NONGAME_SRC.has(x.src)) return true;
    return MANGA_EV.test(t) || (!GAME_EV.test(t) && NONGAME_EV.test(t));
  };
  const isGame = (x) => !x.goods && !nonGame(x) && !(/^루리웹/.test(x.src) && !x.game && !/^\s*\[/.test(x.title)) && !ANIME_SRC.has(x.src) && x.src !== "MoguLive" && x.src !== "TapTap" && x.src !== "bilibili" && !(x.cat === "ani" && !x.game) && !ANIME_IPS.has(x.game);
  const GUIDE_DOM = /(^|\.)(appmedia\.jp|game8\.jp|gamewith\.jp|altema\.jp|kamigame\.jp|gamerch\.com|wikiwiki\.jp)$/;
  const GUIDE_T = /予想|予測|まとめ|攻略|いつ[開実始]|されるか|される[？?]|육성 요소|우선도|공략|예상/;
  const isUpd = (x) => x.cat !== "gds" && !x.goods && !GOODS_T.test((x.title_orig || "") + x.title) && (x.official || (isGame(x) && !GUIDE_DOM.test(x.domain || "") && !GUIDE_T.test((x.title_orig || "") + x.title) && x.game && !/^\[/.test(x.game) && x.upd === true));
  const isAniM = (x) => !isGame(x) && !x.goods && !x.collab && (x.cat === "ani" || ANIME_SRC.has(x.src) || RX.anime.test(x.title) || RX.manga.test(x.title));
  const RANKSRC = new Set(["TapTap", "bilibili"]);

  // game index: key art, official icon, counts
  const CH_GAME = { "니케": "승리의 여신: 니케", "FGO": "페이트 그랜드 오더", "레조넌스": "레조넌스 솔스티스", "소녀전선2": "소녀전선2: 망명", "엔드필드": "명일방주: 엔드필드",
    "트릭컬": "트릭컬 리바이브", "퍼니싱": "퍼니싱: 그레이 레이븐", "프로세카": "프로젝트 세카이" };
  const baseCh = (n) => { const b = String(n || "").replace(/\s*\(.*?\)\s*/g, "").trim(); return CH_GAME[b] || b; };
  const gameItems = (name) => FEED.items.filter((x) => x.game === name);
  let GIDX = [];
  function gameIndex() {
    const m = {};
    for (const x of FEED.items) {
      if (!x.game || ANIME_IPS.has(x.game) || /^\[/.test(x.game)) continue;
      const g = (m[x.game] = m[x.game] || { name: x.game, n: 0, upd: 0, hot: 0, image: "", latest: "", t: "" });
      g.n++; if (isUpd(x)) g.upd++; if (x.importance >= 3) g.hot++;
      if (!g.image && x.image && !x.goods && !(IMG_N[x.image] >= 3) && !/매출|순위|랭킹|차트|통계|공지|점검|セルラン|ランキング|売上|排行|流水|ranking|chart/i.test(x.title)) g.image = x.image;
      if (x.published > g.t && !x.goods) { g.t = x.published; g.latest = x.title; }
    }
    Object.values(m).forEach((g) => {
      const c = (FEED.covers || {})[g.name];
      const v = FEED.videos.find((v) => baseCh(v.ch) === baseCh(g.name) && v.thumb);
      g.image = (c && c.image) || (v && v.thumb) || g.image;
      g.icon = ((FEED.icons || {})[g.name] || {}).image || "";
    });
    GAME_IMG = {}; GAME_ICON = {}; Object.values(m).forEach((g) => { if (g.image) GAME_IMG[g.name] = g.image; if (g.icon) GAME_ICON[g.name] = g.icon; });
    GIDX = Object.values(m).sort((a, b) => (ME.follow.has(b.name) - ME.follow.has(a.name)) || b.upd * 2 + b.n - (a.upd * 2 + a.n));
    return GIDX;
  }
  const gameVideos = (name) => { const b = baseCh(name); return FEED.videos.map((v, i) => [v, i]).filter(([v]) => { const c = baseCh(v.ch); return c && c === b; }); };
  const gLogo = (name, cls = "") => logo({ game: name, src: name }, cls);

  // ---------- events / schedule ----------
  const BIG_EV = [["AGF", /AGF|애니메이션 ?게임 ?페스티벌|Anime ?Game ?Festival/i], ["지스타", /지스타|G-?STAR/i], ["도쿄 게임쇼", /도쿄 ?게임 ?쇼|東京ゲームショウ|\bTGS\b|Tokyo ?Game ?Show/i],
    ["코미케", /코미케|コミケ|コミックマーケット|Comiket|冬コミ|夏コミ|겨울 ?코미/i], ["서울코믹월드", /서울 ?코믹 ?월드|서코|코믹월드/], ["일러스타 페스", /일러스타 ?페스|일코/],
    ["Anime Expo", /Anime ?Expo|애니메 ?엑스포|アニメエキスポ/i], ["Anime NYC", /Anime ?NYC/i], ["AnimeJapan", /AnimeJapan|애니메 ?재팬|アニメジャパン/i], ["점프 페스타", /Jump ?Festa|점프 ?페스타|ジャンプフェスタ/i],
    ["BilibiliWorld", /Bilibili ?World|BW ?20\d\d|빌리빌리 ?월드|비리비리 ?월드/i], ["BML", /Bilibili ?Macro ?Link|\bBML\b/i], ["ChinaJoy", /ChinaJoy|차이나 ?조이/i], ["게임스컴", /게임스컴|gamescom/i],
    ["원더 페스티벌", /ワンフェス|ワンダーフェスティバル|원더 ?페스|WonFes/i], ["니코니코 초회의", /ニコニコ超会議|超会議/], ["BitSummit", /BitSummit/i], ["플레이엑스포", /플레이엑스포|PlayX4/i], ["The Game Awards", /The Game Awards/i]];
  const FAN_EV = /온리전|온리 ?이벤트|オンリー|only ?event|팬 ?페스|ファンフェス|팬 ?미팅|ファンミーティング|페스티벌|フェスティバル|嘉年华|カーニバル|carnival|오케스트라|オーケストラ|콘서트|コンサート|심포니|シンフォニー|交响|音乐会|라이브 ?투어|ライブツアー|오프라인 ?(행사|이벤트)|オフラインイベント|リアルイベント|感謝祭|감사제|\bFes\b|페스\b|展览|전시회/i;
  const evKey = (x) => {
    const t = (x.title_orig || "") + " " + x.title;
    const b = BIG_EV.find(([, r]) => r.test(t));
    if (b) return b[0];
    if (x.game && !ANIME_IPS.has(x.game) && FAN_EV.test(t) && !/팝업|POP ?-?UP|ポップアップ|カフェ|카페/i.test(t)) return x.game + (/오케스트라|オーケストラ|콘서트|コンサート|심포니|シンフォニー|交响|音乐会/i.test(t) ? " 콘서트" : " 팬 행사");
    return "";
  };
  function kindOf(x) { if (x.cat === "off") return ["행사", "k-off"]; const l = (x.event_label || "") + " " + x.title;
    if (/예고|미리\s?보기|프리뷰|PV|티저/i.test(x.title) && !/출시일|정식 출시|사전 ?등록/.test(x.title)) return ["예고", "k-etc"];
    if (/방송|생방|라이브 ?스트림|특보|토크/.test(x.title)) return ["방송", "k-etc"];
    if (/이벤트|캠페인|축제|기념/.test(x.title) && !/출시|테스트|CBT|사전/.test(x.title)) return ["이벤트", "k-upd"];
    return /출시|정식|launch/i.test(l) ? ["출시", "k-launch"] : /테스트|CBT|베타/i.test(l) || x.cbt ? ["테스트", "k-test"] : /사전|예약/.test(l) ? ["사전등록", "k-pre"] : /업데이트|버전|패치/.test(l) ? ["업데이트", "k-upd"] : ["일정", "k-etc"]; }
  function allEvents() {
    const out = [];
    for (const x of FEED.items) if (x.event_date && !x.goods && !x.collab && x.cat !== "ani" && x.cat !== "evt") {
      if (x.cat === "off" && !evKey(x)) continue;
      if (!x.game && x.cat !== "off") continue;
      const k = kindOf(x);
      out.push({ date: x.event_date, kind: k[0], kc: k[1], title: x.cat === "off" ? evKey(x) : x.game, sub: x.game ? cleanTitle(x) : "", img: thumbOf(x), game: x.game, id: x.id, region: RGN[x.region] || x.region, src: x.src, dk: x.src === "TapTap" ? x.url : "" });
    }
    for (const e of FEED.events || []) out.push({ date: e.start, end: e.end, kind: "행사", kc: "k-off", title: e.name, sub: [e.end && e.end !== e.start ? `${md(e.start)} ~ ${md(e.end)}` : "", e.place, e.tentative ? "일정 미확정" : ""].filter(Boolean).join(" · "), url: e.url, region: RGN[e.region] || e.region, src: "행사", big: 1 });
    for (const a of FEED.anime || []) if (a.type === "anime" && a.date && a.date.length === 10)
      out.push({ date: a.date, kind: "애니 방영", kc: "k-ani", title: nm(a), sub: [a.kind, a.studio, a.time ? `${a.time} 방송` : ""].filter(Boolean).join(" · "), img: a.cover || a.image, info: "new:" + a.key, region: "일본", src: "애니" });
    const seen = new Set();
    return out.filter((e) => { const k = e.date + (e.dk || e.title) + e.kc; if (seen.has(k)) return false; seen.add(k); return true; }).sort((a, b) => a.date.localeCompare(b.date) || (b.big || 0) - (a.big || 0));
  }
  const evAttr = (e) => e.id ? `data-id="${esc(e.id)}"` : e.url ? `data-url="${esc(e.url)}"` : `data-info="${esc(e.info || "")}"`;
  function evRow(e, today, showDate = false) {
    const n = dayDiff(e.date, today);
    const lg = e.game && (GAME_ICON[e.game] || GAME_IMG[e.game]) ? gLogo(e.game) : e.img ? `<span class="g-logo"><b>${initial(e.title)}</b>${img(e.img, 0)}</span>`
      : `<span class="g-logo o-cal"><small>${+e.date.slice(5, 7)}월</small><b>${+e.date.slice(8, 10)}</b></span>`;
    const right = showDate ? "" : e.end && e.end >= today && n <= 0 ? "진행 중" : dLabel(n);
    return `<div class="o-ev" ${evAttr(e)} role="button" tabindex="0">${lg}<span class="o-et"><em class="g-dd ${e.kc}">${esc(e.kind)}</em><b>${esc(e.title)}</b>${e.sub && e.sub !== e.title ? `<small>${esc(e.sub)}</small>` : ""}</span>${right ? `<span class="o-dn${n <= 1 ? " hot" : ""}">${right}</span>` : ""}</div>`;
  }
  function dayHead(d, today, cnt) {
    const n = dayDiff(d, today);
    return `<div class="o-day${n === 0 ? " today" : ""}" id="d-${d}"><b>${+d.slice(8, 10)}</b><span>${+d.slice(5, 7)}월 ${wdOf(d)}요일<small>${cnt ? cnt + "건" : ""}</small></span><em>${dLabel(n)}</em></div>`;
  }
  function agenda(evs, today) {
    const by = {}; evs.forEach((e) => (by[e.date] = by[e.date] || []).push(e));
    const ORD = { "k-launch": 0, "k-test": 1, "k-pre": 2, "k-off": 3, "k-upd": 4, "k-etc": 5, "k-ani": 6 };
    return Object.entries(by).map(([d, a]) => { a.sort((p, q) => (ORD[p.kc] ?? 9) - (ORD[q.kc] ?? 9)); return dayHead(d, today, a.length) + a.map((e) => evRow(e, today, true)).join(""); }).join("");
  }

  // ---------- pages ----------
  const PAGES = {};
  let PICKS = [];
  PAGES.home = () => {
    const it = FEED.items, d = kstNow(), today = kstDate();
    const mid = new Date(today + "T00:00:00+09:00").getTime();
    const pool = (t) => it.filter((x) => new Date(x.published).getTime() >= t && !RANKSRC.has(x.src));
    let day = pool(mid), label = "오늘";
    if (day.length < 15) { day = pool(Date.now() - 24 * 3600e3); label = "최근 24시간"; }
    const used = new Set(), take = (arr, n) => { const out = arr.filter((x) => !used.has(x.id)).slice(0, n); out.forEach((x) => used.add(x.id)); return out; };
    const byImp = (a, b) => (b.importance || 0) - (a.importance || 0) || (b.published > a.published ? 1 : -1);
    const seenG = new Set();
    const hasArt = (x) => !!((FEED.covers || {})[x.game] || {}).image;
    PICKS = day.filter((x) => (x.image || hasArt(x)) && !x.goods && !isAniM(x)).sort((a, b) => (b.importance >= 3) - (a.importance >= 3) || hasArt(b) - hasArt(a) || byImp(a, b)).filter((x) => { const k = x.game || x.id; if (seenG.has(k)) return false; seenG.add(k); return true; }).slice(0, 5);
    if (!PICKS.length) PICKS = it.filter((x) => x.image && !x.goods && isGame(x)).slice(0, 5);
    PICKS.forEach((x) => used.add(x.id));
    const hot = take(day.filter((x) => !isAniM(x) && !x.goods).sort(byImp), 4);
    const evs = allEvents().filter((e) => e.date >= today || (e.end && e.end >= today));
    const week = evs.filter((e) => dayDiff(e.date, today) <= 7 && e.kc !== "k-ani");
    const updAll = day.filter(isUpd).filter((x) => !used.has(x.id));
    const updG = {}; updAll.forEach((x) => (updG[x.game] = updG[x.game] || []).push(x));
    const updGames = Object.entries(updG).sort((a, b) => (ME.follow.has(b[0]) - ME.follow.has(a[0])) || b[1].length - a[1].length);
    updAll.forEach((x) => used.add(x.id));
    const newg = take(day.filter((x) => x.cat === "new" && isGame(x)), 3);
    const evc = take(day.filter((x) => (x.collab || x.cat === "evt" || (x.cat === "off" && evKey(x))) && !x.goods), 3);
    const offG = (x) => x.goods && x.src !== "아미아미";
    const gds = it.filter((x) => offG(x) && x.image).slice(0, 10);
    const other = take(day.filter((x) => isGame(x)).sort(byImp), 5);
    const am = take(day.filter(isAniM), 3);
    const idx = GIDX, fol = idx.filter((g) => ME.follow.has(g.name));
    const strip = (fol.length ? fol : idx.slice(0, 10)).map((g) => ({ ...g, unread: gameItems(g.name).filter(isNew).length }));
    const myFeed = fol.length ? day.filter((x) => ME.follow.has(x.game) && !x.goods).slice(0, 4) : [];
    const p0 = PICKS[0];
    const cover = `<section class="g-cover" id="cover">
      <div class="g-cv-top"><span>SUBCULTURE GAME NEWS<br>${today.replace(/-/g, ".")} · 서브컬처 게임·애니 소식</span><b>OTAKU</b></div>
      <span class="g-cv-word" aria-hidden="true">OTAKU</span>
      ${p0 ? `<div class="g-cv-pick" id="cvPick" data-id="${esc(p0.id)}" role="button" tabindex="0"><span class="g-cv-ttl" id="cvTtl">오늘의 소식 1/${PICKS.length}</span><span class="g-cv-sub" id="cvSub">${esc(cvSub(p0))}</span><span class="g-cv-job" id="cvJob">${logo(p0)}<span>${esc(cvJob(p0))}</span></span></div>
      <div class="g-dots" id="cvDots">${PICKS.map((_, i) => `<button data-cv="${i}" aria-pressed="${i === 0}" aria-label="${i + 1}번"></button>`).join("")}</div>` : ""}</section>`;
    const stat = (n, l, cls, attr) => `<button class="g-stat ${cls}" ${attr}><b class="g-n">${n}</b><span>${l}</span></button>`;
    const gdsN = it.filter((x) => offG(x) && new Date(x.published).getTime() >= Date.now() - 864e5).length;
    return cover + `<div class="g-main" style="padding-bottom:0">
      <section class="g-stats">${stat(day.length, label === "오늘" ? "오늘 새 소식" : "24시간 소식", "bl", 'data-go="news/game"')}${stat(day.filter((x) => x.importance >= 3).length, "중요 소식", "hot", 'data-act="hot"')}${stat(updAll.length + PICKS.filter(isUpd).length, "업데이트", "", 'data-go="update"')}${stat(week.length, "7일 일정", "", 'data-go="sched"')}</section>
      ${hot.length ? H("주요 소식", "PICK UP") + `<ul class="g-list">${hot.map(post).join("")}</ul>` : ""}
      ${H(fol.length ? "내 게임" : "많이 나온 게임", "MY GAME")}<div class="o-strip">${strip.map((g) => `<div class="o-mg" data-game="${esc(g.name)}" role="button" tabindex="0"><span class="o-av">${gLogo(g.name)}${g.unread ? `<i>${g.unread > 9 ? "9+" : g.unread}</i>` : ""}</span><small>${esc(g.name)}</small></div>`).join("")}<div class="o-mg add" data-go="my/all" role="button" tabindex="0"><span class="g-logo"><b style="font:400 30px/1 var(--n)">+</b></span><small>게임 추가</small></div></div>
      ${myFeed.length ? `<ul class="g-list" style="margin-top:10px">${myFeed.map(post).join("")}</ul>` : ""}
      ${updGames.length ? H("업데이트 · 공식 공지", "UPDATE", `<em class="g-h-tag" style="background:var(--blue-f)">${updAll.length}</em>`) + updGames.slice(0, 4).map(([g, a]) => `<div class="o-gh" data-game="${esc(g)}" role="button" tabindex="0">${gLogo(g)}<b>${esc(g)}</b><small>${a.length}건</small><span class="g-co-i">게임 보기 →</span></div><ul class="g-list">${a.slice(0, 2).map(post).join("")}</ul>`).join("") + more("update", updGames.length > 4 ? `다른 게임 ${updGames.length - 4}개 업데이트 보기` : "업데이트 모두 보기") : ""}
      ${evs.length ? H("다가오는 일정", "SCHEDULE") + evs.filter((e) => e.kc !== "k-ani").slice(0, 6).map((e) => evRow(e, today)).join("") + more("sched", "일정 모두 보기") : ""}
      ${newg.length ? H("신작 소식", "NEW GAME") + `<ul class="g-list">${newg.map(post).join("")}</ul>` + more("news/new", "신작 모두 보기") : ""}
      ${gds.length ? H("새 굿즈", "GOODS") + `<div class="o-strip">${gds.map(gcard).join("")}</div>` + more("news/goods", "굿즈 모두 보기") : ""}
      ${FEED.videos.length ? H("새 영상", "VIDEO") + `<div class="o-strip">${FEED.videos.slice(0, 8).map((v, i) => vcard(v, i)).join("")}</div>` + more("news/video", "영상 모두 보기") : ""}
      ${evc.length ? H("콜라보 · 행사", "COLLAB") + `<ul class="g-list">${evc.map(post).join("")}</ul>` : ""}
      ${other.length ? H("그 밖의 게임 소식", "MORE NEWS") + `<ul class="g-list">${other.map(post).join("")}</ul>` + more("news/game", "게임 소식 모두 보기") : ""}
      ${am.length ? H("애니 · 만화", "ANIME") + `<ul class="g-list">${am.map(post).join("")}</ul>` : ""}
      ${H("바로가기", "MENU")}<div class="g-scs">${[["news/game", "게임 소식", "GAME", it.filter(isGame).length + "건"], ["news/goods", "굿즈", "GOODS", it.filter((x) => x.goods).length + "건"], ["news/event", "행사", "EVENT", (FEED.events || []).length + "개 일정"], ["news/anime", "애니", "ANIME", "인기 순위"], ["news/video", "영상", "VIDEO", FEED.videos.length + "개"], ["news/new", "신작", "NEW", (FEED.upcoming || []).length + "개 예정"], ["news/collab", "콜라보", "COLLAB", it.filter((x) => x.collab).length + "건"], ["news/issue", "이슈", "ISSUE", it.filter((x) => catOf(x) === "iss").length + "건"]].map(([g, l, en, n]) => `<button class="g-sc" data-go="${g}"><span class="g-sc-l">${l}</span><span class="g-sc-en">${en}</span><small>${n}</small></button>`).join("")}</div>
      ${!day.length ? empty(`${label} 들어온 소식이 아직 없습니다`) : ""}</div>`;
  };

  // ----- 소식 tabs -----
  const NEWS = {};
  NEWS.game = () => {
    let arr = FEED.items.filter(isGame);
    const counts = {}; arr.forEach((x) => { if (x.game && !/^\[/.test(x.game)) counts[x.game] = (counts[x.game] || 0) + 1; });
    const top = Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 14);
    if (ST.gameRg !== "all") arr = arr.filter((x) => x.region === ST.gameRg);
    if (ST.gameName) arr = arr.filter((x) => x.game === ST.gameName);
    return ctl(chips("gameRg", [["all", "모든 지역"], ["KR", "한국"], ["CN", "중국"], ["JP", "일본"], ["GL", "글로벌"]], ST.gameRg),
      top.length ? chips("gameName", [["", "모든 게임"], ...top.map(([g, n]) => [g, `${ME.follow.has(g) ? "★ " : ""}${g}`, n])], ST.gameName) : "") + count(arr.length) + list(arr, 80);
  };
  const TAG_KO = { "二次元": "2차원", "美少女": "미소녀", "乙女": "여성향", "偶像": "아이돌", "国漫": "중국 애니", "漫改": "만화 원작", "卡牌": "카드", "养成": "육성",
    "开放世界": "오픈월드", "动作": "액션", "角色扮演": "RPG", "射击": "슈팅", "策略": "전략", "冒险": "어드벤처", "少前": "소녀전선", "模拟经营": "경영", "侦探": "탐정",
    "像素": "도트", "日系": "일본풍", "动漫": "애니", "回合制": "턴제", "战棋": "전략 시뮬", "放置": "방치형", "休闲": "캐주얼", "解谜": "퍼즐", "音乐": "리듬", "恋爱": "연애",
    "大世界": "오픈월드", "精灵养成": "펫 육성", "冒险策略": "어드벤처 전략", "集换式卡牌": "TCG", "多人对战": "PvP", "3D": "3D", "2D": "2D", "高画质": "고화질",
    "格斗": "격투", "竞技": "대전", "TPS": "TPS", "ARPG": "ARPG", "科幻": "SF", "幻想": "판타지", "女性向": "여성향", "治愈": "힐링", "剧情": "스토리" };
  const rankRow = (g, i) => `<a class="o-rk" href="${esc(g.url)}" target="_blank" rel="noopener"><span class="o-no${i < 3 ? " top" : ""}">${g.rank || i + 1}</span><span class="g-logo"><b>${initial(g.title_ko || g.title)}</b>${img(g.icon || g.image, 0)}</span><span class="o-rt"><b>${esc(g.title_ko || g.title)}</b><small>${esc([g.title_ko ? g.title : "", g.dev].filter(Boolean).join(" · "))}</small><span class="o-tags">${(g.tags || []).slice(0, 4).map((t) => `<i>${esc(TAG_KO[t] || t)}</i>`).join("")}</span></span>${g.reserve ? `<span class="o-rn">${Number(g.reserve) >= 10000 ? Math.round(g.reserve / 10000) + "만" : Number(g.reserve).toLocaleString("ko-KR")}<small>예약</small></span>` : ""}</a>`;
  NEWS.new = () => {
    const today = kstDate();
    const NEWG = /신작|新作|新游|발표|発表|공개|首曝|사전 ?등록|사전 ?예약|事前登録|预约|CBT|OBT|베타|테스트|βテスト|测试|출시|발매|配信|上线|定档|announce|reveal|beta|pre-?regist/i;
    const NOTG = /애니메이션|アニメ|성우|단편 영화|DLC|주년|周年|anniversary|에디션|Edition|TOP ?\d+|랭킹|순위|체험판|업데이트|시즌 ?\d|버전|Ver\.|드라마|영화|만화|코믹/i;
    const items = FEED.items.filter((x) => (catOf(x) === "new" || x.cbt) && !/^\[(TapTap|빌리빌리) 예약|^\[중국 업데이트|\d+기[,\s]/.test(x.title) && !["Anime Corner", "Crunchyroll", "アニメ!アニメ!"].includes(x.src)
      && !(x.game && ANIME_IPS.has(x.game)) && (x.cbt || /^\[중국 /.test(x.title) || (NEWG.test(x.title) && !NOTG.test(x.title))));
    let body = "";
    if (ST.newSeg === "plan") {
      const ids = new Set(items.map((x) => x.id));
      const evs = allEvents().filter((e) => e.date >= today && e.id && ids.has(e.id));
      body = evs.length ? agenda(evs, today) : empty("다가오는 출시·테스트 일정이 없어요", "날짜가 잡히면 여기에 쌓입니다");
    } else if (ST.newSeg === "news") {
      body = count(items.length) + list(items, 60);
    } else if (ST.newSeg === "list") {
      const up = FEED.upcoming || [];
      const row = (g) => `<div class="o-rk" data-game="${esc(g.ko)}" role="button" tabindex="0"><span class="g-logo"><b>${initial(g.ko)}</b>${img(g.icon, 0)}</span><span class="o-rt"><b>${esc(g.ko)}</b><small>${esc([g.ko !== g.en ? g.en : "", g.dev].filter(Boolean).join(" · "))}</small></span><span class="o-rn">${g.date ? md(g.date) : "미정"}<small>${g.date ? g.date.slice(0, 4) : "출시일"}</small></span></div>`;
      const main = up.filter((g) => !g.indie).sort((a, b) => (a.date || "9").localeCompare(b.date || "9"));
      const indie = up.filter((g) => g.indie);
      body = up.length ? H("출시 예정 서브컬처 게임", "UPCOMING") + main.map(row).join("") + (indie.length ? H("인디 · 스팀 기대작", "INDIE") + indie.map(row).join("") : "") : empty("목록을 모으는 중이에요", "다음 수집 후 표시됩니다");
    } else {
      const bili = FEED.ranks.bili_reserve || [], tap = FEED.charts || [];
      body = H("빌리빌리 예약 순위", "BILIBILI") + (bili.map(rankRow).join("") || empty("데이터 없음")) + H("TapTap 예약 순위", "TAPTAP") + (tap.map(rankRow).join("") || empty("데이터 없음"));
    }
    return ctl(seg("newSeg", [["plan", "다가오는 일정"], ["news", "신작 소식"], ["list", "출시 예정"], ["rank", "중국 순위"]], ST.newSeg)) + body;
  };
  const G_SEG = [["all", "전체"], ["res", "예약 중"], ["kr", "국내 판매"], ["game", "게임"], ["fig", "피규어"], ["kuji", "제일복권"], ["collab", "콜라보"]];
  const MAJOR_G = ["원신", "붕괴: 스타레일", "젠레스 존 제로", "명조", "블루 아카이브", "명일방주", "명일방주: 엔드필드", "승리의 여신: 니케",
    "페이트 그랜드 오더", "우마무스메", "프로젝트 세카이", "학원 아이돌마스터", "퍼니싱: 그레이 레이븐", "벽람항로", "리버스: 1999", "림버스 컴퍼니",
    "붕괴3rd", "트릭컬 리바이브", "스텔라 소라", "헤븐 번즈 레드", "아주르 프로밀리아", "홀로라이브", "니지산지", "하츠네 미쿠"];
  NEWS.goods = () => {
    const hasShop = FEED.items.some((x) => x.shop);
    const all = FEED.items.filter((x) => x.goods && (x.shop || !hasShop) && !(x.game && ANIME_IPS.has(x.game) && x.game !== "하츠네 미쿠"));
    let arr = all;
    if (ST.goodsMk === "game") arr = arr.filter((x) => x.game && !ANIME_IPS.has(x.game));
    else if (ST.goodsMk === "res") arr = arr.filter((x) => (x.status || "").includes("예약"));
    else if (ST.goodsMk === "kr") arr = arr.filter((x) => x.cur === "KRW");
    else if (ST.goodsMk !== "all") arr = arr.filter((x) => gType(x)[0] === ST.goodsMk);
    const by = new Map();
    for (const x of arr) { const k = x.game || "기타"; if (!by.has(k)) by.set(k, []); by.get(k).push(x); }
    const rk = (g) => { const i = MAJOR_G.indexOf(g); return i < 0 ? 999 : i; };
    for (const xs of by.values()) xs.sort((a, b) => (/공식/.test(b.src) - /공식/.test(a.src)) || b.published.localeCompare(a.published));
    const groups = [...by.entries()].sort((a, b) => (a[0] === "기타") - (b[0] === "기타") || rk(a[0]) - rk(b[0]) || b[1].length - a[1].length);
    const body = ST.goodsMk === "all" || ST.goodsMk === "game"
      ? groups.slice(0, 40 * PAGE_N).map(([g, xs]) => `<div class="o-gsec"><div class="o-gh"${g !== "기타" ? ` data-game="${esc(g)}" role="button" tabindex="0"` : ""}>${g !== "기타" ? gLogo(g) : ""}<b>${esc(g)}</b><small>${xs.length}건</small></div><div class="o-gg">${xs.slice(0, 6).map(gcard).join("")}</div></div>`).join("")
      : `<div class="o-gg">${arr.slice(0, 80 * PAGE_N).map(gcard).join("")}</div>`;
    return ctl(chips("goodsMk", G_SEG.map(([k, l]) => [k, l, k === "all" ? all.length : null]), ST.goodsMk)) + count(arr.length, "건 · 상품 · 가격 · 예약") + (arr.length ? body : empty("해당 굿즈가 없어요", "다른 분류를 골라보세요"));
  };
  NEWS.collab = () => {
    const isCol = (x) => x.collab && x.cat !== "off" && !/対談|대담|インタビュー|인터뷰|interview|访谈|专访/i.test((x.title_orig || "") + x.title);
    const all = FEED.items.filter(isCol), cnt = (r) => all.filter((x) => x.region === r).length;
    const arr = ST.colRg !== "all" ? all.filter((x) => x.region === ST.colRg) : all;
    return ctl(chips("colRg", [["all", "전체", all.length], ...["KR", "JP", "CN", "TW", "US"].map((r) => [r, RGN[r], cnt(r)])], ST.colRg)) + count(arr.length, "건 · 콜라보 · 카페 · 팝업") + list(arr);
  };
  NEWS.event = () => {
    const today = kstDate();
    const grp = {};
    FEED.items.filter((x) => x.cat === "off" && !x.goods && catOf(x) !== "gds").forEach((x) => { const k = evKey(x); if (k) (grp[k] = grp[k] || []).push(x); });
    const lead = (a) => a.slice().sort((p, q) => (!!p.game - !!q.game) || ((q.official ? 1 : 0) - (p.official ? 1 : 0)) || ((q.also || []).length - (p.also || []).length) || (q.published > p.published ? 1 : -1))[0];
    const all = Object.entries(grp).map(([k, a]) => { const l = lead(a); return Object.assign({}, l, { game: "", title: k + (a.length > 1 ? ` · 관련 소식 ${a.length}건` : ""), summary: cleanTitle(l) }); }).sort((a, b) => (b.published > a.published ? 1 : -1));
    const cnt = (r) => all.filter((x) => x.region === r).length;
    const arr = ST.evRg !== "all" ? all.filter((x) => x.region === ST.evRg) : all;
    const cal = (FEED.events || []).filter((e) => (e.end || e.start) >= today).map((e) => ({ date: e.start, end: e.end, kind: "행사", kc: "k-off", title: e.name, sub: [e.end && e.end !== e.start ? `${md(e.start)} ~ ${md(e.end)}` : md(e.start), e.place, e.tentative ? "일정 미확정" : ""].filter(Boolean).join(" · "), url: e.url }));
    // events with a known date get their real card in the map
    for (const x of all) { x._map = 1; }
    return ctl(chips("evRg", [["all", "전체", all.length], ...["KR", "JP", "CN", "GL"].map((r) => [r, RGN[r], cnt(r)])], ST.evRg))
      + (cal.length ? H("행사 일정", "CALENDAR") + cal.map((e) => evRow(e, today)).join("") : "")
      + H("행사 소식", "EVENT NEWS") + list(arr);
  };
  NEWS.anime = () => {
    let body = "";
    if (ST.aniSeg === "week") {
      const dow = (kstNow().getUTCDay() + 6) % 7, sel = ST.wday == null ? dow : ST.wday;
      const names = ["월", "화", "수", "목", "금", "토", "일"];
      const slots = (FEED.ranks.anime_week || []).filter((a) => a.weekday === sel).sort((a, b) => a.time.localeCompare(b.time));
      body = `<div class="o-wk" data-wk>${names.map((n, i) => `<button data-v="${i}" class="${i === dow ? "today" : ""}" aria-pressed="${i === sel}">${n}</button>`).join("")}</div>`
        + (slots.length ? slots.map((a) => `<a class="o-rk poster" href="${esc(a.url)}" target="_blank" rel="noopener"><span class="o-no" style="font-size:18px;width:44px">${esc(a.time || "")}</span><span class="g-logo"><b>${initial(nm(a))}</b>${img(a.image, 0)}</span><span class="o-rt"><b>${esc(nm(a))}</b><small>${a.next_ep ? `${a.next_ep}화 · ` : ""}${esc(a.studio || "")}</small></span></a>`).join("") : empty("이 요일 방영작이 없어요")) + `<p class="o-note">일본 방송 시간 기준 · 방영 중인 인기작</p>`;
    } else if (ST.aniSeg === "rank") {
      const r = FEED.ranks.anime_season || [];
      const sc = (a) => [a.score && a.score !== "-" ? `★ ${a.score}` : "", a.clips ? `보고싶어요 ${a.clips}` : ""].filter(Boolean).join(" · ");
      body = r.length ? r.map((a, i) => `<div class="o-rk poster" data-info="anime:${i}" role="button" tabindex="0"><span class="o-no${i < 3 ? " top" : ""}">${i + 1}</span><span class="g-logo"><b>${initial(nm(a))}</b>${img(a.image, 0)}</span><span class="o-rt"><b>${esc(nm(a))}</b><small>${esc(a.title_ko ? a.title : "")}</small><small>${esc([a.studio, sc(a)].filter(Boolean).join(" · "))}</small></span></div>`).join("") + `<p class="o-note">일본 Filmarks 화제작 순위 (일본 이용자 최근 관심도 기준)</p>` : empty("순위 데이터가 없어요");
    } else if (ST.aniSeg === "new") {
      const A = FEED.anime || [], today = kstDate();
      const tv = A.filter((a) => a.type === "anime" && a.date && a.date.length === 10 && a.date >= today).sort((p, q) => (p.date + (p.time || "")).localeCompare(q.date + (q.time || "")));
      const later = A.filter((a) => a.type === "anime" && (!a.date || a.date.length < 10)).sort((p, q) => (q.popularity || 0) - (p.popularity || 0)).slice(0, 18);
      const evs = tv.map((a) => ({ date: a.date, kind: a.time || "방영", kc: "k-ani", title: nm(a), sub: [a.title_ko ? a.title : "", a.kind, a.studio].filter(Boolean).join(" · "), img: a.cover || a.image, url: a.url }));
      body = (evs.length ? H("일본 TV 첫 방영", "PREMIERE") + agenda(evs, today) : "") + (later.length ? H("방영 예정 기대작", "COMING SOON") + `<div class="o-ag">${later.map(acard).join("")}</div>` : "") || empty("신작 정보가 없어요");
    } else {
      body = list(FEED.items.filter((x) => (ANIME_SRC.has(x.src) || (x.cat === "ani" && RX.anime.test((x.title_orig || "") + x.title))) && !RX.manga.test(x.title_orig || "") && !x.goods && !(x.game && !ANIME_IPS.has(x.game) && !/アニメ化|TVアニメ|애니메이션화|anime adaptation/i.test((x.title_orig || "") + x.title))));
    }
    return ctl(seg("aniSeg", [["rank", "인기 순위"], ["week", "요일별 방영"], ["new", "신작"], ["news", "소식"]], ST.aniSeg)) + body;
  };
  function acard(a) {
    const d = a.date || "", when = !d ? "미정" : d.length === 10 ? md(d) : d.length === 7 ? `${d.slice(0, 4)}.${d.slice(5)}` : d;
    return `<div class="o-ac" data-info="new:${esc(a.key)}" role="button" tabindex="0"><span class="o-ap">${img(a.cover || a.image, 0)}<em>${esc(when)}</em></span><b>${esc(nm(a))}</b><small>${esc([a.kind, a.studio].filter(Boolean).join(" · "))}</small></div>`;
  }
  NEWS.manga = () => {
    let body = "";
    if (ST.mangaSeg === "rank") {
      const r = FEED.ranks.manga_oricon || [];
      body = r.length ? r.map((m, i) => `<div class="o-rk poster" data-info="manga:${i}" role="button" tabindex="0"><span class="o-no${i < 3 ? " top" : ""}">${i + 1}</span><span class="g-logo"><b>${initial(nm(m))}</b>${img(m.image, 0)}</span><span class="o-rt"><b>${esc(nm(m))}</b><small>${esc(m.title_ko ? m.title : "")}</small><small>${esc([m.author, m.publisher].filter(Boolean).join(" · "))}</small></span>${m.sales ? `<span class="o-rn">${esc(String(m.sales).replace(/部$/, ""))}<small>주간 판매</small></span>` : ""}</div>`).join("") + `<p class="o-note">오리콘 주간 만화 판매 순위 (일본 종이 단행본) · ${esc(r[0].period || "")}</p>` : empty("순위 데이터가 없어요");
    } else if (ST.mangaSeg === "new") {
      const m = (FEED.anime || []).filter((a) => a.type === "manga").sort((p, q) => (q.popularity || 0) - (p.popularity || 0)).slice(0, 30);
      body = m.length ? `<div class="o-ag">${m.map(acard).join("")}</div><p class="o-note">최근 연재 시작한 일본 만화 (AniList 인기순)</p>` : empty("신작 만화 정보가 없어요");
    } else {
      body = list(FEED.items.filter((x) => RX.manga.test((x.title_orig || "") + " " + x.title) && !x.goods));
    }
    return ctl(seg("mangaSeg", [["rank", "판매 순위"], ["new", "신작 연재"], ["news", "소식"]], ST.mangaSeg)) + body;
  };
  NEWS.video = () => {
    const V = FEED.videos.map((v, i) => [v, i]).filter(([v]) => ST.vidCat === "all" || (v.cat || "game") === ST.vidCat);
    return ctl(chips("vidCat", [["all", "전체"], ["game", "게임"], ["anime", "애니"], ["vtuber", "버튜버"]], ST.vidCat)) + count(V.length, "개 · 공식 채널 새 영상")
      + (V.length ? `<div class="o-vgrid">${V.slice(0, 60).map(([v, i]) => vcard(v, i)).join("")}</div>` : empty("영상이 없어요"));
  };
  NEWS.vtuber = () => {
    const news = FEED.items.filter((x) => RX.vt.test((x.title_orig || "") + " " + x.title + " " + x.src));
    const vids = FEED.videos.map((v, i) => [v, i]).filter(([v]) => v.cat === "vtuber").slice(0, 8);
    return (vids.length ? H("새 영상", "VIDEO") + `<div class="o-strip">${vids.map(([v, i]) => vcard(v, i)).join("")}</div>` : "") + H("버튜버 소식", "VTUBER") + list(news);
  };
  NEWS.issue = () => {
    const arr = FEED.items.filter((x) => catOf(x) === "iss").sort((a, b) => (b.importance || 0) - (a.importance || 0) || (b.published > a.published ? 1 : -1));
    return count(arr.length, "건 · 분쟁 · 논란 · 서비스 종료") + (arr.length ? list(arr, 50) : empty("이슈가 없어요", "분쟁·논란·소송·서비스 종료 같은 소식이 생기면 모입니다"));
  };
  PAGES.news = () => (NEWS[SUB.news] || NEWS.game)();

  // ----- 업데이트 -----
  PAGES.update = () => {
    const all = FEED.items.filter(isUpd);
    const byG = {};
    all.forEach((x) => (byG[x.game] = byG[x.game] || []).push(x));
    Object.values(byG).forEach((a) => a.sort((p, q) => (q.official ? 1 : 0) - (p.official ? 1 : 0) || (q.published > p.published ? 1 : -1)));
    const games = Object.entries(byG).sort((a, b) => (ME.follow.has(b[0]) - ME.follow.has(a[0])) || (b[1][0].published > a[1][0].published ? 1 : -1));
    if (!all.length) return empty("업데이트 소식이 아직 없어요", "다음 수집 때 채워집니다");
    if (SUB.update === "game") return count(games.length, `개 게임 · 업데이트 ${all.length}건`) + games.slice(0, 40 * PAGE_N).map(([g, a]) => `<div class="o-gh" data-game="${esc(g)}" role="button" tabindex="0">${gLogo(g)}<b>${esc(g)}</b><small>${a.length}건 · ${ago(a[0].published)}</small><span class="g-co-i">전체 →</span></div><ul class="g-list">${a.slice(0, 3).map(post).join("")}</ul>`).join("");
    const base = SUB.update === "official" ? all.filter((x) => x.official) : all;
    const arr = ST.updGame ? base.filter((x) => x.game === ST.updGame) : base;
    return ctl(chips("updGame", [["", "전체", base.length], ...games.filter(([, a]) => SUB.update !== "official" || a.some((x) => x.official)).slice(0, 30).map(([g, a]) => [g, g, SUB.update === "official" ? a.filter((x) => x.official).length : a.length])], ST.updGame)) + count(arr.length) + list(arr, 80);
  };

  // ----- 일정 -----
  PAGES.sched = () => {
    const today = kstDate();
    let evs = allEvents().filter((e) => e.date >= today || (e.end && e.end >= today));
    const CF = { launch: ["k-launch", "k-test", "k-pre"], upd: ["k-upd", "k-etc"], evt: ["k-off"], anime: ["k-ani"] };
    if (CF[SUB.sched]) evs = evs.filter((e) => CF[SUB.sched].includes(e.kc));
    else evs = evs.filter((e) => e.kc !== "k-ani" || dayDiff(e.date, today) <= 3);
    const live = evs.filter((e) => e.date < today);
    const up = evs.filter((e) => e.date >= today);
    const days = [...new Set(up.map((e) => e.date))].slice(0, 30);
    return `<div class="o-dstrip">${days.map((d, i) => `<button data-jump="${d}" class="${d === today ? "today" : ""}"><small>${i && d.slice(5, 7) !== days[i - 1].slice(5, 7) ? +d.slice(5, 7) + "월 " : ""}${wdOf(d)}</small><b>${+d.slice(8, 10)}</b><i>${up.filter((e) => e.date === d).length}</i></button>`).join("")}</div>`
      + (live.length ? H("진행 중", "NOW") + live.map((e) => evRow(e, today)).join("") : "")
      + (up.length ? agenda(up, today) : empty("다가오는 일정이 없어요"));
  };

  // ----- 내 게임 -----
  PAGES.my = () => {
    const idx = GIDX, fol = idx.filter((g) => ME.follow.has(g.name));
    const row = (g) => { const un = gameItems(g.name).filter(isNew).length; return `<div class="g-cc" data-game="${esc(g.name)}" role="button" tabindex="0">${gLogo(g.name, "lg")}<span class="g-cc-b"><b>${ME.follow.has(g.name) ? "★ " : ""}${esc(g.name)}</b><small>소식 ${g.n} · 업데이트 ${g.upd}${g.t ? ` · ${ago(g.t)}` : ""}</small></span><span class="g-cc-n g-n">${un || g.n}<span class="g-u">${un ? "새 글" : "건"}</span></span><button class="o-star${ME.follow.has(g.name) ? " on" : ""}" data-fol="${esc(g.name)}" aria-label="팔로우"><svg><use href="#i-star"/></svg></button></div>`; };
    if (SUB.my === "follow") {
      if (!fol.length) return empty("팔로우한 게임이 없어요", "게임 화면에서 ☆ 팔로우를 누르면 여기와 홈 상단에 모입니다") + H("많이 나온 게임", "POPULAR") + `<div class="g-cgrid">${idx.slice(0, 12).map(row).join("")}</div>`;
      const feed = FEED.items.filter((x) => ME.follow.has(x.game) && !x.goods).slice(0, 40);
      return `<div class="g-cgrid">${fol.map(row).join("")}</div>` + H("내 게임 소식", "MY FEED") + list(feed, 40);
    }
    return count(idx.length, "개 게임 · 소식 많은 순") + `<div class="g-cgrid">${idx.map(row).join("")}</div>`;
  };

  // ---------- older items: monthly archive on the server, loaded on demand ----------
  let OKF = () => true;
  const ARC = { idx: null, v: "", next: 0, busy: false };
  async function arcIdx() {
    if (!ARC.idx) {
      try { const r = await fetch("data/archive/index.json?ts=" + Date.now(), { cache: "no-store" }); const j = r.ok ? await r.json() : {}; ARC.idx = j.months || []; ARC.v = j.updated_at || ""; }
      catch (e) { ARC.idx = []; }
    }
    return ARC.idx;
  }
  async function loadArchive(n = 1) {
    if (ARC.busy) return 0; ARC.busy = true; let added = 0;
    try {
      const idx = await arcIdx(), have = new Set(FEED.items.map((x) => x.id));
      for (let k = 0; k < n && ARC.next < idx.length; k++, ARC.next++) {
        try {
          const r = await fetch(`data/archive/${idx[ARC.next].m}.json?v=${encodeURIComponent(ARC.v)}`);
          if (!r.ok) continue;
          for (const x of (await r.json()).items || []) {
            if (have.has(x.id) || !OKF(x)) continue;
            x.arc = 1; x.title = ko(x.title) || x.title; if (x.game) x.game = ko(x.game) || x.game; if (x.summary) x.summary = ko(x.summary);
            FEED.items.push(x); have.add(x.id); added++;
          }
        } catch (e) { /* month unavailable */ }
      }
      if (added) {
        FEED.items.sort((a, b) => (a.published > b.published ? -1 : 1));
        IMG_N = {}; FEED.items.forEach((x) => { if (x.image) IMG_N[x.image] = (IMG_N[x.image] || 0) + 1; }); setTH(); gameIndex();
      }
    } finally { ARC.busy = false; }
    return added;
  }
  const hasMore = () => (PAGE === "news" && ["game", "goods", "collab", "event", "new"].includes(SUB.news)) || (PAGE === "update" && SUB.update !== "game") || (PAGE === "update");
  const moreArc = () => {
    const left = ARC.idx ? ARC.idx.slice(ARC.next) : null, m = left && left[0] ? left[0].m : "";
    if (left && !left.length && PAGE_N >= 6) return "";
    return `<button class="g-more-b" data-more>${m ? `지난 소식 더 보기 · ${+m.slice(5)}월` : "더 보기"}</button>`;
  };

  // ---------- router ----------
  let PAGE = "home";
  const main = $("#main"), tabsBar = $("#tabsBar");
  $("#navM").innerHTML = NAV.map(([k, l, , ic]) => `<a class="g-nav-i" href="#${k}" data-nav="${k}"><svg><use href="#${ic}"/></svg><span>${l}</span>${k === "my" ? '<em id="myBadge" hidden></em>' : ""}</a>`).join("");
  function render(keepScroll) {
    const y = window.scrollY;
    $("#ttl").textContent = PAGE === "home" ? "HOME" : (NAV.find((n) => n[0] === PAGE) || [])[1] || "";
    $$("#navM .g-nav-i").forEach((a) => a.classList.toggle("on", a.dataset.nav === PAGE));
    const tb = TABS[PAGE];
    tabsBar.innerHTML = tb ? `<div class="g-tabs" role="tablist">${tb.map(([k, l]) => `<button data-tab="${k}" aria-pressed="${SUB[PAGE] === k}">${l}</button>`).join("")}</div>` : "";
    main.className = PAGE === "home" ? "" : "g-main";
    main.innerHTML = (PAGES[PAGE] || PAGES.home)() + (hasMore() ? moreArc() : "");
    if (PAGE === "home") startCover(); else stopCover();
    if (keepScroll) window.scrollTo(0, Math.min(y, document.body.scrollHeight)); else window.scrollTo(0, 0);
    const t = tabsBar.querySelector('[aria-pressed="true"]'); if (t) t.scrollIntoView({ inline: "center", block: "nearest" });
  }
  function go(r, keep) {
    r = ALIAS[r] || r;
    const [p, s] = r.split("/");
    if (!PAGES[p]) return go("home");
    if (paneOpen()) closePane(true);
    if (p !== PAGE || (s && s !== SUB[p])) PAGE_N = 1;
    PAGE = p; if (s && TABS[p] && TABS[p].some(([k]) => k === s)) SUB[p] = s;
    render(keep);
    const h = "#" + p + (TABS[p] ? "/" + SUB[p] : "");
    if (location.hash !== h) history.replaceState(history.state, "", h);
  }
  window.addEventListener("hashchange", () => { const h = location.hash.slice(1); if (h && h !== PAGE + (TABS[PAGE] ? "/" + SUB[PAGE] : "")) go(h); });

  // ---------- home cover rotation ----------
  let cvT = null, cvI = 0;
  function paintCover(i) {
    const c = $("#cover"); if (!c || !PICKS.length) return;
    cvI = (i + PICKS.length) % PICKS.length; const x = PICKS[cvI];
    setArt(c, coverOf(x));
    $("#cvPick").dataset.id = x.id;
    $("#cvTtl").textContent = `오늘의 소식 ${cvI + 1}/${PICKS.length}`;
    $("#cvSub").textContent = cvSub(x);
    $("#cvJob").innerHTML = `${logo(x)}<span>${esc(cvJob(x))}</span>`;
    $$("#cvDots button").forEach((b, k) => b.setAttribute("aria-pressed", k === cvI));
  }
  function startCover() { stopCover(); cvI = 0; if (PICKS[0]) setArt($("#cover"), coverOf(PICKS[0])); if (PICKS.length > 1) cvT = setInterval(() => paintCover(cvI + 1), 5000); }
  function stopCover() { clearInterval(cvT); cvT = null; }

  // ---------- detail pane (phone: full page; PC: right pane) ----------
  const pane = $("#pane");
  let paneHist = false;
  const paneOpen = () => document.body.classList.contains("pane-on");
  function openPane(inner, act = "") {
    pane.innerHTML = `<div class="g-root"><div class="g-dbar"><button class="g-back" data-pclose><svg><use href="#i-back"/></svg>뒤로</button><span class="g-pn" id="paneTools"></span></div><div class="g-main g-ds">${inner}${act ? '<div class="o-pad"></div>' : ""}</div>${act}</div>`;
    document.body.classList.add("pane-on", "gsplit");
    pane.scrollTop = 0;
    if (!paneHist) { history.pushState({ pane: 1 }, "", location.hash); paneHist = true; }
    closeMenu();
  }
  function closePane(silent) {
    if (!paneOpen()) return;
    document.body.classList.remove("pane-on", "gsplit"); pane.innerHTML = ""; READ_X = null;
    if (paneHist) { paneHist = false; if (!silent) history.back(); else history.replaceState(null, "", location.hash); }
  }
  window.addEventListener("popstate", () => { if (paneOpen()) { paneHist = false; document.body.classList.remove("pane-on", "gsplit"); pane.innerHTML = ""; READ_X = null; } });

  // article reader
  const ART = {};
  async function loadArt(id) {
    if (ART[id] !== undefined) return ART[id];
    try { const r = await fetch(`data/a/${id}.json`, { cache: "force-cache" }); ART[id] = r.ok ? await r.json() : null; } catch (e) { ART[id] = null; }
    return ART[id];
  }
  let READ_X = null;
  async function openReader(x) {
    READ_X = x; markRead(x.id); $$(`[data-id="${CSS.escape(x.id)}"]`).forEach((el) => { const r = el.closest(".g-row"); if (r) r.classList.add("read"); });
    const c = catOf(x), im = thumbOf(x), g = x.game && !/^\[/.test(x.game) ? x.game : "";
    const d = x.event_date;
    const rel = g ? FEED.items.filter((y) => y.game === g && y.id !== x.id && !y.goods).slice(0, 3) : [];
    const head = `${im ? `<div class="g-dh">${bigImg(im)}</div>` : ""}
      <div class="g-dt"><p class="g-co">${logo(x, "md")}<span>${esc(g || x.src)}</span>${x.official ? '<i class="g-ver"></i>' : ""}${g ? `<span class="g-co-i" data-game="${esc(g)}" role="button">게임 보기 →</span>` : ""}</p>
      <h1 class="g-jt">${esc(x.title)}</h1><p class="g-jo">${esc(x.src)} · ${esc(RGN[x.region] || x.region || "")} · ${ago(x.published)}${(x.also || []).length ? ` · 외 ${x.also.length}곳 보도` : ""}</p></div>
      <dl class="g-facts"><div class="g-f"><dt>분류</dt><dd>${x.official ? "공식 공지" : CAT[c]}</dd></div><div class="g-f"><dt>지역</dt><dd>${esc(RGN[x.region] || x.region || "-")}</dd></div><div class="g-f ${d ? "big fit" : ""}"><dt>${d ? esc(x.event_label || "일정") : "중요도"}</dt><dd>${d ? md(d) : x.importance >= 3 ? "중요" : "보통"}</dd></div></dl>`;
    const tail = `<p class="g-src">출처: ${esc(x.src)}${(x.also || []).length ? ` 외 ${esc(x.also.join(", "))}` : ""}<br>본문은 원문 일부를 자동 번역한 내용입니다.</p>
      ${rel.length ? H("같은 게임 소식", "RELATED") + `<ul class="g-list">${rel.map(post).join("")}</ul>` : ""}`;
    const act = `<div class="g-act"><button class="g-btn2" data-share><svg><use href="#i-share"/></svg>공유</button><a class="g-btn1" href="${esc(x.url)}" target="_blank" rel="noopener">원문 보기 <svg><use href="#i-ext"/></svg></a></div>`;
    openPane(head + `<div id="rdMid"><p class="g-p sub" style="margin:16px 4px">본문 불러오는 중…</p></div>` + tail, act);
    const a = x.art ? await loadArt(x.id) : null;
    if (READ_X !== x) return;
    const pts = (a && a.points && a.points.length ? a.points : x.points) || [];
    let mid = pts.length ? H("핵심 정리", "KEY POINTS") + `<div class="g-body"><ul class="o-key">${pts.map((p) => `<li>${esc(p)}</li>`).join("")}</ul></div>` : "";
    if (a && (a.paras.length || a.imgs.length)) {
      const imgs = a.imgs.filter((u) => u !== im);
      let h = "", k = 0;
      a.paras.forEach((p, i) => { h += `<p>${esc(p)}</p>`; if ((i === 0 || i % 2 === 1) && imgs[k]) h += `<figure>${img(imgs[k++], 120)}</figure>`; });
      while (imgs[k] && k < 6) h += `<figure>${img(imgs[k++], 120)}</figure>`;
      mid += H("본문", "ARTICLE") + `<div class="g-body">${h}</div>`;
    } else {
      mid += (x.summary ? H("요약", "SUMMARY") + `<div class="g-body"><p>${esc(x.summary)}</p></div>` : "") + `<p class="g-p sub" style="margin:10px 4px">이 기사는 본문을 가져오지 못했어요. 아래 '원문 보기'로 볼 수 있습니다.</p>`;
    }
    const m = $("#rdMid"); if (m) m.innerHTML = mid;
  }
  async function share() {
    const x = READ_X; if (!x) return;
    try { if (navigator.share) { await navigator.share({ title: x.title, text: x.summary || x.title, url: x.url }); return; } } catch (e) { return; }
    try { await navigator.clipboard.writeText(`${x.title}\n${x.url}`); toast("제목과 링크를 복사했어요"); } catch (e) { toast("복사하지 못했어요"); }
  }

  // game page
  let CUR_GAME = "";
  function followBtn() { const on = ME.follow.has(CUR_GAME); return `<button class="g-btn2 sm o-follow${on ? " on" : ""}" data-follow><svg><use href="#i-star"/></svg>${on ? "팔로잉" : "팔로우"}</button>`; }
  function toggleFollow(name) {
    ME.follow.has(name) ? ME.follow.delete(name) : ME.follow.add(name); saveFollow(); gameIndex();
    toast(ME.follow.has(name) ? `${name}: 홈 '내 게임'에 고정했어요` : `${name}: 팔로우 해제`);
    const b = $("[data-follow]", pane); if (b) b.outerHTML = followBtn();
    render(true);
  }
  function openGame(name) {
    const arr = gameItems(name), today = kstDate();
    const upd = arr.filter(isUpd).sort((a, b) => (b.official ? 1 : 0) - (a.official ? 1 : 0) || (b.importance || 0) - (a.importance || 0) || (b.published > a.published ? 1 : -1));
    const evs = allEvents().filter((e) => e.game === name && e.date >= today);
    const vids = gameVideos(name).slice(0, 6);
    const gc = arr.filter((x) => x.goods || x.collab);
    const cover = GAME_IMG[name] || (arr.find((x) => x.image && !x.goods) || {}).image;
    CUR_GAME = name;
    const up = (FEED.upcoming || []).find((g) => g.ko === name);
    const next = evs[0] ? dLabel(dayDiff(evs[0].date, today)) : up && up.date ? md(up.date) : "-";
    openPane(`${cover ? `<div class="g-dh">${bigImg(cover)}</div>` : ""}
      <div class="g-dt"><p class="g-co">${gLogo(name, "md")}<span>${esc(name)}</span>${followBtn()}</p><h1 class="g-jt">${esc(name)}</h1><p class="g-jo">${up ? esc([up.en !== up.ko ? up.en : "", up.dev].filter(Boolean).join(" · ")) : `최근 소식 ${arr.length}건`}</p></div>
      <dl class="g-facts"><div class="g-f big"><dt>소식</dt><dd>${arr.length}</dd></div><div class="g-f big fit"><dt>업데이트</dt><dd>${upd.length}</dd></div><div class="g-f big ${evs[0] && dayDiff(evs[0].date, today) <= 1 ? "hot" : ""}"><dt>다음 일정</dt><dd>${next}</dd></div></dl>
      ${evs.length ? H("다가오는 일정", "SCHEDULE") + evs.slice(0, 8).map((e) => evRow(e, today)).join("") : ""}
      ${H("주요 업데이트", "UPDATE")}${upd.length ? `<ul class="g-list">${upd.slice(0, 12).map(post).join("")}</ul>` : empty("업데이트 소식이 아직 없어요")}
      ${vids.length ? H("공식 영상", "VIDEO") + `<div class="o-strip">${vids.map(([v, i]) => vcard(v, i)).join("")}</div>` : ""}
      ${gc.length ? H("굿즈 · 콜라보", "GOODS") + `<div class="o-gg">${gc.slice(0, 6).map(gcard).join("")}</div>` : ""}
      ${H("전체 소식", "ALL NEWS")}${list(arr.filter((x) => !x.goods), 40)}`);
  }

  // anime / manga info
  function openInfo(key) {
    const [t, k] = key.split(":");
    const a = t === "anime" ? (FEED.ranks.anime_season || [])[+k] : t === "manga" ? (FEED.ranks.manga_oricon || [])[+k] : (FEED.anime || []).find((z) => z.key === k);
    if (!a) return;
    const rows = [["순위", a.rank ? `${a.rank}위` : ""], ["원제", a.title_ko ? a.title : ""], ["제작", a.studio], ["작가", a.author], ["출판사", a.publisher], ["주간 판매", a.sales], ["평점", a.score && a.score !== "-" ? `★ ${a.score}` : ""], ["보고싶어요", a.clips], ["공개", a.date], ["분류", a.kind]].filter((r) => r[1]);
    const news = FEED.items.filter((x) => { const n = nm(a).split(/\s\d/)[0]; return n.length >= 2 && (x.title.includes(n) || (x.title_orig || "").includes(a.title.split(/\s\d/)[0])); }).slice(0, 5);
    openPane(`<div class="o-inf"><div class="o-infocv">${img(a.cover || a.image, 0)}</div><div style="min-width:0"><p class="g-co" style="margin:0;font:700 13px/1 var(--f);color:var(--sub)">${t === "manga" ? "오리콘" : t === "anime" ? "Filmarks" : "AniList"}</p><h1 class="g-jt">${esc(nm(a))}</h1></div></div>
      <dl class="o-dl">${rows.map((r) => `<dt>${r[0]}</dt><dd>${esc(r[1])}</dd>`).join("")}</dl>
      ${news.length ? H("관련 소식", "NEWS") + `<ul class="g-list">${news.map(post).join("")}</ul>` : ""}`,
      `<div class="g-act" style="grid-template-columns:1fr"><a class="g-btn1" href="${esc(a.url)}" target="_blank" rel="noopener">상세 페이지 열기 <svg><use href="#i-ext"/></svg></a></div>`);
  }

  // search
  function openSearch() {
    openPane(`<div class="g-srch"><input id="qField" type="search" placeholder="게임, 작품, 키워드 검색" autocomplete="off" enterkeyhint="search" aria-label="검색어"></div><div id="qOut"></div>`);
    const f = $("#qField"); runSearch(""); setTimeout(() => f.focus(), 200);
    let qT; f.addEventListener("input", () => { clearTimeout(qT); qT = setTimeout(() => runSearch(f.value), 180); });
    loadArchive(99).then((n) => { if (n && $("#qField")) runSearch($("#qField").value); });
  }
  function runSearch(q) {
    q = q.trim().toLowerCase(); const out = $("#qOut"); if (!out) return;
    const chip = (g) => `<button class="g-qc" data-game="${esc(g.name)}">${ME.follow.has(g.name) ? "★ " : ""}${esc(g.name)} <b>${g.n}</b></button>`;
    if (!q) { out.innerHTML = H("게임 바로가기", "GAMES") + `<div class="o-qg">${GIDX.slice(0, 16).map(chip).join("")}</div>`; return; }
    const hit = (x) => [x.title, x.title_orig, x.summary, x.game, x.src].some((s) => s && String(s).toLowerCase().includes(q));
    const items = FEED.items.filter(hit), games = GIDX.filter((g) => g.name.toLowerCase().includes(q));
    const vids = FEED.videos.map((v, i) => [v, i]).filter(([v]) => (v.title + " " + v.ch).toLowerCase().includes(q)).slice(0, 6);
    out.innerHTML = (games.length ? H("게임", "GAMES") + `<div class="o-qg">${games.map(chip).join("")}</div>` : "")
      + (vids.length ? H("영상", "VIDEO") + `<div class="o-strip">${vids.map(([v, i]) => vcard(v, i)).join("")}</div>` : "")
      + H("소식", "NEWS", `<em class="g-h-tag" style="background:var(--blue-f)">${items.length}</em>`) + list(items, 60);
  }
  function openHot() {
    const arr = FEED.items.filter((x) => x.importance >= 3 && new Date(x.published) > Date.now() - 48 * 3600e3);
    openPane(`<div class="g-dt"><h1 class="g-jt">중요 소식</h1><p class="g-jo">최근 48시간 · 출시일 · 서비스 종료 · 신작 발표 등</p></div>` + (arr.length ? `<ul class="g-list" style="margin-top:14px">${arr.map(post).join("")}</ul>` : empty("최근 이틀간 중요 소식이 없어요")));
  }

  // settings
  const MODES = { all: "전부 받기", hot: "중요만 즉시 + 아침 묶음", morning: "아침 묶음만", off: "끄기" };
  function openPrefs() {
    const th = store.get("on-theme2") || "light", mode = store.get("on-mode") || "hot";
    const stale = ((FEED.health || {}).stale || []);
    openPane(`<div class="g-dt"><h1 class="g-jt">설정 · 알림</h1><p class="g-jo">이 폰에만 저장됩니다</p></div><div class="o-set">
      <details class="g-sec" open><summary class="g-band">화면 모드 <small>THEME</small><i class="g-chev"></i></summary><div class="g-panel">${seg("theme", [["light", "라이트"], ["dark", "다크"], ["auto", "자동"]], th)}</div></details>
      <details class="g-sec" open><summary class="g-band">알림 단계 <small>NOTICE</small><i class="g-chev"></i></summary><div class="g-panel"><div class="g-opts" id="modeSel">${Object.entries(MODES).map(([k, l]) => `<button data-mode="${k}" aria-pressed="${k === mode}">${l}</button>`).join("")}</div><p>밤 11시 ~ 아침 8시에는 알림이 오지 않고, 아침에 묶어서 옵니다.</p></div></details>
      <details class="g-sec"><summary class="g-band">알림 연결 (처음 한 번) <small>PUSH</small><i class="g-chev"></i></summary><div class="g-panel">
        <p>1) 알림 키를 만들고 복사 → 2) GitHub 저장소 Settings → Secrets and variables → Actions → New repository secret에 이름 <b>VAPID_PRIVATE_KEY</b>로 붙여넣기 → 3) 알림 켜기</p>
        <button class="g-btn2 sm" id="pushKeyBtn">1. 알림 키 만들기</button>
        <div id="pushStep1" hidden><input id="vapidOut" readonly aria-label="알림 키"><button class="g-btn2 sm" id="copyKey">키 복사</button> <a class="g-btn2 sm" href="https://github.com/${REPO}/settings/secrets/actions/new" target="_blank" rel="noopener">2. GitHub 비밀값 등록 화면</a></div>
        <button class="g-btn1 sm" id="pushOnBtn">3. 알림 켜기</button><p id="pushState">${store.get("on-push") ? "이 폰은 알림이 연결되어 있어요." : ""}</p></div></details>
      <details class="g-sec"><summary class="g-band">GitHub 토큰 <small>TOKEN</small><i class="g-chev"></i></summary><div class="g-panel"><p>'지금 수집' 버튼과 알림 설정 저장에 씁니다. 권한은 otaku-news 저장소의 Actions 읽기/쓰기만.</p><input id="tokenField" type="password" placeholder="github_pat_..." autocomplete="off" aria-label="GitHub 토큰" value="${esc(token())}"></div></details>
      <details class="g-sec" open><summary class="g-band">데이터 상태 <small>STATUS</small><i class="g-chev"></i></summary><div class="g-panel"><p>${FEED.updated_at ? `마지막 수집: <b>${new Date(FEED.updated_at).toLocaleString("ko-KR")}</b> · 소식 ${FEED.items.length}건` : "아직 수집 전"}</p><p>${FEED.updated_at ? (stale.length ? `3일 넘게 소식이 없는 출처 ${stale.length}곳: ${esc(stale.slice(0, 8).join(", "))}${stale.length > 8 ? " 외" : ""}` : "모든 출처 정상") : ""}</p><p>자동 수집: 약 3시간마다 (새벽 2~7시 제외)</p></div></details>
    </div>`);
    $("#tokenField").addEventListener("change", (e) => { store.set("on-token", e.target.value.trim()); toast(e.target.value.trim() ? "토큰을 이 폰에 저장했어요" : "토큰을 지웠어요"); });
    $("#pushKeyBtn").onclick = async () => { const k = await vapidKeys(); $("#vapidOut").value = k.d; $("#pushStep1").hidden = false; };
    $("#copyKey").onclick = async () => { try { await navigator.clipboard.writeText($("#vapidOut").value); toast("복사했어요"); } catch (e) { $("#vapidOut").select(); toast("길게 눌러 복사해주세요"); } };
    $("#pushOnBtn").onclick = pushOn;
  }
  function setTheme(t) {
    store.set("on-theme2", t);
    const dark = t === "dark" || (t === "auto" && matchMedia("(prefers-color-scheme: dark)").matches);
    document.documentElement.setAttribute("data-theme", dark ? "dark" : "light");
  }

  // ---------- menu ----------
  const menu = $("#menu"), menuBg = $("#menuBg");
  function openMenu() {
    const unread = FEED.items.filter(isNew).length, hot = FEED.items.filter((x) => x.importance >= 3 && new Date(x.published) > Date.now() - 48 * 3600e3).length;
    const iss = FEED.items.filter((x) => catOf(x) === "iss").length;
    const li = (attr, ic, t, s, n) => `<li><button ${attr}><svg><use href="#${ic}"/></svg><span>${t}<small>${s}</small></span>${n ? `<i class="n">${n}</i>` : ""}</button></li>`;
    $("#menuIn").innerHTML = `<p class="g-mn-h">MENU</p><ul>
      ${li('data-act="collect"', "i-refresh", "지금 수집", polling ? "수집 중 · 끝나면 화면이 바뀝니다" : "새 소식을 바로 가져와요 · 3~5분")}
      ${li('data-act="hot"', "i-alert", "중요 소식", "최근 48시간", hot)}
      ${li('data-act="search"', "i-search", "검색", "게임 · 작품 · 키워드")}
      ${li('data-go="news/issue"', "i-bell", "이슈", "분쟁 · 논란 · 서비스 종료", iss)}
      ${li('data-act="readall"', "i-check", "모두 읽음", "새 글 표시 지우기", unread)}
      ${li('data-act="prefs"', "i-gear", "설정 · 알림", "화면 모드 · 알림 · 토큰")}
      ${standalone ? "" : li('data-act="guide"', "i-install", "홈 화면에 추가", "앱처럼 쓰기")}</ul>`;
    menu.classList.add("open"); menuBg.hidden = false;
  }
  function closeMenu() { menu.classList.remove("open"); menuBg.hidden = true; }

  // ---------- video ----------
  function openVid(v) {
    if (!v) return;
    const i = FEED.videos.indexOf(v);
    $("#vframe").innerHTML = `<iframe src="https://www.youtube.com/embed/${encodeURIComponent(v.id)}?playsinline=1&autoplay=1&rel=0&modestbranding=1" title="${esc(v.title)}" allow="autoplay; encrypted-media; picture-in-picture; fullscreen; web-share" allowfullscreen></iframe>`;
    $("#vtitle").textContent = v.title; $("#vch").textContent = `${v.ch} · ${ago(v.published)}`;
    $("#vyt").href = `https://www.youtube.com/watch?v=${encodeURIComponent(v.id)}`;
    const base = baseCh(v.ch);
    const next = FEED.videos.map((w, k) => [w, k]).filter(([, k]) => k !== i).sort((p, q) => (baseCh(q[0].ch) === base) - (baseCh(p[0].ch) === base)).slice(0, 10);
    $("#vnext").innerHTML = next.map(([w, k]) => `<div class="o-vn" data-v="${k}" role="button" tabindex="0"><span class="o-vt">${img(w.thumb_fb || w.thumb, 0)}</span><span><b>${esc(w.title)}</b><small>${esc(w.ch)} · ${ago(w.published)}</small></span></div>`).join("");
    $("#vpop").hidden = false; $("#vpop .g-pop-b").scrollTop = 0;
  }
  function closeVid() { $("#vpop").hidden = true; $("#vframe").innerHTML = ""; }

  // ---------- clicks ----------
  document.addEventListener("click", (e) => {
    const t = e.target;
    if (t.closest("#menuBg")) { closeMenu(); return; }
    if (t.closest("[data-vclose]")) { closeVid(); return; }
    if (t.closest("[data-gclose]")) { $("#guide").hidden = true; store.set("on-guide", "1"); return; }
    const nav = t.closest("[data-nav]"); if (nav) { e.preventDefault(); closeMenu(); go(nav.dataset.nav === PAGE && !paneOpen() ? nav.dataset.nav : nav.dataset.nav + (TABS[nav.dataset.nav] ? "/" + SUB[nav.dataset.nav] : "")); if (nav.dataset.nav === PAGE) window.scrollTo({ top: 0, behavior: "smooth" }); return; }
    if (t.closest("[data-pclose]")) { closePane(); return; }
    const tab = t.closest("[data-tab]"); if (tab) { go(PAGE + "/" + tab.dataset.tab); return; }
    const sg = t.closest("[data-seg] button"); if (sg) { const id = sg.parentElement.dataset.seg; if (id === "theme") { setTheme(sg.dataset.v); $$("button", sg.parentElement).forEach((b) => b.setAttribute("aria-pressed", b === sg)); return; } ST[id] = sg.dataset.v; PAGE_N = 1; render(true); return; }
    const cp = t.closest("[data-chip] button"); if (cp) { ST[cp.parentElement.dataset.chip] = cp.dataset.v; PAGE_N = 1; render(true); return; }
    const wk = t.closest("[data-wk] button"); if (wk) { ST.wday = +wk.dataset.v; render(true); return; }
    const cv = t.closest("[data-cv]"); if (cv) { paintCover(+cv.dataset.cv); startCover(); paintCover(+cv.dataset.cv); return; }
    const jm = t.closest("[data-jump]"); if (jm) { const el = $("#d-" + jm.dataset.jump); if (el) window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 120, behavior: "smooth" }); return; }
    const gl = t.closest("[data-go]"); if (gl) { closeMenu(); go(gl.dataset.go); return; }
    const md_ = t.closest("[data-mode]"); if (md_) { setMode(md_.dataset.mode); return; }
    const act = t.closest("[data-act]"); if (act) {
      const a = act.dataset.act; closeMenu();
      if (a === "collect") collect(); else if (a === "hot") openHot(); else if (a === "search") openSearch(); else if (a === "prefs") openPrefs();
      else if (a === "guide") $("#guide").hidden = false;
      else if (a === "readall") { FEED.items.forEach((x) => isNew(x) && markRead(x.id)); render(true); toast("모두 읽음 처리했어요"); }
      return;
    }
    if (t.closest("[data-follow]")) { toggleFollow(CUR_GAME); return; }
    const fo = t.closest("[data-fol]"); if (fo) { toggleFollow(fo.dataset.fol); return; }
    if (t.closest("[data-share]")) { share(); return; }
    if (t.closest("[data-more]")) { const b = t.closest("[data-more]"); b.disabled = true; b.textContent = "불러오는 중…"; PAGE_N++; loadArchive(1).then(() => render(true)); return; }
    const gt = t.closest("[data-game]"); if (gt) { openGame(gt.dataset.game); return; }
    const c = t.closest("[data-id]"); if (c && c.dataset.id) { const x = FEED.items.find((i) => i.id === c.dataset.id); if (x) openReader(x); return; }
    const v = t.closest("[data-v]"); if (v && (v.classList.contains("o-vc") || v.classList.contains("o-vn"))) { openVid(FEED.videos[+v.dataset.v]); return; }
    const du = t.closest("[data-url]"); if (du) { window.open(du.dataset.url, "_blank", "noopener"); return; }
    const inf = t.closest("[data-info]"); if (inf && inf.dataset.info) { openInfo(inf.dataset.info); return; }
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { if (!$("#vpop").hidden) closeVid(); else if (menu.classList.contains("open")) closeMenu(); else closePane(); }
    if (e.key === "Enter" && e.target.matches('[role="button"]')) e.target.click();
  });
  $("#menuBtn").onclick = (e) => { e.stopPropagation(); menu.classList.contains("open") ? closeMenu() : openMenu(); };
  $("#colBtn").onclick = collect;

  // ---------- data ----------
  function ingest(j) {
    FEED = Object.assign({ items: [], videos: [], charts: [], briefing: [], anime: [], ranks: {} }, j);
    const EXCL = /소녀전선(?!\s*2|\s*[:：]|\s*블루|\s*뉴럴|\s*결전|\s*시리즈)|少女前线(?!\s*2|\s*[:：])|Girls\'? ?Frontline(?! ?2|:)|소전1|카운터 ?사이드|COUNTER ?: ?SIDE|カウンターサイド|스노우 ?브레이크|Snowbreak|尘白|スノウブレイク|킹스 ?레이드|스타 ?리프|하이큐!! ?(ALL|FLY)|농구 ?소녀|篮球少女|진혼가|镇魂街|SAMANSA|사만사|サマンサ|가디언 ?테일즈|ガーディアンテイルズ|坎公骑冠剑|Guardian Tales|스타 ?레조넌스|Star Resonance|星痕共鸣|인피니티 ?니키|Infinity Nikki|无限暖暖|インフィニティニキ|뉴럴 ?클라우드|Neural Cloud|云图计划|에버소울|EVERSOUL|어비스디아|ABYSSDIA|테일즈 ?오브|옥토패스|OCTOPATH|몬스터 ?헌터 ?나우|Monster Hunter Now|신월동행|新月同行|아우터 ?플레인|OUTERPLANE/i;
    const EXCL_G = /원펀맨|ワンパンマン|One ?Punch|죠죠|ジョジョ|JoJo/i;
    const ok = (o) => !EXCL.test(JSON.stringify([o.title, o.title_ko, o.game, o.src, o.name, o.title_orig])) && (o.cat === "ani" || o.goods || !EXCL_G.test(JSON.stringify([o.title, o.game, o.src, o.title_ko])));
    OKF = ok; ARC.next = 0; ARC.idx = null; PAGE_N = 1;
    FEED.items = FEED.items.filter(ok); FEED.charts = (FEED.charts || []).filter(ok);
    Object.keys(FEED.ranks || {}).forEach((k) => { if (Array.isArray(FEED.ranks[k])) FEED.ranks[k] = FEED.ranks[k].filter(ok); });
    if (FEED.upcoming) FEED.upcoming = FEED.upcoming.filter(ok);
    FEED.items.forEach((x) => { x.title = ko(x.title) || x.title; if (x.game) x.game = ko(x.game) || x.game; if (x.summary) x.summary = ko(x.summary); });
    (FEED.videos || []).forEach((v) => { v.title = ko(v.title) || v.title; });
    IMG_N = {}; FEED.items.forEach((x) => { if (x.image) IMG_N[x.image] = (IMG_N[x.image] || 0) + 1; }); setTH();
    ANIME_IPS = new Set(FEED.anime_ips || []); gameIndex();
  }
  function paintMeta() {
    const up = FEED.updated_at ? new Date(FEED.updated_at) : null;
    const t = polling ? "수집 중…" : up ? `수집 완료 · ${up.getMonth() + 1}/${up.getDate()} ${hhmm(up)}` : "수집 전";
    $("#colBtn").textContent = t; $("#colBtn2").textContent = t;
    const hot = FEED.items.filter((x) => x.importance >= 3 && new Date(x.published) > Date.now() - 24 * 3600e3).length;
    $("#menuDot").hidden = !hot;
    const un = FEED.items.filter((x) => ME.follow.has(x.game) && isNew(x)).length, b = $("#myBadge");
    if (b) { b.hidden = !un; b.textContent = un > 9 ? "9+" : un; }
  }
  let warm = false, loadedOnce = false;
  async function load() {
    if (!warm && "caches" in window) {
      warm = true;
      try {
        const hit = await caches.match(new URL("data/app.json", location.href).pathname);
        if (hit && !FEED.items.length) { ingest(await hit.json()); render(true); paintMeta(); setBoot(70); }
      } catch (e) { /* no cache yet */ }
    }
    setBoot(45);
    try {
      let r = await fetch("data/app.json?ts=" + Date.now(), { cache: "no-store" }).catch(() => null);
      if (!r || !r.ok) r = await fetch("data/feed.json?ts=" + Date.now(), { cache: "no-store" });
      if (!r.ok) throw new Error(r.status);
      const j = await r.json();
      if (!loadedOnce || j.updated_at !== FEED.updated_at) { ingest(j); if (!paneOpen()) render(loadedOnce); }
    } catch (e) { /* offline */ }
    loadedOnce = true; paintMeta(); setBoot(100);
    return FEED;
  }

  // ---------- toast / dispatch / collect ----------
  let tt;
  function toast(m) { const el = $("#toast"); el.textContent = m; el.classList.add("on"); clearTimeout(tt); tt = setTimeout(() => el.classList.remove("on"), 2600); }
  const token = () => (store.get("on-token") || "").trim();
  async function dispatch(workflow, inputs) {
    const t = token();
    if (!t) { toast("설정에서 GitHub 토큰을 먼저 넣어주세요"); openPrefs(); return false; }
    try {
      const r = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${workflow}/dispatches`, { method: "POST", headers: { Authorization: "Bearer " + t, Accept: "application/vnd.github+json" }, body: JSON.stringify({ ref: "main", inputs: inputs || {} }) });
      if (r.status === 204) return true;
      toast(r.status === 401 || r.status === 403 ? "토큰 권한을 확인해주세요 (Actions 읽기/쓰기)" : `요청 실패 (${r.status})`);
    } catch (e) { toast("인터넷 연결을 확인해주세요"); }
    return false;
  }
  let polling = null;
  async function collect() {
    if (polling) { toast("이미 수집 중이에요. 3~5분 걸립니다"); return; }
    if (!(await dispatch("collect.yml"))) return;
    toast("수집을 시작했어요. 끝나면 화면이 바뀝니다");
    const bar = document.createElement("div"); bar.className = "o-prog"; document.body.appendChild(bar);
    const before = FEED.updated_at, t0 = Date.now();
    polling = setInterval(async () => {
      if (Date.now() - t0 > 15 * 60e3) { clearInterval(polling); polling = null; bar.remove(); paintMeta(); toast("수집이 늦어지고 있어요"); return; }
      const f = await load();
      if (f.updated_at && f.updated_at !== before) { clearInterval(polling); polling = null; bar.remove(); paintMeta(); toast(`새 소식 ${f.new_count || 0}건이 도착했어요`); }
    }, 20000);
    paintMeta();
  }
  async function setMode(m) {
    const prev = store.get("on-mode") || "hot";
    const paint = (v) => $$("[data-mode]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.mode === v));
    paint(m);
    if (await dispatch("settings.yml", { mode: m })) { store.set("on-mode", m); toast("알림 단계를 저장했어요"); } else paint(prev);
  }

  // ---------- push ----------
  const b64u = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  const unb64u = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), (c) => c.charCodeAt(0));
  async function vapidKeys() {
    const saved = store.get("on-vapid"); if (saved) return JSON.parse(saved);
    const kp = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign"]);
    const k = { pub: b64u(await crypto.subtle.exportKey("raw", kp.publicKey)), d: (await crypto.subtle.exportKey("jwk", kp.privateKey)).d };
    store.set("on-vapid", JSON.stringify(k)); return k;
  }
  async function encryptSub(subJson, pubB64u) {
    const peer = await crypto.subtle.importKey("raw", unb64u(pubB64u), { name: "ECDH", namedCurve: "P-256" }, false, []);
    const eph = await crypto.subtle.generateKey({ name: "ECDH", namedCurve: "P-256" }, true, ["deriveBits"]);
    const bits = await crypto.subtle.deriveBits({ name: "ECDH", public: peer }, eph.privateKey, 256);
    const hk = await crypto.subtle.importKey("raw", bits, "HKDF", false, ["deriveKey"]);
    const key = await crypto.subtle.deriveKey({ name: "HKDF", hash: "SHA-256", salt: new Uint8Array(0), info: new TextEncoder().encode("otaku-news-sub") }, hk, { name: "AES-GCM", length: 256 }, false, ["encrypt"]);
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const c = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, key, new TextEncoder().encode(subJson));
    return JSON.stringify({ epk: b64u(await crypto.subtle.exportKey("raw", eph.publicKey)), iv: b64u(iv), c: b64u(c) });
  }
  async function pushOn() {
    const out = $("#pushState"), say = (cls, m) => { out.className = cls; out.textContent = m; };
    if (!("serviceWorker" in navigator) || !("PushManager" in window)) return say("o-err", "홈 화면에 추가한 앱에서 눌러주세요.");
    if (!token()) return say("o-err", "GitHub 토큰을 먼저 넣어주세요.");
    try {
      if ((await Notification.requestPermission()) !== "granted") return say("o-err", "알림 권한이 꺼져 있어요. 아이폰 설정 → 알림에서 켜주세요.");
      const k = await vapidKeys(), reg = await navigator.serviceWorker.ready;
      let sub = await reg.pushManager.getSubscription(); if (sub) await sub.unsubscribe();
      sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: unb64u(k.pub) });
      if (await dispatch("settings.yml", { sub: await encryptSub(JSON.stringify(sub.toJSON()), k.pub), test: "1" })) { say("o-ok", "연결했어요. 1~2분 안에 테스트 알림이 옵니다."); store.set("on-push", "1"); }
    } catch (e) { say("o-err", "연결 실패: " + (e && e.message ? e.message : e)); }
  }

  // ---------- install guide ----------
  const standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
  if (!standalone && /iPhone|iPad|iPod/.test(navigator.userAgent) && !store.get("on-guide")) setTimeout(() => { $("#guide").hidden = false; }, 3500);

  // ---------- boot ----------
  setTheme(store.get("on-theme2") || "light");
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { if ((store.get("on-theme2") || "light") === "auto") setTheme("auto"); });
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
  const WANT = (location.hash.slice(1) || "home").replace(/[^a-z/]/g, "") || "home";
  { const r = ALIAS[WANT] || WANT, [p, s] = r.split("/"); if (PAGES[p]) { PAGE = p; if (s && TABS[p] && TABS[p].some(([k]) => k === s)) SUB[p] = s; } }
  render(); setBoot(30);
  load();
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible" && loadedOnce) load(); });
})();
