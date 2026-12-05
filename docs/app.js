/* OTAKU NEWS app v2 — channel pager */
(function () {
  "use strict";
  const REPO = "Korrieau/otaku-news";
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const store = { get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} } };

  // ---------- decorative assets ----------
  const enc = (s) => "url(\"data:image/svg+xml," + encodeURIComponent(s) + "\")";
  const rs = document.documentElement.style;
  rs.setProperty("--pat", enc(`<svg xmlns='http://www.w3.org/2000/svg' width='220' height='220'><g fill='white' fill-opacity='.18' font-family='Poppins,sans-serif' font-weight='900'><text x='6' y='40' font-size='26'>OTAKU</text><text x='118' y='150' font-size='26'>news</text></g><g fill='white' fill-opacity='.22'><path d='M180 30c.4 3 2 5.4 6 6.6-4 1.2-5.6 3.6-6 6.6-.4-3-2-5.4-6-6.6 4-1.2 5.6-3.6 6-6.6z'/><circle cx='110' cy='90' r='3'/></g></svg>`));
  rs.setProperty("--pat2", enc(`<svg xmlns='http://www.w3.org/2000/svg' width='200' height='110'><g fill='white' fill-opacity='.13' font-family='Poppins,sans-serif' font-weight='900' font-size='22'><text x='8' y='34'>OTAKU news</text><text x='-92' y='88'>OTAKU news</text><text x='108' y='88'>OTAKU news</text></g></svg>`));
  rs.setProperty("--wavehead", enc(`<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 400 110' preserveAspectRatio='none'><path d='M0 0H400V40C330 70 290 30 220 62S90 96 0 80Z'/></svg>`));
  rs.setProperty("--clouds", enc(`<svg xmlns='http://www.w3.org/2000/svg' width='360' height='360'><g fill='white' fill-opacity='.55'><ellipse cx='70' cy='80' rx='60' ry='22'/><ellipse cx='270' cy='240' rx='70' ry='24'/></g></svg>`));

  // ---------- constants ----------
  const CAT = {
    new: ["신작", "c-new", "#28C3FF"], upd: ["게임 소식", "c-upd", "#3B4FE4"], up2: ["업데이트", "c-upd", "#3B4FE4"], iss: ["이슈", "c-iss", "#EC4F9B"],
    ani: ["애니·버튜버", "c-ani", "#8C6CFF"], evt: ["콜라보", "c-evt", "#FFA31A"], off: ["행사", "c-off", "#E2453C"], gds: ["굿즈", "c-gds", "#1FB5A0"],
  };
  const GR = {
    new: "linear-gradient(135deg,#28C3FF,#7BE2F2)", upd: "linear-gradient(135deg,#3B4FE4,#7B8CFF)", up2: "linear-gradient(135deg,#3B4FE4,#7B8CFF)", iss: "linear-gradient(135deg,#EC4F9B,#FFA3CF)",
    ani: "linear-gradient(135deg,#8C6CFF,#C7B6FF)", off: "linear-gradient(135deg,#E2453C,#FF9A7A)", evt: "linear-gradient(135deg,#FFA31A,#FFD34D)", gds: "linear-gradient(135deg,#1FB5A0,#7BE2C8)",
  };
  const RGN = { KR: "한국", CN: "중국", JP: "일본", TW: "대만", US: "미국", GL: "글로벌" };
  const catOf = (x) => (x.cat === "gds" || x.goods || /굿즈|피규어|グッズ|フィギュア|周边|手办/.test((x.title_orig || "") + x.title)) ? "gds" : (x.official || (x.upd === true && (x.cat === "upd" || !CAT[x.cat])) ? "up2" : CAT[x.cat] ? x.cat : "upd");
  const CHANNELS = [
    ["home", "오늘"], ["game", "게임"], ["update", "업데이트"], ["new", "신작"], ["shop", "굿즈·콜라보"],
    ["event", "행사"], ["animanga", "애니·만화"], ["media", "영상"],
  ];
  // old channel keys now live inside a merged tab: [tab, sub-view]
  const SUBCH = { goods: ["shop", "goods"], collab: ["shop", "collab"], anime: ["animanga", "anime"], manga: ["animanga", "manga"], video: ["media", "video"], vtuber: ["media", "vtuber"] };
  const ANIME_SRC = new Set(["アニメ!アニメ!", "Crunchyroll", "Anime Corner"]);
  const RX = {
    vt: /VTuber|Vtuber|Vチューバー|バーチャル|ホロライブ|にじさんじ|hololive|nijisanji|버튜버|홀로라이브|니지산지|스텔라이브|이세계아이돌|VSPO|ぶいすぽ/i,
    manga: /漫画|マンガ|コミック|コミックス|連載|単行本|巻|만화|웹툰|연재|단행본|manga|comic|漫畫|连载/i,
    anime: /アニメ|TVアニメ|劇場版|放送|애니|극장판|anime|动画|動畫|新番/i,
  };

  let FEED = { items: [], videos: [], charts: [], briefing: [], anime: [], ranks: {} };
  const ST = { gameRg: "all", gameName: "", newSeg: "plan", aniSeg: "rank", gameView: "news", updView: "game", updGame: "", wday: null, mangaSeg: "rank", goodsMk: "all", colRg: "all", vidCat: "all", shop: "goods", animanga: "anime", media: "video" };

  // ---------- personal state (this phone only) ----------
  const jget = (k, d) => { try { return JSON.parse(store.get(k) || "") || d; } catch (e) { return d; } };
  const ME = { follow: new Set(jget("on-follow", [])), read: new Set(jget("on-read", [])) };
  const SEEN0 = +(store.get("on-last") || 0) || Date.now() - 24 * 3600e3;  // last visit at boot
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
  function mono(x) {
    const t = String(x.game || x.title_ko || x.title || x.src || "N").replace(/[^\p{L}\p{N}]/gu, "");
    return esc(t.slice(0, /[A-Za-z]/.test(t[0]) ? 2 : 1).toUpperCase());
  }
  // resized webp through an image CDN (much lighter); falls back to the original, then to alt2
  const px = (u, w) => /^https?:\/\//.test(u) && !/\.gif(\?|$)/i.test(u) && !/wsrv\.nl|ytimg\.com|githubusercontent/.test(u) ? `https://wsrv.nl/?url=${encodeURIComponent(u.replace(/^https?:\/\//, ""))}&w=${w}&output=webp&q=78&we` : u;
  // own thumbnails (docs/th, made by the collector) first: fast and never hotlink-blocked
  let TH = {};
  const setTH = () => { TH = {}; FEED.items.concat(Object.values(FEED.covers || {}), Object.values(FEED.icons || {})).forEach((x) => { if (x.th && x.image) TH[x.image] = "th/" + x.th + ".webp"; }); };
  const img = (src, min = 0, alt2 = "") => {
    if (!src) return "";
    const own = TH[src];
    src = src.replace(/^http:\/\//, "https://");
    const w = px(src, min >= 300 ? 900 : 520);
    const p = own || w, alts = [...new Set([own ? w : "", w !== src ? src : "", alt2].filter((u) => u && u !== p && !/\s/.test(u)))].join(" ");
    return `<img src="${esc(p)}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" data-fb data-min="${min}"${alts ? ` data-alt="${esc(alts)}"` : ""}>`;
  };
  const ico = (d) => d ? `<img class="srcico" src="icons/src/${esc(d)}.png" alt="" loading="lazy" data-fb>` : "";
  const ribbon = (c) => `<span class="ribbon ${CAT[c][1]}"><span>${CAT[c][0]}</span></span>`;
  const tag = (c) => `<span class="tag ${CAT[c][1]}"><span>${CAT[c][0]}</span></span>`;
  const empty = (t, s) => `<div class="empty"><b>${t}</b>${s}</div>`;
  // display: Korean only (drop "(原文)" leftovers)
  const ORIG_PAREN = /\s*[(（][^()（）]*[\u3040-\u30ff\u4e00-\u9fff][^()（）]*[)）]/g;
  const ko = (s) => String(s || "").replace(ORIG_PAREN, "").trim();
  const nm = (o) => ko(o.title_ko || o.title);
  function dropSlide(sl) {
    const all = $$("#pickList .bslide"); if (all.length <= 1) { dropImg(sl.querySelector("img")); return; }
    const i = all.indexOf(sl); sl.remove(); const dots = $$("#bdots button"); if (dots[i]) dots[i].remove();
    $$("#bdots button").forEach((d, k) => (d.dataset.b = k)); showSlide(0);
  }
  function dropImg(t) { if (!t) return; t.parentElement && t.parentElement.classList.remove("has-img"); t.remove(); }
  document.addEventListener("error", (e) => {
    const t = e.target;
    if (t.tagName !== "IMG" || !t.hasAttribute("data-fb")) return;
    const sl = t.closest(".bslide"); if (sl && !t.dataset.alt) { dropSlide(sl); return; }
    if (t.dataset.alt) { const [a, ...rest] = t.dataset.alt.split(" "); if (rest.length) t.dataset.alt = rest.join(" "); else t.removeAttribute("data-alt"); t.src = a; return; }
    dropImg(t);
  }, true);
  document.addEventListener("load", (e) => {
    const t = e.target;
    if (t.tagName === "IMG" && t.hasAttribute("data-fb") && t.naturalWidth < (+t.dataset.min || 0)) { const sl = t.closest(".bslide"); sl ? dropSlide(sl) : dropImg(t); }
  }, true);
  const seg = (id, opts, cur) => `<div class="segs" data-seg="${id}">${opts.map(([k, l]) => `<button data-v="${k}" aria-pressed="${k === cur}">${l}</button>`).join("")}</div>`;
  const chips = (id, opts, cur) => `<div class="chips" data-chip="${id}">${opts.map(([k, l]) => `<button data-v="${esc(k)}" aria-pressed="${k === cur}">${esc(l)}</button>`).join("")}</div>`;

  // ---------- cards ----------
  let GAME_IMG = {}, GAME_ICON = {};
  // drop a leading "[game]" tag from titles: the game name is shown next to the image instead
  const normT = (t) => String(t || "").replace(/[\s:·・!！\-]/g, "").toLowerCase();
  function cleanTitle(x) {
    const t = x.title || "", m = t.match(/^\s*[\[【]([^\]】]{1,30})[\]】]\s*/);
    if (!m) return t;
    const a = normT(m[1]), g = normT(x.game);
    const isGame = (g && (a.includes(g) || g.includes(a))) || (a.length > 1 && Object.keys(GAME_IMG).some((k) => { const n = normT(k); return n.length > 1 && (a === n || a.includes(n)); }));
    return isGame && t.length > m[0].length + 4 ? t.slice(m[0].length) : t;
  }
  let IMG_N = {};  // images reused by many posts are banners, not content
  const thumbOf = (x) => (x.image && !(IMG_N[x.image] >= 3 && !x.shop) ? x.image : "") || GAME_IMG[x.game] || x.image || "";
  function card(x, i = 0) {
    const c = catOf(x), im = thumbOf(x), more = (x.also || []).length, sum = x.summary || "";
    const label = x.game && !/^\[/.test(x.game) ? x.game : CAT[c][0];
    return `<button class="nc2 rise${ME.read.has(x.id) ? " read" : ""}${isNew(x) ? " fresh" : ""}" data-id="${esc(x.id)}" style="animation-delay:${Math.min(i, 10) * 0.03}s">
      <h3>${esc(cleanTitle(x))}</h3>
      <div class="nc2-l"><div class="nc2-th${im ? " has-img" : ""}" style="background:${GR[c]}"><span class="mono">${mono(x)}</span>${img(im, 110)}<span class="nc2-g ${CAT[c][1]}">${esc(label)}</span></div></div>
      <div class="nc2-r"><div class="nc-meta">${x.official ? '<span class="nc-off">공식</span>' : `<span class="nc2-c">${CAT[c][0]}</span>`}<span>${esc(x.src)}</span><span>·</span><span>${ago(x.published)}</span>${x.importance >= 3 ? '<span class="nc-hot">중요</span>' : ""}</div>
      ${sum ? `<p>${esc(sum)}</p>` : ""}${more ? `<span class="nc-also">외 ${more}곳 보도</span>` : ""}</div></button>`;
  }
  // goods: what it is (type), whose it is (IP), and where it stands (status) at a glance
  const G_TYPE = [["kuji", "제일복권", /一番くじ|くじ|제일복권|이치방쿠지/i], ["prize", "프라이즈", /プライズ|프라이즈|クレーンゲーム/i],
    ["popup", "팝업·카페", /ポップアップ|팝업|カフェ|카페|ストア|스토어|ショップ|pop ?up/i], ["collab", "콜라보", /コラボ|콜라보|联动|聯動|联名|collab/i],
    ["fig", "피규어", /フィギュア|피규어|スケール|스케일|ねんどろいど|넨도로이드|figma|POP UP PARADE|アクスタ/i]];
  const gType = (x) => { const t = (x.title_orig || "") + " " + x.title; const m = G_TYPE.find(([, , r]) => r.test(t)); return m ? m : ["etc", "굿즈"]; };
  const G_STAT = [[/予約開始|予約受付|受注|예약 ?(개시|접수|시작)|수주|预售|预约/i, "예약 중"], [/発売決定|발매 ?결정|商品化|상품화|立体化|입체화/i, "발매 결정"],
    [/発売|발매|販売開始|판매 ?(개시|시작)|出荷|출하/i, "발매"], [/開催|개최|オープン|오픈/i, "진행"]];
  const gStat = (x) => { const t = (x.title_orig || "") + " " + x.title; const m = G_STAT.find(([r]) => r.test(t)); return m ? m[1] : ""; };
  const gTitle = (t) => (t || "").replace(/【[^】]*】/g, " ").replace(/\[[^\]]*(예약|발매|출하|공개|추가)[^\]]*\]/g, " ").replace(/\s{2,}/g, " ").trim();
  // price in the shop's currency + rough won amount
  const CUR = { KRW: "₩", JPY: "¥", USD: "$", CNY: "¥" };
  function gPrice(x) {
    if (!x.price) return "";
    const n = Number(x.price), cur = x.cur || "JPY", sym = CUR[cur] || "";
    const main = `${sym}${n.toLocaleString()}${cur === "CNY" ? " 위안" : ""}${x.price_from ? "~" : ""}`;
    const fx = (FEED.fx || {})[cur];
    const won = cur !== "KRW" && fx ? Math.round(n * fx) : 0;
    const wonTxt = won ? (won >= 10000 ? `약 ${(won / 10000).toFixed(won >= 100000 ? 0 : 1)}만원` : `약 ${Math.round(won / 100) * 100}원`) : "";
    return `<div class="g-price"><b>${main}</b>${wonTxt ? `<small>${wonTxt}</small>` : ""}</div>`;
  }
  function gcard(x, i = 0) {
    const c = catOf(x);
    const [, tl] = gType(x);
    const st = x.status || gStat(x);
    const ip = x.game || "";
    const d = x.event_date ? `${x.event_label || "발매"} ${x.event_date.slice(5).replace("-", ".")}` : "";
    return `<button class="gcard rise" data-id="${esc(x.id)}" style="animation-delay:${Math.min(i, 10) * 0.03}s">
      <div class="gimg${x.image ? " has-img" : ""}" style="background:${GR[c] || GR.gds}"><span class="mono">${mono(x)}</span>${img(x.image, 240)}
        <span class="g-type">${esc(tl)}</span>${st ? `<span class="g-st">${esc(st)}</span>` : ""}</div>
      ${ip ? `<span class="g-ip">${esc(ip)}</span>` : ""}<h3>${esc(gTitle(x.title))}</h3>
      ${gPrice(x)}${d ? `<div class="g-date">${esc(d)}</div>` : ""}
      <div class="meta">${ico(x.domain)}${esc(x.src)}</div></button>`;
  }
  function mini(x) {
    const c = catOf(x);
    return `<button class="mini" data-id="${esc(x.id)}"><span class="cv${thumbOf(x) ? " has-img" : ""}" style="background:${GR[c]}"><span class="mono">${mono(x)}</span>${img(thumbOf(x), 80)}</span>
      <span><b>${esc(cleanTitle(x))}</b><small>${esc(RGN[x.region] || x.region)} · ${esc(x.src)} · ${ago(x.published)}</small></span></button>`;
  }
  function vcard(v, i) {
    return `<button class="vf rise" data-v="${i}"><div class="vthumb has-img" style="background:${GR.upd}">${img(v.thumb, 0, v.thumb_fb || "")}<span class="play"><svg><use href="#i-play"/></svg></span></div>
      <b>${esc(v.title)}</b><small>${esc(v.ch)} · ${ago(v.published)}</small></button>`;
  }
  const list = (arr, fn = card, n = 60) => arr.length ? `<div class="list">${arr.slice(0, n * PAGE_N).map(fn).join("")}</div>` : empty("아직 소식이 없어요", "다음 수집 때 채워집니다");

  // ---------- page renderers ----------
  const PAGES = {};

  const RANKSRC = new Set(["TapTap", "bilibili"]);
  function storyRow(games) {
    return `<div class="stories">${games.map((g) => `<button class="story${g.unread ? " unread" : ""}" data-game="${esc(g.name)}"><span class="ring"><span class="av has-img">${img(g.icon || g.image, 60)}<span class="mono">${esc(g.name[0])}</span></span></span>${g.unread ? `<i>${g.unread > 9 ? "9+" : g.unread}</i>` : ""}<small>${esc(g.name)}</small></button>`).join("")}
      <button class="story add" data-goch-game><span class="ring"><span class="av">＋</span></span><small>게임 추가</small></button></div>`;
  }
  // home = everything that came in today, sorted into sections so the day can be read top to bottom
  PAGES.home = () => {
    const it = FEED.items, d = kstNow(), today = kstDate(), tmr = kstDate(new Date(Date.now() + 864e5));
    const wd = ["일", "월", "화", "수", "목", "금", "토"][d.getUTCDay()];
    const mid = new Date(today + "T00:00:00+09:00").getTime();
    let since = mid, label = "오늘";
    const pool = (t) => it.filter((x) => new Date(x.published).getTime() >= t && !RANKSRC.has(x.src));
    let day = pool(since);
    if (day.length < 15) { since = Date.now() - 24 * 3600e3; day = pool(since); label = "최근 24시간"; }
    const used = new Set(), take = (arr, n) => { const out = arr.filter((x) => !used.has(x.id)).slice(0, n); out.forEach((x) => used.add(x.id)); return out; };
    const byImp = (a, b) => (b.importance || 0) - (a.importance || 0) || (b.published > a.published ? 1 : -1);
    const isAniM = (x) => !isGame(x) && !x.goods && !x.collab && (x.cat === "ani" || ANIME_SRC.has(x.src) || RX.anime.test(x.title) || RX.manga.test(x.title));
    // 1) headline picks: important first, one per game
    const seenG = new Set();
    const picks = day.filter((x) => x.image && !x.goods && !isAniM(x)).sort(byImp)
      .filter((x) => { const k = x.game || x.id; if (seenG.has(k)) return false; seenG.add(k); return true; }).slice(0, 5);
    picks.forEach((x) => used.add(x.id));
    const ban = picks.map((x, i) => { const c = catOf(x); return `<button class="bslide${i ? "" : " on"}" data-id="${esc(x.id)}" style="background:${GR[c]}"><span class="mono">${mono(x)}</span>${img(x.image, 360)}<span class="bshade"></span>${ribbon(c)}<span class="btxt"><span class="meta">${esc(x.game || RGN[x.region] || "")} · ${esc(x.src)} · ${ago(x.published)}</span><h3>${esc(cleanTitle(x))}</h3></span></button>`; }).join("");
    const hot = take(day.filter((x) => x.importance >= 3 && !isAniM(x)).sort(byImp), 4);
    // 2) schedule: today and tomorrow, then the next few days
    const sk = new Set();  // one entry per game + date + kind (several outlets report the same date)
    const sched = it.filter((x) => x.event_date && x.event_date >= today && !x.goods && x.game && !/^\[/.test(x.game) && isGame(x)).sort((a, b) => a.event_date.localeCompare(b.event_date) || (b.importance || 0) - (a.importance || 0))
      .filter((x) => { const k = x.game + x.event_date; if (sk.has(k)) return false; sk.add(k); return true; });
    const soon = sched.filter((x) => x.event_date <= tmr), later = sched.filter((x) => x.event_date > tmr).slice(0, 8);
    // 3) the rest of the day, by kind
    const updAll = day.filter(isUpd).filter((x) => !used.has(x.id));
    const updG = {}; updAll.forEach((x) => { (updG[x.game] = updG[x.game] || []).push(x); });
    const updGames = Object.entries(updG).sort((a, b) => b[1].length - a[1].length);
    updAll.forEach((x) => used.add(x.id));
    const newg = take(day.filter((x) => x.cat === "new" && isGame(x)), 4);
    const iss = take(day.filter((x) => x.cat === "iss"), 3);
    const evc = take(day.filter((x) => (x.collab || x.cat === "evt" || (x.cat === "off" && evKey(x))) && !x.goods), 4);
    const offG = (x) => x.goods && x.src !== "아미아미";  // AmiAmi lists hundreds of items a day: count shop and news goods only
    const gds = day.filter((x) => offG(x) && x.image && !used.has(x.id)).slice(0, 4);
    const other = take(day.filter((x) => isGame(x)).sort(byImp), 6);
    const am = take(day.filter(isAniM), 3);
    const otherN = day.filter((x) => isGame(x) && !used.has(x.id)).length;
    // my games
    const idx = gameIndex(), fol = idx.filter((g) => ME.follow.has(g.name));
    const storyGames = (fol.length ? fol : idx.slice(0, 8)).map((g) => ({ ...g, unread: gameItems(g.name).filter(isNew).length }));
    const myFeed = fol.length ? day.filter((x) => ME.follow.has(x.game) && !x.goods).slice(0, 6) : [];
    const upAt = FEED.updated_at ? new Date(FEED.updated_at) : null;
    const H = (t, n, go, more = "더 보기") => `<div class="sub-h"><b>${t}</b>${n ? `<small>${n}건</small>` : ""}${go ? `<button data-goch="${go}">${more} →</button>` : ""}</div>`;
    const dcard = (x) => { const k = kindOf(x), diff = Math.round((new Date(x.event_date + "T00:00:00+09:00") - new Date(today + "T00:00:00+09:00")) / 864e5); return `<button class="dcard" data-id="${esc(x.id)}"><span class="dc-d"><b>${+x.event_date.slice(5, 7)}.${+x.event_date.slice(8, 10)}</b><em>${diff === 0 ? "오늘" : diff === 1 ? "내일" : "D-" + diff}</em></span><span class="ev2-k ${k[1]}">${k[0]}</span><b class="dc-g">${esc(x.game || cleanTitle(x))}</b></button>`; };
    const chip = (n, l, attr) => `<button ${attr}><b>${n}</b><small>${l}</small></button>`;
    const gdsN = day.filter(offG).length;
    return `<div class="td-hero rise"><div class="td-top"><b>${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일 (${wd})</b><small>${label} 소식 ${day.length}건${upAt ? ` · ${String(upAt.getHours()).padStart(2, "0")}:${String(upAt.getMinutes()).padStart(2, "0")} 수집` : ""}</small></div>
        <div class="td-chips">${chip(day.filter((x) => x.importance >= 3).length, "중요", 'id="bellBtn2"')}${chip(updAll.length + picks.filter(isUpd).length, "업데이트", 'data-goch="update"')}${chip(soon.length, "오늘·내일 일정", 'data-sheet="calendar"')}${chip(gdsN, "굿즈", 'data-goch="goods"')}</div>
        ${it.some(isNew) ? `<button class="h-read" id="readAll">새 소식 모두 읽음</button>` : ""}</div>
      ${ban ? `<div class="banner rise" id="banner"><div class="bslides" id="pickList">${ban}</div><div class="bdots" id="bdots">${picks.map((_, i) => `<button class="${i ? "" : " on"}" data-b="${i}" aria-label="${i + 1}번"></button>`).join("")}</div></div>` : ""}
      <div class="sub-h"><b>${fol.length ? "내 게임" : "많이 언급된 게임"}</b><small>${fol.length ? "새 글 수 표시" : "게임 화면에서 ★ 누르면 여기 고정"}</small></div>
      ${storyRow(storyGames)}
      ${myFeed.length ? H("내 게임 소식", myFeed.length) + `<div class="u-list">${myFeed.map(updRow).join("")}</div>` : ""}
      ${hot.length ? H("중요 소식", hot.length) + `<div class="nlist">${hot.map(card).join("")}</div>` : ""}
      ${soon.length || later.length ? H("일정", soon.length ? `오늘·내일 ${soon.length}` : "", "new", "전체 일정") + `<div class="dcards">${soon.concat(later).slice(0, 12).map(dcard).join("")}</div>` : ""}
      ${updGames.length ? H("업데이트 · 공식 공지", updAll.length, "update") + updGames.slice(0, 5).map(([g, a]) => `<div class="td-g"><button class="td-gh" data-game="${esc(g)}"><b>${esc(g)}</b><small>${a.length}건</small></button><div class="u-list">${a.slice(0, 2).map(updRow).join("")}</div></div>`).join("") + (updGames.length > 5 ? `<button class="td-more" data-goch="update">다른 게임 ${updGames.length - 5}개 업데이트 보기 →</button>` : "") : ""}
      ${newg.length ? H("신작 소식", newg.length, "new") + `<div class="nlist">${newg.map(card).join("")}</div>` : ""}
      ${iss.length ? H("이슈", iss.length) + `<div class="nlist">${iss.map(card).join("")}</div>` : ""}
      ${evc.length ? H("콜라보 · 행사", evc.length, "collab") + `<div class="nlist">${evc.map(card).join("")}</div>` : ""}
      ${gds.length ? H("새 굿즈", gdsN, "goods") + `<div class="ggrid">${gds.map(gcard).join("")}</div>` : ""}
      ${other.length ? H("그 밖의 게임 소식", otherN + other.length, "game") + `<div class="nlist">${other.map(card).join("")}</div>` : ""}
      ${am.length ? H("애니 · 만화", "", "anime") + `<div class="nlist">${am.map(card).join("")}</div>` : ""}
      ${!day.length ? `<div class="empty">${label} 들어온 소식이 아직 없습니다</div>` : ""}`;
  };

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
    // entertainment media about a real game: only real game news (patch, launch), not its collabs, cafes, stage shows or snacks
    if (g) return NONGAME_SRC.has(x.src) && (MANGA_EV.test(t) || !GAME_EV.test(t) || /コラボ|콜라보|×|POP ?-?UP|팝업|ポップアップ|カフェ|카페|스탬프 랠리|スタンプラリー/i.test(t));
    if (NONGAME_SRC.has(x.src)) return true;
    return MANGA_EV.test(t) || (!GAME_EV.test(t) && NONGAME_EV.test(t));
  };
  const isGame = (x) => !x.goods && !nonGame(x) && !(/^루리웹/.test(x.src) && !x.game && !/^\s*\[/.test(x.title)) && !ANIME_SRC.has(x.src) && x.src !== "MoguLive" && x.src !== "TapTap" && x.src !== "bilibili" && !(x.cat === "ani" && !x.game) && !ANIME_IPS.has(x.game);
  PAGES.game = () => {
    let arr = FEED.items.filter(isGame);
    const counts = {};
    arr.forEach((x) => { if (x.game && !/^\[/.test(x.game)) counts[x.game] = (counts[x.game] || 0) + 1; });
    const top = Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 14);
    if (ST.gameRg !== "all") arr = arr.filter((x) => x.region === ST.gameRg);
    if (ST.gameName) arr = arr.filter((x) => x.game === ST.gameName);
    if (ST.gameView === "bygame") {
      const games = gameIndex();
      return `<div class="ph"><h2>GAME<small>게임별 주요 소식</small></h2><span class="count">${games.length}개</span></div>${seg("gameView", [["news", "전체 소식"], ["bygame", "게임별"]], ST.gameView)}
        <div class="gtiles">${games.map((g) => `<button class="gtile" data-game="${esc(g.name)}">${ME.follow.has(g.name) ? '<span class="fstar">★</span>' : ""}<span class="gt-bg has-img">${img(g.image, 120)}</span><span class="gt-in"><b>${esc(g.name)}</b><small>소식 ${g.n}${g.upd ? ` · 업데이트 ${g.upd}` : ""}</small><em>${esc(g.latest)}</em></span>${g.hot ? '<span class="hot">!</span>' : ""}</button>`).join("")}</div>`;
    }
    return `<div class="ph"><h2>GAME<small>서브컬쳐 게임 소식</small></h2><span class="count">${arr.length}건</span></div>
      ${seg("gameView", [["news", "전체 소식"], ["bygame", "게임별"]], ST.gameView)}
      ${chips("gameRg", [["all", "모든 지역"], ["KR", "한국"], ["CN", "중국"], ["JP", "일본"], ["GL", "글로벌"]], ST.gameRg)}
      ${top.length ? chips("gameName", [["", "모든 게임"], ...top.map(([g, n]) => [g, `${ME.follow.has(g) ? "★ " : ""}${g} ${n}`])], ST.gameName) : ""}
      ${list(arr, card, 80)}`;
  };

  const UPD_RX = /アップデート|大型更新|版本更新|新版本|前瞻|[Vv]er\.?\s?\d|バージョン\s?\d|업데이트|패치 ?노트|신규 캐릭터|新キャラ|実装|픽업|ピックアップ|생방송|生放送|特别节目|新章|周年|주년|새 시즌|update|卡池/i;
  const GUIDE_DOM = /(^|\.)(appmedia\.jp|game8\.jp|gamewith\.jp|altema\.jp|kamigame\.jp|gamerch\.com|wikiwiki\.jp)$/;
  const GUIDE_T = /予想|予測|まとめ|攻略|いつ[開実始]|されるか|される[？?]|육성 요소|우선도|공략|예상/;
  const isUpd = (x) => x.cat !== "gds" && !x.goods && !GOODS_T.test((x.title_orig || "") + x.title) && (x.official || (isGame(x) && !GUIDE_DOM.test(x.domain || "") && !GUIDE_T.test((x.title_orig || "") + x.title) && x.game && !/^\[/.test(x.game) && x.upd === true));
  function updRow(x) {
    return `<button class="u-row${ME.read.has(x.id) ? " read" : ""}${isNew(x) ? " fresh" : ""}" data-id="${esc(x.id)}"><b class="u-tt">${x.official ? '<i class="u-off">공식</i>' : ""}${esc(cleanTitle(x))}</b><span class="u-l"><span class="u-th has-img">${img(thumbOf(x), 110)}${x.game && !/^\[/.test(x.game) ? `<span class="u-gn">${esc(x.game)}</span>` : ""}</span></span><span class="u-tx">${x.summary ? `<small>${esc(x.summary)}</small>` : ""}<em>${esc(RGN[x.region] || x.region)} · ${esc(x.src)} · ${ago(x.published)}</em></span>${x.importance >= 3 ? '<span class="hot">!</span>' : ""}</button>`;
  }
  PAGES.update = () => {
    const all = FEED.items.filter(isUpd);
    const byG = {};
    all.forEach((x) => (byG[x.game] = byG[x.game] || []).push(x));
    Object.values(byG).forEach((a) => a.sort((p, q) => (q.official ? 1 : 0) - (p.official ? 1 : 0) || (q.published > p.published ? 1 : -1)));
    const games = Object.entries(byG).sort((a, b) => (b[1][0].published > a[1][0].published ? 1 : -1));
    const head = `<div class="ph"><h2>UPDATE<small>공식 공지 우선 · 게임별 업데이트 · 생방송</small></h2><span class="count">${all.length}건</span></div>
      ${seg("updView", [["game", "게임별"], ["latest", "최신순"]], ST.updView)}`;
    if (!all.length) return head + empty("업데이트 소식이 아직 없어요", "다음 수집 때 채워집니다");
    if (ST.updView === "latest") {
      const arr = ST.updGame ? byG[ST.updGame] || [] : all;
      return head + chips("updGame", [["", "전체"], ...games.map(([g, a]) => [g, `${g} ${a.length}`])], ST.updGame) + `<div class="u-list">${arr.slice(0, 80 * PAGE_N).map(updRow).join("")}</div>`;
    }
    return head + games.map(([g, a]) => {
      const cover = GAME_ICON[g] || (a.find((x) => x.image) || {}).image;
      return `<section class="u-game"><button class="u-gh" data-game="${esc(g)}"><span class="u-gi has-img">${img(cover, 60)}</span><b>${esc(g)}</b><small>${a.length}건 · ${ago(a[0].published)}</small><span class="u-more">전체 →</span></button>
        <div class="u-list">${a.slice(0, 3).map(updRow).join("")}</div></section>`;
    }).join("");
  };
  // video channel short names -> the game they belong to (exact; "명일방주" channel is not Endfield)
  const CH_GAME = { "니케": "승리의 여신: 니케", "FGO": "페이트 그랜드 오더", "레조넌스": "레조넌스 솔스티스", "소녀전선2": "소녀전선2: 망명", "엔드필드": "명일방주: 엔드필드",
    "트릭컬": "트릭컬 리바이브", "퍼니싱": "퍼니싱: 그레이 레이븐", "프로세카": "프로젝트 세카이" };
  const baseCh = (n) => { const b = String(n || "").replace(/\s*\(.*?\)\s*/g, "").trim(); return CH_GAME[b] || b; };
  function gameItems(name) { return FEED.items.filter((x) => x.game === name); }
  function gameIndex() {
    const m = {};
    for (const x of FEED.items) {
      if (!x.game || ANIME_IPS.has(x.game) || /^\[/.test(x.game)) continue;
      const g = (m[x.game] = m[x.game] || { name: x.game, n: 0, upd: 0, hot: 0, image: "", latest: "", t: "" });
      g.n++; if (isUpd(x)) g.upd++; if (x.importance >= 3) g.hot++;
      if (!g.image && x.image && !x.goods && !(IMG_N[x.image] >= 3) && !/매출|순위|랭킹|차트|통계|공지|점검|セルラン|ランキング|売上|排行|流水|ranking|chart/i.test(x.title)) g.image = x.image;
      if (x.published > g.t && !x.goods) { g.t = x.published; g.latest = x.title; }
    }
    // key art: official lounge / store art first, then the game's own PV (exact channel only: Endfield is not Arknights), then a news image
    Object.values(m).forEach((g) => {
      const c = (FEED.covers || {})[g.name];
      const v = FEED.videos.find((v) => baseCh(v.ch) === baseCh(g.name) && v.thumb);
      g.image = (c && c.image) || (v && v.thumb) || g.image;
      g.icon = ((FEED.icons || {})[g.name] || {}).image || g.image;  // official App Store icon
    });
    GAME_IMG = {}; GAME_ICON = {}; Object.values(m).forEach((g) => { if (g.image) GAME_IMG[g.name] = g.image; if (g.icon) GAME_ICON[g.name] = g.icon; });
    return Object.values(m).sort((a, b) => (ME.follow.has(b.name) - ME.follow.has(a.name)) || b.upd * 2 + b.n - (a.upd * 2 + a.n));
  }
  function gameVideos(name) {
    const b = baseCh(name);
    return FEED.videos.map((v, i) => [v, i]).filter(([v]) => { const c = baseCh(v.ch); return c && c === b; });
  }
  let CUR_GAME = "";
  function paintFollow() { const b = $("#followBtn"); if (!b) return; const on = ME.follow.has(CUR_GAME); b.classList.toggle("on", on); b.innerHTML = on ? "★ 팔로잉" : "☆ 팔로우"; }
  function toggleFollow(name) { ME.follow.has(name) ? ME.follow.delete(name) : ME.follow.add(name); saveFollow(); paintFollow(); toast(ME.follow.has(name) ? `${name}: 홈 '내 게임'에 고정했어요` : `${name}: 팔로우 해제`); renderPage("home"); renderPage("game"); }
  function openGame(name) {
    const arr = gameItems(name), today = kstDate();
    const upd = arr.filter(isUpd);
    upd.sort((a, b) => (b.importance || 0) - (a.importance || 0) || (b.published > a.published ? 1 : -1));
    const ev = arr.filter((x) => x.event_date && x.event_date >= today).sort((a, b) => a.event_date.localeCompare(b.event_date));
    const vids = gameVideos(name).slice(0, 4);
    const gc = arr.filter((x) => x.goods || x.collab);
    const cover = GAME_IMG[name] || (arr.find((x) => x.image && !x.goods) || {}).image;
    $("#gameTitle").textContent = name; CUR_GAME = name; paintFollow();
    $("#gameBody").innerHTML = `${cover ? `<div class="g-cover has-img">${img(cover, 200)}<span class="g-name">${esc(name)}</span></div>` : ""}
      ${ev.length ? `<div class="sub-h"><b>다가오는 일정</b></div><div class="ev2-wrap">${ev.map((x) => dayHead(x.event_date, today) + `<div class="ev2-list">${tlRow(x)}</div>`).join("")}</div>` : ""}
      <div class="sub-h"><b>주요 업데이트</b><small>${upd.length}건</small></div>${upd.length ? `<div class="list">${upd.slice(0, 15).map(card).join("")}</div>` : empty("업데이트 소식이 아직 없어요", "")}
      ${vids.length ? `<div class="sub-h"><b>공식 영상</b></div><div class="vfeed">${vids.map(([v, i]) => vcard(v, i)).join("")}</div>` : ""}
      ${gc.length ? `<div class="sub-h"><b>굿즈 · 콜라보</b></div><div class="ggrid">${gc.slice(0, 6).map(gcard).join("")}</div>` : ""}
      <div class="sub-h"><b>전체 소식</b><small>${arr.length}건</small></div>${list(arr, card, 40)}`;
    closeMenu(); $$(".sheetpage.on").forEach((s) => s.classList.remove("on"));
    $("#sp-game").classList.add("on"); $("#sp-game .sp-body").scrollTop = 0;
  }
  function kindOf(x) { if (x.cat === "off") return ["행사", "k-off"]; const l = (x.event_label || "") + " " + x.title; return /출시|정식|launch/i.test(l) ? ["출시", "k-launch"] : /테스트|CBT|베타/i.test(l) || x.cbt ? ["테스트", "k-test"] : /사전|예약/.test(l) ? ["사전등록", "k-pre"] : /업데이트/.test(l) ? ["업데이트", "k-upd"] : ["일정", "k-etc"]; }
  const WD = ["일", "월", "화", "수", "목", "금", "토"];
  function dayLabel(d, today) { const t = new Date(d + "T00:00:00+09:00"); const diff = Math.round((t - new Date(today + "T00:00:00+09:00")) / 864e5); return `${d.slice(5).replace("-", ".")} (${WD[new Date(d + "T12:00:00Z").getUTCDay()]})<small>${diff === 0 ? "오늘" : diff > 0 ? `D-${diff}` : ""}</small>`; }
  function tlRowOld(x) { const c = catOf(x), k = kindOf(x); return `<button class="tl-item" data-id="${esc(x.id)}"><span class="ti${x.image ? " has-img" : ""}" style="background:${GR[c]}"><span class="mono">${mono(x)}</span>${img(x.image, 100)}</span><span><b><span class="tl-kind ${k[1]}">${k[0]}</span>${esc(x.game || x.title)}</b><small>${esc(x.game ? x.title : x.summary || "")}</small><small>${esc(RGN[x.region] || x.region)} · ${esc(x.src)}</small></span></button>`; }
  function tlRow(x) {
    const k = kindOf(x), im = thumbOf(x);
    const what = x.game ? x.title.replace(/^\[[^\]]*\]\s*/, "") : (x.summary || "");
    return `<button class="ev2" data-id="${esc(x.id)}"><span class="ev2-k ${k[1]}">${k[0]}</span><span class="ev2-tx"><b>${esc(x.game || x.title)}</b>${what && what !== x.game ? `<small>${esc(what)}</small>` : ""}<em>${esc(RGN[x.region] || x.region)} · ${esc(x.src)}</em></span><span class="ev2-th${im ? " has-img" : ""}">${img(im, 60)}</span></button>`;
  }
  function dayHead(d, today) {
    const t = new Date(d + "T00:00:00+09:00"), diff = Math.round((t - new Date(today + "T00:00:00+09:00")) / 864e5);
    const dd = diff === 0 ? "오늘" : diff === 1 ? "내일" : diff > 0 ? `D-${diff}` : `${-diff}일 전`;
    return `<div class="ev2-day${diff === 0 ? " today" : ""}${diff < 0 ? " past" : ""}"><b>${+d.slice(5, 7)}월 ${+d.slice(8, 10)}일</b><span>${WD[new Date(d + "T12:00:00Z").getUTCDay()]}요일</span><em>${dd}</em></div>`;
  }
  const TAG_KO = { "二次元": "2차원", "美少女": "미소녀", "乙女": "여성향", "偶像": "아이돌", "国漫": "중국 애니", "漫改": "만화 원작", "卡牌": "카드", "养成": "육성",
    "开放世界": "오픈월드", "动作": "액션", "角色扮演": "RPG", "射击": "슈팅", "策略": "전략", "冒险": "어드벤처", "少前": "소녀전선", "模拟经营": "경영", "侦探": "탐정",
    "像素": "도트", "日系": "일본풍", "动漫": "애니", "回合制": "턴제", "战棋": "전략 시뮬", "放置": "방치형", "休闲": "캐주얼", "解谜": "퍼즐", "音乐": "리듬", "恋爱": "연애",
    "大世界": "오픈월드", "精灵养成": "펫 육성", "冒险策略": "어드벤처 전략", "集换式卡牌": "TCG", "多人对战": "PvP", "3D": "3D", "2D": "2D", "高画质": "고화질",
    "格斗": "격투", "竞技": "대전", "TPS": "TPS", "ARPG": "ARPG", "科幻": "SF", "幻想": "판타지", "女性向": "여성향", "治愈": "힐링", "剧情": "스토리" };
  const tko = (t) => TAG_KO[t] || t;
  function chinaRow(g, i, kind) {
    return `<a class="rk-row" href="${esc(g.url)}" target="_blank" rel="noopener"><span class="no">${g.rank || i + 1}</span><span class="cv sq has-img">${img(g.icon || g.image, 60)}</span>
      <span><b>${esc(g.title_ko || g.title)}</b><small>${esc(g.title_ko ? g.title : "")}${g.dev ? " · " + esc(g.dev) : ""}</small><span class="tagz">${(g.tags || []).slice(0, 4).map((t) => `<i>${esc(tko(t))}</i>`).join("")}</span>${g.reserve ? `<span class="hl">예약 ${Number(g.reserve).toLocaleString("ko-KR")}명</span>` : `<span class="hl">${kind}</span>`}</span></a>`;
  }
  PAGES.new = () => {
    const today = kstDate();
    // only genuinely new games: announcements / tests / pre-registration / launch dates (no anime, DLC, anniversaries, ranking rows)
    const NEWG = /신작|新作|新游|발표|発表|공개|首曝|사전 ?등록|사전 ?예약|事前登録|预约|CBT|OBT|베타|테스트|βテスト|测试|출시|발매|配信|上线|定档|announce|reveal|beta|pre-?regist/i;
    const NOTG = /애니메이션|アニメ|성우|단편 영화|DLC|주년|周年|anniversary|에디션|Edition|TOP ?\d+|랭킹|순위|체험판|업데이트|시즌 ?\d|버전|Ver\.|드라마|영화|만화|코믹/i;
    const items = FEED.items.filter((x) => (catOf(x) === "new" || x.cbt) && !/^\[(TapTap|빌리빌리) 예약|^\[중국 업데이트|\d+기[,\s]/.test(x.title) && !["Anime Corner", "Crunchyroll", "アニメ!アニメ!"].includes(x.src)
      && !(x.game && ANIME_IPS.has(x.game)) && (x.cbt || /^\[중국 /.test(x.title) || (NEWG.test(x.title) && !NOTG.test(x.title))));
    let body = "";
    if (ST.newSeg === "plan") {
      const ids = new Set(items.map((x) => x.id));
      const h = bigTimeline(allEvents().filter((e) => e.date >= today && e.id && ids.has(e.id)), today);
      body = h ? h : empty("다가오는 일정이 없어요", "출시·테스트 날짜가 잡히면 여기에 쌓입니다");
    } else if (ST.newSeg === "news") {
      const rest = items.filter((x) => !(x.event_date && x.event_date >= today));
      let h = "", last = "";
      for (const x of rest.slice(0, 60 * PAGE_N)) { const d = kstDate(new Date(x.published)); if (d !== last) { h += (last ? "</div>" : "") + dayHead(d, today) + '<div class="ev2-list">'; last = d; } h += tlRow(x); }
      if (h) h += "</div>";
      body = h ? `<div class="ev2-wrap">${h}</div>` : empty("신작 소식이 없어요", "");
    } else if (ST.newSeg === "list") {
      const up = FEED.upcoming || [];
      const row = (g) => `<button class="up-row" data-game="${esc(g.ko)}"><span class="up-ic">${img(g.icon, 0)}</span><span class="up-t"><b>${esc(g.ko)}</b><small>${esc([g.ko !== g.en ? g.en : "", g.dev].filter(Boolean).join(" · "))}</small></span><em>${g.date ? esc(g.date.slice(5).replace("-", ".")) : "미정"}</em></button>`;
      const main = up.filter((g) => !g.indie).sort((a, b) => (a.date || "9") .localeCompare(b.date || "9"));
      const indie = up.filter((g) => g.indie);
      body = up.length ? `<div class="sub-h"><b>출시 예정 서브컬처 게임</b><small>${main.length}개 · 자동 수집</small></div><div class="up-list">${main.map(row).join("")}</div>
        ${indie.length ? `<div class="sub-h"><b>인디 · 스팀 애니 태그 기대작</b><small>${indie.length}개</small></div><div class="up-list">${indie.map(row).join("")}</div>` : ""}`
        : empty("목록을 모으는 중이에요", "다음 수집 후 표시됩니다");
    } else {
      const bili = FEED.ranks.bili_reserve || [];
      const tap = FEED.charts || [];
      body = `<div class="sub-h"><b>빌리빌리 예약 순위</b><small>2차원 태그만</small></div><div class="rank">${bili.map((g, i) => chinaRow(g, i, "bilibili")).join("") || empty("데이터 없음", "")}</div>
        <div class="sub-h"><b>TapTap 예약 순위</b><small>2차원 태그만</small></div><div class="rank">${tap.map((g, i) => chinaRow(g, i, "TapTap")).join("") || empty("데이터 없음", "")}</div>`;
    }
    return `<div class="ph"><h2>NEW GAME<small>신작 · 테스트 · 사전등록</small></h2></div>${seg("newSeg", [["plan", "다가오는 일정"], ["news", "신작 소식"], ["list", "출시 예정"], ["rank", "중국 순위"]], ST.newSeg)}${body}`;
  };

  function slotRow(a) {
    return `<a class="slot" href="${esc(a.url)}" target="_blank" rel="noopener"><span class="tm">${esc(a.time || "")}</span><span class="cv has-img">${img(a.image, 60)}</span>
      <span><b>${esc(nm(a))}</b><small>${a.next_ep ? `${a.next_ep}화 · ` : ""}${esc(a.studio || "")}</small></span></a>`;
  }
  function acard(a) {
    const d = a.date || "", when = !d ? "미정" : d.length === 10 ? d.slice(5).replace("-", ".") : d.length === 7 ? `${d.slice(0, 4)}.${d.slice(5)}` : d;
    return `<button class="acard" data-info="new:${esc(a.key)}"><span class="acover has-img">${img(a.cover || a.image, 0)}<span class="when">${esc(when)}</span></span><b>${esc(nm(a))}</b><small>${esc([a.kind, a.studio].filter(Boolean).join(" · "))}</small></button>`;
  }
  PAGES.anime = () => {
    let body = "";
    if (ST.aniSeg === "week") {
      const dow = (kstNow().getUTCDay() + 6) % 7, sel = ST.wday == null ? dow : ST.wday;
      const names = ["월", "화", "수", "목", "금", "토", "일"];
      const slots = (FEED.ranks.anime_week || []).filter((a) => a.weekday === sel).sort((a, b) => a.time.localeCompare(b.time));
      body = `<div class="wk" data-wk>${names.map((n, i) => `<button data-v="${i}" class="${i === dow ? "today" : ""}" aria-pressed="${i === sel}">${n}</button>`).join("")}</div>
        ${slots.length ? `<div class="panelbox">${slots.map(slotRow).join("")}</div>` : empty("이 요일 방영작이 없어요", "")}<p class="updated">일본 방송 시간 기준 · 방영 중인 인기작</p>`;
    } else if (ST.aniSeg === "rank") {
      const r = FEED.ranks.anime_season || [];
      const sc = (a) => [a.score && a.score !== "-" ? `★ ${a.score}` : "", a.clips ? `보고싶어요 ${a.clips}` : ""].filter(Boolean).join(" · ");
      body = r.length ? `<button class="rk-hero" data-info="anime:0">${img(r[0].image, 0)}<span class="t"><em>1</em><b>${esc(nm(r[0]))}</b><small>${esc([r[0].studio, sc(r[0])].filter(Boolean).join(" · "))}</small></span></button>
        <div class="rank">${r.slice(1).map((a, i) => `<button class="rk-row" data-info="anime:${i + 1}"><span class="no">${a.rank}</span><span class="cv has-img">${img(a.image, 60)}</span><span><b>${esc(nm(a))}</b><small>${esc(a.title_ko ? a.title : "")}</small><small>${esc([a.studio, sc(a)].filter(Boolean).join(" · "))}</small></span></button>`).join("")}</div>
        <p class="updated">일본 Filmarks 화제작 순위 (일본 이용자 최근 관심도 기준)</p>` : empty("순위 데이터가 없어요", "");
    } else if (ST.aniSeg === "new") {
      const A = FEED.anime || [], today = kstDate();
      const tv = A.filter((a) => a.type === "anime" && a.date && a.date.length === 10 && a.date >= today).sort((p, q) => (p.date + (p.time || "")).localeCompare(q.date + (q.time || "")));
      const later = A.filter((a) => a.type === "anime" && (!a.date || a.date.length < 10)).sort((p, q) => (q.popularity || 0) - (p.popularity || 0)).slice(0, 18);
      let h = "", last = "";
      for (const a of tv) { if (a.date !== last) { h += `<div class="tl-day">${dayLabel(a.date, today)}</div>`; last = a.date; } h += `<a class="tl-item" href="${esc(a.url)}" target="_blank" rel="noopener"><span class="ti has-img" style="background:${GR.ani}"><span class="mono">${esc((nm(a)[0] || "A"))}</span>${img(a.cover || a.image, 80)}</span><span><b><span class="tl-kind k-launch">${esc(a.time || "방영")}</span>${esc(nm(a))}</b><small>${esc(a.title_ko ? a.title : "")}</small><small>${esc([a.kind, a.studio].filter(Boolean).join(" · "))}</small></span></a>`; }
      body = (h ? `<div class="sub-h"><b>일본 TV 첫 방영</b><small>しょぼいカレンダー</small></div><div class="tl">${h}</div>` : "") + (later.length ? `<div class="sub-h"><b>방영 예정 기대작</b></div><div class="agrid">${later.map(acard).join("")}</div>` : "") || empty("신작 정보가 없어요", "");
    } else {
      body = list(FEED.items.filter((x) => (ANIME_SRC.has(x.src) || (x.cat === "ani" && RX.anime.test((x.title_orig || "") + x.title))) && !RX.manga.test(x.title_orig || "") && !x.goods && !(x.game && !ANIME_IPS.has(x.game) && !/アニメ化|TVアニメ|애니메이션화|anime adaptation/i.test((x.title_orig || "") + x.title))), card, 60);
    }
    return `<div class="ph"><h2>ANIME<small>인기 순위 · 신작 · 소식</small></h2></div>${seg("aniSeg", [["rank", "인기 순위"], ["new", "신작"], ["news", "소식"]], ST.aniSeg)}${body}`;
  };

  function oriconRow(m) {
    return `<button class="rk-row" data-info="manga:${m.rank - 1}"><span class="no">${m.rank}</span><span class="cv has-img">${img(m.image, 60)}</span><span><b>${esc(nm(m))}</b><small>${esc(m.title_ko ? m.title : "")}</small><small>${esc([m.author, m.publisher].filter(Boolean).join(" · "))}</small>${m.sales ? `<span class="hl">주간 ${esc(m.sales)}</span>` : ""}</span></button>`;
  }
  PAGES.manga = () => {
    let body = "";
    if (ST.mangaSeg === "rank") {
      const r = FEED.ranks.manga_oricon || [];
      body = r.length ? `<button class="rk-hero manga" data-info="manga:0">${img(r[0].image, 0)}<span class="t"><em>1</em><b>${esc(nm(r[0]))}</b><small>${esc([r[0].author, r[0].publisher, r[0].sales ? "주간 " + r[0].sales : ""].filter(Boolean).join(" · "))}</small></span></button>
        <div class="rank">${r.slice(1).map(oriconRow).join("")}</div><p class="updated">오리콘 주간 만화 판매 순위 (일본 종이 단행본, 특장판은 통상판에 합산) · ${esc(r[0].period || "")}</p>` : empty("순위 데이터가 없어요", "");
    } else if (ST.mangaSeg === "new") {
      const m = (FEED.anime || []).filter((a) => a.type === "manga").sort((p, q) => (q.popularity || 0) - (p.popularity || 0)).slice(0, 30);
      body = m.length ? `<div class="agrid">${m.map(acard).join("")}</div><p class="updated">최근 연재 시작한 일본 만화 (AniList 인기순)</p>` : empty("신작 만화 정보가 없어요", "");
    } else {
      body = list(FEED.items.filter((x) => RX.manga.test((x.title_orig || "") + " " + x.title) && !x.goods), card, 60);
    }
    return `<div class="ph"><h2>MANGA<small>판매 순위 · 신작 · 소식</small></h2></div>${seg("mangaSeg", [["rank", "판매 순위"], ["new", "신작 연재"], ["news", "소식"]], ST.mangaSeg)}${body}`;
  };

  const G_SEG = [["all", "전체"], ["res", "예약 중"], ["kr", "국내 판매"], ["game", "게임"], ["fig", "피규어"], ["kuji", "제일복권"], ["collab", "콜라보"]];
  const MAJOR_G = ["원신", "붕괴: 스타레일", "젠레스 존 제로", "명조", "블루 아카이브", "명일방주", "명일방주: 엔드필드", "승리의 여신: 니케",
    "페이트 그랜드 오더", "우마무스메", "프로젝트 세카이", "학원 아이돌마스터", "퍼니싱: 그레이 레이븐", "벽람항로", "리버스: 1999", "림버스 컴퍼니",
    "붕괴3rd", "트릭컬 리바이브", "스텔라 소라", "헤븐 번즈 레드", "아주르 프로밀리아", "홀로라이브", "니지산지", "하츠네 미쿠"];
  const OFF_SHOP = /공식/;
  PAGES.goods = () => {
    // products only (shop listings with price / status); goods news stays in the news feed
    const hasShop = FEED.items.some((x) => x.shop);
    const all = FEED.items.filter((x) => x.goods && (x.shop || !hasShop) && !(x.game && ANIME_IPS.has(x.game) && x.game !== "하츠네 미쿠"));
    let arr = all;
    if (ST.goodsMk === "game") arr = arr.filter((x) => x.game && !ANIME_IPS.has(x.game));
    else if (ST.goodsMk === "res") arr = arr.filter((x) => (x.status || "").includes("예약"));
    else if (ST.goodsMk === "kr") arr = arr.filter((x) => x.cur === "KRW");
    else if (ST.goodsMk !== "all") arr = arr.filter((x) => gType(x)[0] === ST.goodsMk);
    const seg = G_SEG.map(([k, l]) => [k, k === "all" ? `${l} ${all.length}` : l]);
    // group by IP so a title's goods sit together; unknown IP last
    const by = new Map();
    for (const x of arr) { const k = x.game || "기타"; if (!by.has(k)) by.set(k, []); by.get(k).push(x); }
    // major subculture games first (fixed order), then other games by item count; official shops first inside a game
    const rk = (g) => { const i = MAJOR_G.indexOf(g); return i < 0 ? 999 : i; };
    for (const xs of by.values()) xs.sort((a, b) => (OFF_SHOP.test(b.src) - OFF_SHOP.test(a.src)) || b.published.localeCompare(a.published));
    const groups = [...by.entries()].sort((a, b) => (a[0] === "기타") - (b[0] === "기타") || rk(a[0]) - rk(b[0]) || b[1].length - a[1].length);
    const body = ST.goodsMk === "all" || ST.goodsMk === "game"
      ? groups.slice(0, 40 * PAGE_N).map(([g, xs]) => `<div class="g-sec"><div class="sec-t"><b>${esc(g)}</b><small>${xs.length}건</small></div><div class="ggrid">${xs.slice(0, 6).map(gcard).join("")}</div></div>`).join("")
      : `<div class="ggrid">${arr.slice(0, 80 * PAGE_N).map(gcard).join("")}</div>`;
    return `<div class="ph"><h2>GOODS<small>상품 · 가격 · 예약 마감 · 판매처</small></h2><span class="count">${arr.length}건</span></div>${chips("goodsMk", seg, ST.goodsMk)}
      ${arr.length ? body : empty("해당 굿즈가 없어요", "다른 분류를 골라보세요")}`;
  };

  PAGES.collab = () => {
    const isCol = (x) => x.collab && x.cat !== "off" && !/対談|대담|インタビュー|인터뷰|interview|访谈|专访/i.test((x.title_orig || "") + x.title);
    let arr = FEED.items.filter(isCol);
    const cnt = (r) => FEED.items.filter((x) => isCol(x) && x.region === r).length;
    if (ST.colRg !== "all") arr = arr.filter((x) => x.region === ST.colRg);
    return `<div class="ph"><h2>COLLAB<small>콜라보 · 카페 · 팝업</small></h2><span class="count">${arr.length}건</span></div>
      ${chips("colRg", [["all", "전체"], ...["KR", "JP", "CN", "TW", "US"].map((r) => [r, `${RGN[r]} ${cnt(r)}`])], ST.colRg)}${list(arr, card, 60)}`;
  };

  // big shows: one entry per show (AGF, not every AGF booth)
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
  // dated calendar of big shows (comicw.net + fixed international shows)
  function calBox(today) {
    const ev = (FEED.events || []).filter((e) => (e.end || e.start) >= today).slice(0, 20);
    if (!ev.length) return "";
    const dd = (d) => { const n = Math.round((new Date(d + "T00:00:00+09:00") - new Date(today + "T00:00:00+09:00")) / 864e5); return n <= 0 ? "진행 중" : "D-" + n; };
    const md = (d) => `${+d.slice(5, 7)}.${+d.slice(8, 10)}`;
    return `<h3 class="sec-t">행사 일정</h3><div class="list">${ev.map((e) => `<a class="ev2" href="${esc(e.url)}" target="_blank" rel="noopener"><span class="ev2-k k-off">${dd(e.start)}</span><span class="ev2-tx"><b>${esc(e.name)}</b><small>${md(e.start)}${e.end && e.end !== e.start ? " ~ " + md(e.end) : ""} · ${esc(e.place || "")}${e.tentative ? " · 일정 미확정" : ""}</small></span></a>`).join("")}</div>`;
  }
  PAGES.event = () => {
    const today = kstNow().toISOString().slice(0, 10);
    // group every offline-event post by show; the show's lead post stands for it (general coverage first, then official, then wider coverage)
    const grp = {};
    FEED.items.filter((x) => x.cat === "off" && !x.goods && catOf(x) !== "gds").forEach((x) => { const k = evKey(x); if (k) (grp[k] = grp[k] || []).push(x); });
    const lead = (a) => a.slice().sort((p, q) => (!!p.game - !!q.game) || ((q.official ? 1 : 0) - (p.official ? 1 : 0)) || ((q.also || []).length - (p.also || []).length) || (q.published > p.published ? 1 : -1))[0];
    const all = Object.entries(grp).map(([k, a]) => { const l = lead(a); const d = a.map((x) => x.event_date).filter((v) => v && v >= today).sort()[0]; return Object.assign({}, l, { evName: k, evN: a.length, event_date: l.event_date || d, game: "", title: k + (a.length > 1 ? ` · 관련 소식 ${a.length}건` : ""), summary: cleanTitle(l) }); })
      .sort((a, b) => (b.published > a.published ? 1 : -1));
    const cnt = (r) => all.filter((x) => x.region === r).length;
    let arr = ST.evRg && ST.evRg !== "all" ? all.filter((x) => x.region === ST.evRg) : all;
    const up = arr.filter((x) => x.event_date && x.event_date >= today).sort((a, b) => a.event_date.localeCompare(b.event_date));
    const rest = arr.filter((x) => !up.includes(x));
    return `<div class="ph"><h2>EVENT<small>게임쇼 · 코믹 행사 · 게임 팬행사 · 오케스트라</small></h2><span class="count">${all.length}건</span></div>
      ${chips("evRg", [["all", "전체"], ...["KR", "JP", "CN", "GL"].map((r) => [r, `${RGN[r]} ${cnt(r)}`])], ST.evRg || "all")}
      ${calBox(today)}
      ${up.length ? `<h3 class="sec-t">다가오는 행사</h3><div class="list">${up.slice(0, 20).map((x) => tlRow(x)).join("")}</div>` : ""}
      <h3 class="sec-t">행사 소식</h3>${list(rest, card, 60)}`;
  };

  PAGES.video = () => {
    const V = FEED.videos.map((v, i) => [v, i]).filter(([v]) => ST.vidCat === "all" || (v.cat || "game") === ST.vidCat);
    return `<div class="ph"><h2>VIDEO<small>공식 채널 새 영상</small></h2><span class="count">${V.length}개</span></div>${seg("vidCat", [["all", "전체"], ["game", "게임"], ["anime", "애니"], ["vtuber", "버튜버"]], ST.vidCat)}
      ${V.length ? `<div class="vfeed">${V.slice(0, 60).map(([v, i]) => vcard(v, i)).join("")}</div>` : empty("영상이 없어요", "")}`;
  };

  PAGES.vtuber = () => {
    const news = FEED.items.filter((x) => RX.vt.test((x.title_orig || "") + " " + x.title + " " + x.src));
    const vids = FEED.videos.map((v, i) => [v, i]).filter(([v]) => v.cat === "vtuber").slice(0, 6);
    return `<div class="ph"><h2>VTUBER<small>버튜버 소식 · 영상</small></h2><span class="count">${news.length}건</span></div>
      ${vids.length ? `<div class="sub-h"><b>새 영상</b></div><div class="vfeed">${vids.map(([v, i]) => vcard(v, i)).join("")}</div>` : ""}
      <div class="sub-h"><b>소식</b></div>${list(news, card, 60)}`;
  };

  // ---------- pager ----------
  const pager = $("#pager"), chanbar = $("#chanbar");
  chanbar.innerHTML = CHANNELS.map(([k, l], i) => `<button data-ch="${i}" aria-current="${i === 0}">${l}</button>`).join("") + '<span class="ind" id="ind"></span>';
  pager.innerHTML = CHANNELS.map(([k]) => `<section class="page" data-page="${k}"><div class="page-in" id="pg-${k}"></div></section>`).join("");
  function renderMenu() {
    const up = FEED.updated_at ? new Date(FEED.updated_at) : null;
    const unread = FEED.items.filter(isNew).length, hot = FEED.items.filter((x) => x.importance >= 3 && new Date(x.published) > Date.now() - 48 * 3600e3).length;
    const idx = gameIndex(), fol = idx.filter((g) => ME.follow.has(g.name));
    const today = kstNow().toISOString().slice(0, 10), tmr = new Date(kstNow().getTime() + 864e5).toISOString().slice(0, 10);
    const soon = allEvents().filter((e) => e.date === today || e.date === tmr).slice(0, 4);
    const issues = FEED.items.filter((x) => catOf(x) === "iss").length, upd = FEED.items.filter(isUpd).length;
    const tile = (attr, ico, label, n) => `<button class="my-t" ${attr}><span class="my-i"><svg><use href="#${ico}"/></svg></span><b>${label}</b>${n ? `<i>${n}</i>` : ""}</button>`;
    $("#menuNav").innerHTML = `<h2 class="my-h">MY<small>${up ? `마지막 수집 ${ago(up.toISOString())} · 소식 ${FEED.items.length}건` : "아직 수집 전"}</small></h2>
      <button class="my-collect" id="menuCollect"><span><b>지금 수집하기</b><small>새 소식을 바로 가져와요 (1~2분)</small></span><span class="arr"><svg><use href="#i-arrow"/></svg></span></button>
      <div class="my-grid">
        ${tile('data-act="search"', "i-search", "검색")}${tile('data-act="hot"', "t-bell", "중요 소식", hot)}${tile('data-sheet="calendar"', "t-cal", "일정")}${tile('data-sheet="issue"', "t-issue", "이슈", issues)}
        ${tile('data-goch="update"', "i-refresh", "업데이트", upd)}${tile('data-goch="video"', "t-video", "영상")}${tile('id="readAll"', "i-check", "모두 읽음", unread)}${tile('data-sheet="prefs"', "t-gear", "설정·알림")}
      </div>
      <section class="my-sec"><div class="my-st"><b>내 게임</b><button data-goch-game>${fol.length ? "편집" : "추가"} →</button></div>
        ${fol.length ? `<div class="my-games">${fol.map((g) => `<button data-game="${esc(g.name)}"><span class="has-img">${img(g.icon || g.image, 60)}</span><small>${esc(g.name)}</small>${g.hot ? "<i></i>" : ""}</button>`).join("")}</div>` : `<p class="my-empty">게임 화면에서 ★ 팔로우하면 여기 모이고, 홈 상단에 먼저 보여요.</p>`}</section>
      <section class="my-sec"><div class="my-st"><b>오늘 · 내일 일정</b><button data-sheet="calendar">전체 →</button></div>
        ${soon.length ? soon.map((e) => `<button class="my-ev" ${e.id ? `data-id="${esc(e.id)}"` : e.url ? `data-url="${esc(e.url)}"` : `data-info="${esc(e.info)}"`}><em>${e.date === today ? "오늘" : "내일"}</em><span class="ev2-k ${e.kc}">${esc(e.kind)}</span><b>${esc(e.title)}</b></button>`).join("") : `<p class="my-empty">오늘·내일 잡힌 일정이 없어요.</p>`}</section>
      <section class="my-sec"><div class="my-st"><b>채널 바로가기</b></div><div class="my-ch">${CHANNELS.map(([k, l]) => `<button data-goch="${k}">${l}</button>`).join("")}</div></section>`;
    $("#menuCollect").onclick = collect;
  }
  let curIdx = 0;
  PAGES.shop = () => seg("shop", [["goods", "굿즈"], ["collab", "콜라보"]], ST.shop) + PAGES[ST.shop]();
  PAGES.animanga = () => seg("animanga", [["anime", "애니"], ["manga", "만화"]], ST.animanga) + PAGES[ST.animanga]();
  PAGES.media = () => seg("media", [["video", "영상"], ["vtuber", "버튜버"]], ST.media) + PAGES[ST.media]();
  // ---------- older items: monthly archive on the server, loaded on demand ----------
  let PAGE_N = 1, OKF = () => true;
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
  const MORE_PAGES = new Set(["game", "update", "new", "shop", "event"]);
  const moreBtn = () => {
    const left = ARC.idx ? ARC.idx.slice(ARC.next) : null, m = left && left[0] ? left[0].m : "";
    return `<button class="arc-more" data-more>${m ? `지난 소식 더 보기 · ${+m.slice(5)}월` : left && !left.length && PAGE_N >= 6 ? "" : "더 보기"}</button>`;
  };
  async function moreClick(btn) {
    if (btn) { btn.disabled = true; btn.textContent = "불러오는 중…"; }
    PAGE_N++;
    await loadArchive(1);
    renderAll();
  }
  function renderPage(k) { const el = $("#pg-" + k); if (el) el.innerHTML = PAGES[k]() + (MORE_PAGES.has(k) ? moreBtn() : ""); if (k === "home") startBanner(); }
  function renderAll() { CHANNELS.forEach(([k]) => renderPage(k)); renderIssue(); renderCal(); updateMeta(); }
  function setActive(i) {
    curIdx = i;
    $$("#chanbar button").forEach((b, j) => b.setAttribute("aria-current", j === i));
    const b = $$("#chanbar button")[i], ind = $("#ind");
    if (b) { ind.style.width = b.offsetWidth - 16 + "px"; ind.style.transform = `translateX(${b.offsetLeft + 8}px)`; b.scrollIntoView({ inline: "center", block: "nearest", behavior: "smooth" }); }
    if (location.hash !== "#" + CHANNELS[i][0]) history.replaceState(null, "", "#" + CHANNELS[i][0]);
    $$(".dk").forEach((d) => d.classList.toggle("on", (d.dataset.sheet === "home" && i === 0) || (d.dataset.goch && d.dataset.goch === CHANNELS[i][0])));
  }
  function goCh(key, smooth = true) {
    if (SUBCH[key]) { const [tab, sub] = SUBCH[key]; if (ST[tab] !== sub) { ST[tab] = sub; renderPage(tab); } key = tab; }
    const i = Math.max(0, CHANNELS.findIndex(([k]) => k === key));
    pager.scrollTo({ left: i * pager.clientWidth, behavior: smooth ? "smooth" : "auto" });
    setActive(i);
  }
  let scT;
  pager.addEventListener("scroll", () => { clearTimeout(scT); scT = setTimeout(() => { const i = Math.round(pager.scrollLeft / pager.clientWidth); if (i !== curIdx) setActive(i); }, 60); }, { passive: true });
  window.addEventListener("resize", () => goCh(CHANNELS[curIdx][0], false));

  // ---------- sheets (calendar / issue / settings) ----------
  function openSheet(k) {
    if (k === "home") { closeSheets(); goCh("home"); $("#pg-home").parentElement.scrollTo({ top: 0, behavior: "smooth" }); return; }
    closeMenu(); closeSheets(); const s = $("#sp-" + k); if (s) s.classList.add("on");
    $$(".dk").forEach((d) => d.classList.toggle("on", d.dataset.sheet === k));
  }
  function closeSheets() { $$(".sheetpage.on").forEach((s) => s.classList.remove("on")); setActive(curIdx); }

  // ---------- delegated clicks ----------
  const menu = $("#menu"), pop = $("#pop");
  function closeMenu() { menu.classList.remove("on"); }
  $("#menuBtn").onclick = () => { renderMenu(); menu.classList.add("on"); };
  $("#menuClose").onclick = closeMenu;
  document.addEventListener("click", (e) => {
    const t = e.target;
    const ch = t.closest("[data-ch]"); if (ch) { goCh(CHANNELS[+ch.dataset.ch][0]); return; }
    const gc = t.closest("[data-goch]"); if (gc) { closeMenu(); closeSheets(); goCh(gc.dataset.goch); return; }
    const sh = t.closest("[data-sheet]"); if (sh) { openSheet(sh.dataset.sheet); return; }
    if (t.closest("[data-close-sheet]")) { const sp = t.closest(".sheetpage"); if (sp && sp.id === "sp-read") { closeReader(); return; } closeSheets(); return; }
    const sg = t.closest(".segs button"); if (sg) { const id = sg.parentElement.dataset.seg; ST[id] = sg.dataset.v; rerenderOwner(sg); return; }
    const cp = t.closest(".chips button"); if (cp) { const id = cp.parentElement.dataset.chip; ST[id] = cp.dataset.v; rerenderOwner(cp); return; }
    const wk = t.closest("[data-wk] button"); if (wk) { ST.wday = +wk.dataset.v; rerenderOwner(wk); return; }
    const gt = t.closest("[data-game]"); if (gt) { closeReader(); openGame(gt.dataset.game); return; }
    if (t.closest("[data-goch-game]")) { ST.gameView = "bygame"; renderPage("game"); goCh("game"); return; }
    if (t.closest("#followBtn")) { toggleFollow(CUR_GAME); return; }
    if (t.closest("#readAll")) { FEED.items.forEach((x) => isNew(x) && markRead(x.id)); renderAll(); toast("모두 읽음 처리했어요"); return; }
    if (t.closest("#bellBtn2")) { $("#bellBtn").click(); return; }
    if (t.closest("[data-more]")) { moreClick(t.closest("[data-more]")); return; }
    if (t.closest("#searchBtn") || t.closest('[data-act="search"]')) { openSearch(); return; }
    if (t.closest('[data-act="hot"]')) { closeMenu(); $("#bellBtn").click(); return; }
    if (t.closest("#popShare") || t.closest("#rdShare")) { sharePop(); return; }
    const pg = t.closest("#popGame"); if (pg) { const g = pg.dataset.g; closePop(); openGame(g); return; }
    const bd = t.closest("[data-b]"); if (bd) { showSlide(+bd.dataset.b); restartBanner(); return; }
    const c = t.closest("[data-id]"); if (c && c.dataset.id) { const x = FEED.items.find((i) => i.id === c.dataset.id); if (x) openNews(x); return; }
    const v = t.closest("[data-v]"); if (v && (v.classList.contains("vf") || v.classList.contains("vrow"))) { openVid(FEED.videos[+v.dataset.v]); return; }
    const du = t.closest("[data-url]"); if (du) { window.open(du.dataset.url, "_blank", "noopener"); return; }
    const inf = t.closest("[data-info]"); if (inf) { openInfo(inf.dataset.info); return; }
    if (t.closest("#rdClose")) { closeReader(); return; }
    if (t.closest("[data-close]") || t === pop) closePop();
  });
  function rerenderOwner(el) { const p = el.closest(".page"); if (!p) return; const k = p.dataset.page; const top = p.scrollTop; renderPage(k); p.scrollTop = Math.min(top, p.scrollHeight); }
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") { closeVid(); if ($("#sp-read").classList.contains("on")) closeReader(); else { closeMenu(); closeSheets(); } } });

  // ---------- detail popup ----------
  function openNews(x) { openReader(x); }
  const ART = {};
  async function loadArt(id) {
    if (ART[id] !== undefined) return ART[id];
    try { const r = await fetch(`data/a/${id}.json`, { cache: "force-cache" }); ART[id] = r.ok ? await r.json() : null; } catch (e) { ART[id] = null; }
    return ART[id];
  }
  async function openReader(x) {
    POP_X = x; markRead(x.id); $$(`[data-id="${CSS.escape(x.id)}"]`).forEach((el) => el.classList.add("read"));
    const c = catOf(x), s = $("#sp-read");
    $("#rdSrc").innerHTML = `${ico(x.domain)}${esc(x.src)}`;
    const head = `${thumbOf(x) ? `<div class="rd-hero has-img">${img(thumbOf(x), 0)}</div>` : ""}
      <div class="rd-meta"><span class="nc-cat ${CAT[c][1]}">${CAT[c][0]}</span><span>${esc(RGN[x.region] || x.region)}</span><span>·</span><span>${ago(x.published)}</span>${x.game ? `<button class="rd-game" data-game="${esc(x.game)}">${esc(x.game)} →</button>` : ""}</div>
      <h1 class="rd-title">${esc(x.title)}</h1>`;
    const rel = x.game ? FEED.items.filter((y) => y.game === x.game && y.id !== x.id && !y.goods).slice(0, 3) : [];
    const tail = `<div class="rd-credit">출처: ${esc(x.src)}${(x.also || []).length ? ` 외 ${esc(x.also.join(", "))}` : ""}<br>본문은 원문 일부를 자동 번역한 내용입니다.</div>
      <a class="rd-btn" href="${esc(x.url)}" target="_blank" rel="noopener">원문 기사 열기</a>
      ${rel.length ? `<div class="sub-h"><b>같은 게임 소식</b></div><div class="nlist">${rel.map(card).join("")}</div>` : ""}`;
    const body = $("#rdBody");
    body.innerHTML = head + `<div class="rd-load">본문 불러오는 중…</div>` + tail;
    $$(".sheetpage.on").forEach((el) => el.id !== "sp-read" && el.classList.remove("on"));
    s.classList.add("on"); s.querySelector(".sp-body").scrollTop = 0;
    const a = x.art ? await loadArt(x.id) : null;
    if (POP_X !== x) return;
    const pts = (a && a.points && a.points.length ? a.points : x.points) || [];
    let mid = pts.length ? `<div class="rd-key"><b>핵심 정리</b><ul>${pts.map((p) => `<li>${esc(p)}</li>`).join("")}</ul></div>` : "";
    if (a && (a.paras.length || a.imgs.length)) {
      const imgs = a.imgs.filter((u) => u !== thumbOf(x));
      let h = "", k = 0;
      a.paras.forEach((p, i) => { h += `<p>${esc(p)}</p>`; if ((i === 0 || i % 2 === 1) && imgs[k]) h += `<figure class="has-img">${img(imgs[k++], 120)}</figure>`; });
      while (imgs[k] && k < 6) h += `<figure class="has-img">${img(imgs[k++], 120)}</figure>`;
      mid += `<div class="rd-text">${h}</div>`;
    } else {
      mid += x.summary ? `<div class="rd-text"><p>${esc(x.summary)}</p></div>` : "";
      mid += `<p class="rd-note">이 기사는 본문을 가져오지 못했어요. 아래 버튼으로 원문을 볼 수 있습니다.</p>`;
    }
    const ld = body.querySelector(".rd-load"); if (ld) ld.outerHTML = mid;
  }
  let POP_X = null;
  async function sharePop() {
    const x = POP_X; if (!x) return;
    try { if (navigator.share) { await navigator.share({ title: x.title, text: x.summary || x.title, url: x.url }); return; } } catch (e) { return; }
    try { await navigator.clipboard.writeText(`${x.title}\n${x.url}`); toast("제목과 링크를 복사했어요"); } catch (e) { toast("복사하지 못했어요"); }
  }
  function closeReader() { $("#sp-read").classList.remove("on"); POP_X = null; }
  function closePop() { pop.classList.remove("on"); $("#popMedia").innerHTML = ""; }
  function openVid(v) {
    if (!v) return;
    const i = FEED.videos.indexOf(v);
    $("#vframe").innerHTML = `<iframe src="https://www.youtube.com/embed/${encodeURIComponent(v.id)}?playsinline=1&autoplay=1&rel=0&modestbranding=1&controls=1&fs=1" title="${esc(v.title)}" allow="autoplay; encrypted-media; picture-in-picture; fullscreen; web-share" allowfullscreen></iframe>`;
    $("#vtitle").textContent = v.title; $("#vch").textContent = `${v.ch} · ${ago(v.published)}`;
    $("#vyt").href = `https://www.youtube.com/watch?v=${encodeURIComponent(v.id)}`;
    const base = baseCh(v.ch);
    const next = FEED.videos.map((w, k) => [w, k]).filter(([w, k]) => k !== i).sort((p, q) => (baseCh(q[0].ch) === base) - (baseCh(p[0].ch) === base)).slice(0, 12);
    $("#vnext").innerHTML = next.map(([w, k]) => `<button class="vrow" data-v="${k}"><span class="vr-th has-img">${img(w.thumb_fb || w.thumb, 0)}</span><span><b>${esc(w.title)}</b><small>${esc(w.ch)} · ${ago(w.published)}</small></span></button>`).join("");
    $("#vpop").classList.add("on"); $("#vpop .vp-scroll").scrollTop = 0;
  }
  function closeVid() { $("#vpop").classList.remove("on"); $("#vframe").innerHTML = ""; }
  $("#vclose").onclick = closeVid;


  // ---------- banner ----------
  let bTimer = null, bIdx = 0;
  function showSlide(i) { const s = $$("#pickList .bslide"); if (!s.length) return; bIdx = (i + s.length) % s.length; s.forEach((el, k) => el.classList.toggle("on", k === bIdx)); $$("#bdots button").forEach((el, k) => el.classList.toggle("on", k === bIdx)); }
  function startBanner() { clearInterval(bTimer); bIdx = 0; bTimer = setInterval(() => showSlide(bIdx + 1), 5000); }
  function restartBanner() { clearInterval(bTimer); bTimer = setInterval(() => showSlide(bIdx + 1), 5000); }

  // ---------- anime / manga info ----------
  function openInfo(key) {
    const [t, k] = key.split(":");
    const a = t === "anime" ? (FEED.ranks.anime_season || [])[+k] : t === "manga" ? (FEED.ranks.manga_oricon || [])[+k] : (FEED.anime || []).find((z) => z.key === k);
    if (!a) return;
    const rows = [["순위", a.rank ? `${a.rank}위` : ""], ["원제", a.title_ko ? a.title : ""], ["제작", a.studio], ["작가", a.author], ["출판사", a.publisher], ["주간 판매", a.sales], ["평점", a.score && a.score !== "-" ? `★ ${a.score}` : ""], ["보고싶어요", a.clips], ["공개", a.date], ["분류", a.kind]].filter((r) => r[1]);
    const news = FEED.items.filter((x) => { const n = nm(a).split(/\s\d/)[0]; return n.length >= 2 && (x.title.includes(n) || (x.title_orig || "").includes(a.title.split(/\s\d/)[0])); }).slice(0, 5);
    $("#rdSrc").textContent = t === "manga" ? "오리콘" : t === "anime" ? "Filmarks" : "AniList";
    $("#rdBody").innerHTML = `<div class="inf"><div class="inf-cv has-img">${img(a.cover || a.image, 0)}</div><div><h1 class="rd-title">${esc(nm(a))}</h1><dl class="inf-dl">${rows.map((r) => `<dt>${r[0]}</dt><dd>${esc(r[1])}</dd>`).join("")}</dl></div></div>
      ${news.length ? `<div class="sub-h"><b>관련 소식</b></div><div class="nlist">${news.map(card).join("")}</div>` : ""}
      <a class="rd-btn" href="${esc(a.url)}" target="_blank" rel="noopener">상세 페이지 열기</a>`;
    POP_X = null; $("#sp-read").classList.add("on"); $("#sp-read .sp-body").scrollTop = 0;
  }

  // ---------- search ----------
  function openSearch() { closeMenu(); closeSheets(); $("#sp-search").classList.add("on"); const f = $("#qField"); f.value = ""; runSearch(""); setTimeout(() => f.focus(), 250); loadArchive(99).then((n) => { if (n && $("#sp-search").classList.contains("on")) runSearch(f.value); }); }
  function runSearch(q) {
    q = q.trim().toLowerCase(); const out = $("#qOut");
    if (!q) {
      const games = gameIndex().slice(0, 12);
      out.innerHTML = `<div class="sub-h"><b>게임 바로가기</b></div><div class="qgames">${games.map((g) => `<button data-game="${esc(g.name)}">${ME.follow.has(g.name) ? "★ " : ""}${esc(g.name)}</button>`).join("")}</div>`;
      return;
    }
    const hit = (x) => [x.title, x.title_orig, x.summary, x.game, x.src].some((s) => s && String(s).toLowerCase().includes(q));
    const items = FEED.items.filter(hit);
    const games = gameIndex().filter((g) => g.name.toLowerCase().includes(q));
    const vids = FEED.videos.map((v, i) => [v, i]).filter(([v]) => (v.title + " " + v.ch).toLowerCase().includes(q)).slice(0, 4);
    out.innerHTML = (games.length ? `<div class="sub-h"><b>게임</b></div><div class="qgames">${games.map((g) => `<button data-game="${esc(g.name)}">${esc(g.name)} <small>${g.n}</small></button>`).join("")}</div>` : "")
      + (vids.length ? `<div class="sub-h"><b>영상</b></div><div class="vfeed">${vids.map(([v, i]) => vcard(v, i)).join("")}</div>` : "")
      + `<div class="sub-h"><b>소식</b><small>${items.length}건</small></div>` + list(items, card, 60);
  }
  let qT; $("#qField").addEventListener("input", (e) => { clearTimeout(qT); qT = setTimeout(() => runSearch(e.target.value), 180); });

  // ---------- issue & calendar ----------
  function renderIssue() {
    const arr = FEED.items.filter((x) => catOf(x) === "iss").sort((a, b) => (b.importance || 0) - (a.importance || 0) || (b.published > a.published ? 1 : -1));
    $("#issueList").innerHTML = arr.length ? arr.slice(0, 50).map(card).join("") : empty("이슈가 없어요", "분쟁·논란·소송·서비스 종료 같은 소식이 생기면 모입니다");
  }
  // ---------- calendar: big-card timeline ----------
  function allEvents() {
    const out = [];
    for (const x of FEED.items) if (x.event_date && !x.goods) {
      const k = kindOf(x);
      if (x.cat === "off" && !evKey(x)) continue;  // small events stay out of the schedule
      out.push({ date: x.event_date, kind: k[0], kc: k[1], title: x.cat === "off" ? evKey(x) : x.game || cleanTitle(x), sub: x.game ? cleanTitle(x) : "", img: thumbOf(x), id: x.id, region: RGN[x.region] || x.region, src: x.src, dk: x.src === "TapTap" ? x.url : "" });
    }
    for (const e of FEED.events || []) out.push({ date: e.start, kind: "행사", kc: "k-off", title: e.name, sub: [e.end && e.end !== e.start ? `~ ${+e.end.slice(5, 7)}.${+e.end.slice(8, 10)}` : "", e.place].filter(Boolean).join(" · "), img: "", info: "", url: e.url, region: RGN[e.region] || e.region, src: "행사" });
    for (const a of FEED.anime || []) if (a.type === "anime" && a.date && a.date.length === 10)
      out.push({ date: a.date, kind: "애니 방영", kc: "k-ani", title: nm(a), sub: [a.kind, a.studio, a.time ? `${a.time} 방송` : ""].filter(Boolean).join(" · "), img: a.cover || a.image, info: "new:" + a.key, region: "일본", src: "애니" });
    // one card per (date, title)
    const seen = new Set();
    return out.filter((e) => { const k = e.date + (e.dk || e.title); if (seen.has(k)) return false; seen.add(k); return true; }).sort((a, b) => a.date.localeCompare(b.date));
  }
  // compact agenda: one header per day, one short row per game (kind tag · game · what · picture)
  function calList(evs, today) {
    const byDay = {}; evs.forEach((e) => { (byDay[e.date] = byDay[e.date] || []).push(e); });
    const ORD = { "k-launch": 0, "k-test": 1, "k-pre": 2, "k-off": 3, "k-upd": 4, "k-etc": 5, "k-ani": 6 };
    return Object.entries(byDay).map(([d, arr]) => {
      const diff = Math.round((new Date(d + "T00:00:00+09:00") - new Date(today + "T00:00:00+09:00")) / 864e5);
      arr.sort((a, b) => (ORD[a.kc] ?? 9) - (ORD[b.kc] ?? 9));
      return `<div class="ev2-day${diff === 0 ? " today" : ""}" id="bt-${d}"><b>${+d.slice(5, 7)}월 ${+d.slice(8, 10)}일</b><span>${WD[new Date(d + "T12:00:00Z").getUTCDay()]}요일 · ${arr.length}건</span><em>${diff === 0 ? "오늘" : diff === 1 ? "내일" : "D-" + diff}</em></div>
        <div class="ev2-list">${arr.map((e) => `<button class="ev2 cal" ${e.id ? `data-id="${esc(e.id)}"` : e.url ? `data-url="${esc(e.url)}"` : `data-info="${esc(e.info)}"`}><span class="ev2-k ${e.kc}">${esc(e.kind)}</span><span class="ev2-tx"><b>${esc(e.title)}</b>${e.sub && e.sub !== e.title ? `<small>${esc(e.sub)}</small>` : ""}</span><span class="ev2-th${e.img ? " has-img" : ""}">${img(e.img, 60)}</span></button>`).join("")}</div>`;
    }).join("");
  }
  function bigTimeline(evs, today) {
    let h = "", last = "";
    for (const e of evs) {
      if (e.date !== last) {
        const t = new Date(e.date + "T00:00:00+09:00"), diff = Math.round((t - new Date(today + "T00:00:00+09:00")) / 864e5);
        h += `${last ? "</div></div>" : ""}<div class="bt-day${diff === 0 ? " today" : ""}" id="bt-${e.date}"><div class="bt-date"><b>${+e.date.slice(8, 10)}</b><span>${+e.date.slice(5, 7)}월 ${WD[new Date(e.date + "T12:00:00Z").getUTCDay()]}</span><em>${diff === 0 ? "오늘" : diff === 1 ? "내일" : diff > 0 ? "D-" + diff : ""}</em></div><div class="bt-cards">`;
        last = e.date;
      }
      h += `<button class="bt-card" ${e.id ? `data-id="${esc(e.id)}"` : e.url ? `data-url="${esc(e.url)}"` : `data-info="${esc(e.info)}"`}><span class="bt-img${e.img ? " has-img" : ""}">${img(e.img, 120)}<span class="ev2-k ${e.kc}">${esc(e.kind)}</span></span><span class="bt-tx"><b>${esc(e.title)}</b>${e.sub && e.sub !== e.title ? `<small>${esc(e.sub)}</small>` : ""}<em>${esc(e.region)} · ${esc(e.src)}</em></span></button>`;
    }
    return h ? `<div class="bt">${h}</div></div></div>` : "";
  }
  let calF = "all";
  function renderCal() {
    const today = kstDate();
    let evs = allEvents().filter((e) => e.date >= today);
    const CF = { launch: ["k-launch", "k-test", "k-pre"], upd: ["k-upd"], evt: ["k-off", "k-etc"], anime: ["k-ani"] };
    if (CF[calF]) evs = evs.filter((e) => CF[calF].includes(e.kc));
    const days = [...new Set(evs.map((e) => e.date))];
    $("#calStrip").innerHTML = days.map((d) => { const n = evs.filter((e) => e.date === d).length; return `<button data-jump="${d}"><small>${WD[new Date(d + "T12:00:00Z").getUTCDay()]}</small><b>${+d.slice(8, 10)}</b><i>${n}</i></button>`; }).join("");
    $("#calFilter").innerHTML = [["all", "전체"], ["launch", "출시·테스트"], ["upd", "업데이트"], ["evt", "행사·기타"], ["anime", "애니"]].map(([k, l]) => `<button data-calf="${k}" aria-pressed="${k === calF}">${l}</button>`).join("");
    $("#calList").innerHTML = calList(evs, today) || empty("다가오는 일정이 없어요", "");
  }
  document.addEventListener("click", (e) => {
    const j_ = e.target.closest("[data-jump]"); if (j_) { const el = $("#bt-" + j_.dataset.jump); if (el) el.scrollIntoView({ behavior: "smooth", block: "start" }); return; }
    const f = e.target.closest("[data-calf]"); if (f) { calF = f.dataset.calf; renderCal(); }
  });

  function updateMeta() {
    const up = FEED.updated_at ? new Date(FEED.updated_at) : null;
    $("#updLabel").textContent = up ? `${String(up.getHours()).padStart(2, "0")}:${String(up.getMinutes()).padStart(2, "0")} 업데이트` : "";
    const hot = FEED.items.filter((x) => x.importance >= 3 && new Date(x.published) > Date.now() - 24 * 3600e3).length;
    $("#bellBtn .bang").textContent = hot; $("#bellBtn .bang").hidden = !hot;
    const stale = ((FEED.health || {}).stale || []);
    $("#dataInfo").textContent = (FEED.updated_at ? `마지막 수집: ${new Date(FEED.updated_at).toLocaleString("ko-KR")} · 소식 ${FEED.items.length}건` : "아직 수집 전")
      + (FEED.updated_at ? (stale.length ? ` · 3일 넘게 소식이 없는 출처 ${stale.length}곳: ${stale.slice(0, 8).join(", ")}${stale.length > 8 ? " 외" : ""}` : " · 모든 출처 정상") : "");
  }
  $("#bellBtn").onclick = () => {
    const arr = FEED.items.filter((x) => x.importance >= 3 && new Date(x.published) > Date.now() - 48 * 3600e3);
    $("#hotList").innerHTML = arr.length ? arr.map(card).join("") : empty("최근 이틀간 중요 소식이 없어요", "");
    openSheet("hot");
  };

  function ingest(j) {
    FEED = Object.assign({ items: [], videos: [], charts: [], briefing: [], anime: [], ranks: {} }, j);
    // games the user stopped tracking (also dropped by the collector; this covers cached data and rank lists)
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
  let warm = false;
  async function load() {
    // instant start: show the last saved copy right away, then replace it with fresh data
    if (!warm && "caches" in window) {
      warm = true;
      try {
        const hit = await caches.match(new URL("data/app.json", location.href).pathname);
        if (hit && !FEED.items.length) { ingest(await hit.json()); renderAll(); }
      } catch (e) { /* no cache yet */ }
    }
    try {
      // compact app.json first (much smaller); full feed.json as a fallback
      let r = await fetch("data/app.json?ts=" + Date.now(), { cache: "no-store" }).catch(() => null);
      if (!r || !r.ok) r = await fetch("data/feed.json?ts=" + Date.now(), { cache: "no-store" });
      if (!r.ok) throw new Error(r.status);
      ingest(await r.json());
    } catch (e) { /* offline */ }
    renderAll();
    return FEED;
  }

  // ---------- toast / dispatch / collect ----------
  let tt;
  function toast(m) { $("#toastTx").textContent = m; $("#toast").classList.add("on"); clearTimeout(tt); tt = setTimeout(() => $("#toast").classList.remove("on"), 2600); }
  const token = () => (store.get("on-token") || "").trim();
  async function dispatch(workflow, inputs) {
    const t = token();
    if (!t) { toast("설정에서 GitHub 토큰을 먼저 넣어주세요"); openSheet("prefs"); return false; }
    try {
      const r = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${workflow}/dispatches`, { method: "POST", headers: { Authorization: "Bearer " + t, Accept: "application/vnd.github+json" }, body: JSON.stringify({ ref: "main", inputs: inputs || {} }) });
      if (r.status === 204) return true;
      toast(r.status === 401 || r.status === 403 ? "토큰 권한을 확인해주세요 (Actions 읽기/쓰기)" : `요청 실패 (${r.status})`);
    } catch (e) { toast("인터넷 연결을 확인해주세요"); }
    return false;
  }
  let polling = null;
  async function collect() {
    closeMenu();
    if (polling) { toast("이미 수집 중이에요. 3~5분 걸립니다"); return; }
    const w = $("#working"); w.classList.remove("done"); w.classList.add("on");
    if (!(await dispatch("collect.yml"))) { w.classList.remove("on"); return; }
    setTimeout(() => { w.classList.remove("on"); toast("수집을 시작했어요. 끝나면 화면이 바뀝니다"); }, 1600);
    const before = FEED.updated_at, t0 = Date.now();
    polling = setInterval(async () => {
      if (Date.now() - t0 > 10 * 60e3) { clearInterval(polling); polling = null; toast("수집이 늦어지고 있어요"); return; }
      const f = await load();
      if (f.updated_at && f.updated_at !== before) { clearInterval(polling); polling = null; $("#newCount").textContent = f.new_count || 0; w.classList.add("on", "done"); setTimeout(() => w.classList.remove("on", "done"), 2200); }
    }, 20000);
  }
  $("#collectBtn").onclick = collect;

  // ---------- settings ----------
  function setTheme(t) {
    t === "auto" ? document.documentElement.removeAttribute("data-theme") : document.documentElement.setAttribute("data-theme", t);
    $$("#themeSeg button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.t === t)); store.set("on-theme", t);
  }
  function setAccent(a) {
    a === "sky" ? document.documentElement.removeAttribute("data-accent") : document.documentElement.setAttribute("data-accent", a);
    $$("#accentSw button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.a === a)); store.set("on-accent", a);
  }
  $("#themeSeg").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) setTheme(b.dataset.t); });
  $("#accentSw").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) setAccent(b.dataset.a); });
  setTheme(store.get("on-theme") || "auto"); setAccent(store.get("on-accent") || "sky");
  const MODES = { all: "전부 받기", hot: "중요만 즉시 + 아침 묶음", morning: "아침 묶음만", off: "끄기" };
  function paintMode(m) { $$("#diffSel button").forEach((x) => x.setAttribute("aria-pressed", x.dataset.d === m)); $("#diffNow").textContent = "지금: " + MODES[m]; }
  paintMode(store.get("on-mode") || "hot");
  $("#diffSel").addEventListener("click", async (e) => {
    const b = e.target.closest("button"); if (!b) return;
    const prev = store.get("on-mode") || "hot"; paintMode(b.dataset.d);
    if (await dispatch("settings.yml", { mode: b.dataset.d })) { store.set("on-mode", b.dataset.d); toast("알림 단계를 저장했어요"); } else paintMode(prev);
  });
  const tf = $("#tokenField"); tf.value = token();
  tf.addEventListener("change", () => { store.set("on-token", tf.value.trim()); toast(tf.value.trim() ? "토큰을 이 폰에 저장했어요" : "토큰을 지웠어요"); });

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
  $("#pushKeyBtn").onclick = async () => { const k = await vapidKeys(); $("#vapidOut").value = k.d; $("#pushStep1").hidden = false; };
  $("#copyKey").onclick = async () => { try { await navigator.clipboard.writeText($("#vapidOut").value); toast("복사했어요"); } catch (e) { $("#vapidOut").select(); toast("길게 눌러 복사해주세요"); } };
  $("#pushOnBtn").onclick = async () => {
    const out = $("#pushState");
    if (!("serviceWorker" in navigator) || !("PushManager" in window)) { out.className = "err-line"; out.textContent = "홈 화면에 추가한 앱에서 눌러주세요."; return; }
    if (!token()) { out.className = "err-line"; out.textContent = "GitHub 토큰을 먼저 넣어주세요."; return; }
    try {
      if ((await Notification.requestPermission()) !== "granted") { out.className = "err-line"; out.textContent = "알림 권한이 꺼져 있어요. 아이폰 설정 → 알림에서 켜주세요."; return; }
      const k = await vapidKeys(), reg = await navigator.serviceWorker.ready;
      let sub = await reg.pushManager.getSubscription(); if (sub) await sub.unsubscribe();
      sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: unb64u(k.pub) });
      if (await dispatch("settings.yml", { sub: await encryptSub(JSON.stringify(sub.toJSON()), k.pub), test: "1" })) { out.className = "ok-line"; out.textContent = "연결했어요. 1~2분 안에 테스트 알림이 옵니다."; store.set("on-push", "1"); }
    } catch (e) { out.className = "err-line"; out.textContent = "연결 실패: " + (e && e.message ? e.message : e); }
  };
  if (store.get("on-push")) { $("#pushState").className = "ok-line"; $("#pushState").textContent = "이 폰은 알림이 연결되어 있어요."; }

  // ---------- install guide ----------
  const standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
  if (!standalone && /iPhone|iPad|iPod/.test(navigator.userAgent) && !store.get("on-guide")) $("#guide").hidden = false;
  $("#guideOk").onclick = () => { $("#guide").hidden = true; store.set("on-guide", "1"); };

  // ---------- iOS standalone height fix (viewport shorter than the screen -> black strip at the bottom) ----------
  // standalone layout: the shell is pinned to the screen (no document scroll, no height math)
  if (matchMedia("(display-mode: standalone)").matches || navigator.standalone === true) {
    const H = document.documentElement;
    H.classList.add("sa");
    // iOS standalone: the layout viewport can end short of the screen bottom (by the status-bar height) -> stretch to the real screen
    const fit = () => {
      const port = innerWidth < innerHeight;
      const scr = port ? Math.max(screen.width, screen.height) : Math.min(screen.width, screen.height);
      // pin the shell to the physical screen height; the dock sits at the bottom of the shell, not of the (possibly short) viewport
      // only when the page runs under a see-through status bar (top inset > 0); with a solid status bar the viewport is correct
      const pr = document.createElement("div"); pr.style.cssText = "position:fixed;top:0;height:env(safe-area-inset-top,0px);visibility:hidden";
      document.body.appendChild(pr); const top = pr.offsetHeight; pr.remove();
      H.classList.toggle("tr", top > 0);
      H.style.setProperty("--sh", (top > 0 && port && scr >= innerHeight && scr - innerHeight < 140 ? scr : innerHeight) + "px");
    };
    fit();
    addEventListener("resize", fit);
    addEventListener("orientationchange", () => setTimeout(fit, 300));
  }

  // ---------- boot ----------
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
  renderAll();
  const WANT = (location.hash.slice(1) || "home").replace(/[^a-z]/g, "") || "home";
  requestAnimationFrame(() => goCh(WANT, false));
  load().then(() => requestAnimationFrame(() => goCh(CHANNELS[curIdx] && curIdx ? CHANNELS[curIdx][0] : WANT, false)));
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") load(); });
  setTimeout(() => { const s = $("#splash"); if (s) s.remove(); }, 2400);
})();
