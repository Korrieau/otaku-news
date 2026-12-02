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
    new: ["신작", "c-new", "#28C3FF"], upd: ["업데이트·픽업", "c-upd", "#3B4FE4"], iss: ["이슈", "c-iss", "#EC4F9B"],
    ani: ["애니·버튜버", "c-ani", "#8C6CFF"], evt: ["행사·콜라보", "c-evt", "#FFA31A"], gds: ["굿즈", "c-gds", "#1FB5A0"],
  };
  const GR = {
    new: "linear-gradient(135deg,#28C3FF,#7BE2F2)", upd: "linear-gradient(135deg,#3B4FE4,#7B8CFF)", iss: "linear-gradient(135deg,#EC4F9B,#FFA3CF)",
    ani: "linear-gradient(135deg,#8C6CFF,#C7B6FF)", evt: "linear-gradient(135deg,#FFA31A,#FFD34D)", gds: "linear-gradient(135deg,#1FB5A0,#7BE2C8)",
  };
  const RGN = { KR: "한국", CN: "중국", JP: "일본", TW: "대만", US: "미국", GL: "글로벌" };
  const catOf = (x) => (CAT[x.cat] ? x.cat : "upd");
  const CHANNELS = [
    ["home", "홈"], ["game", "게임"], ["update", "업데이트"], ["new", "신작"], ["anime", "애니"], ["manga", "만화"],
    ["goods", "굿즈"], ["collab", "콜라보"], ["video", "영상"], ["vtuber", "버튜버"],
  ];
  const ANIME_SRC = new Set(["アニメ!アニメ!", "Crunchyroll", "Anime Corner"]);
  const RX = {
    vt: /VTuber|Vtuber|Vチューバー|バーチャル|ホロライブ|にじさんじ|hololive|nijisanji|버튜버|홀로라이브|니지산지|스텔라이브|이세계아이돌|VSPO|ぶいすぽ/i,
    manga: /漫画|マンガ|コミック|コミックス|連載|単行本|巻|만화|웹툰|연재|단행본|manga|comic|漫畫|连载/i,
    anime: /アニメ|TVアニメ|劇場版|放送|애니|극장판|anime|动画|動畫|新番/i,
  };

  let FEED = { items: [], videos: [], charts: [], briefing: [], anime: [], ranks: {} };
  const ST = { gameRg: "all", gameName: "", newSeg: "plan", aniSeg: "rank", gameView: "news", updView: "game", updGame: "", wday: null, mangaSeg: "rank", goodsMk: "all", colRg: "all", vidCat: "all" };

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
  const img = (src, min = 0, alt2 = "") => src ? `<img src="${esc(src)}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" data-fb data-min="${min}"${alt2 ? ` data-alt="${esc(alt2)}"` : ""}>` : "";
  const ico = (d) => d ? `<img class="srcico" src="icons/src/${esc(d)}.png" alt="" loading="lazy" data-fb>` : "";
  const ribbon = (c) => `<span class="ribbon ${CAT[c][1]}"><span>${CAT[c][0]}</span></span>`;
  const tag = (c) => `<span class="tag ${CAT[c][1]}"><span>${CAT[c][0]}</span></span>`;
  const empty = (t, s) => `<div class="empty"><b>${t}</b>${s}</div>`;
  const nm = (o) => o.title_ko || o.title;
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
    if (t.dataset.alt) { const a = t.dataset.alt; t.removeAttribute("data-alt"); t.src = a; return; }
    dropImg(t);
  }, true);
  document.addEventListener("load", (e) => {
    const t = e.target;
    if (t.tagName === "IMG" && t.hasAttribute("data-fb") && t.naturalWidth < (+t.dataset.min || 0)) { const sl = t.closest(".bslide"); sl ? dropSlide(sl) : dropImg(t); }
  }, true);
  const seg = (id, opts, cur) => `<div class="segs" data-seg="${id}">${opts.map(([k, l]) => `<button data-v="${k}" aria-pressed="${k === cur}">${l}</button>`).join("")}</div>`;
  const chips = (id, opts, cur) => `<div class="chips" data-chip="${id}">${opts.map(([k, l]) => `<button data-v="${esc(k)}" aria-pressed="${k === cur}">${esc(l)}</button>`).join("")}</div>`;

  // ---------- cards ----------
  function card(x, i = 0) {
    const c = catOf(x);
    return `<button class="card rise${ME.read.has(x.id) ? " read" : ""}${isNew(x) ? " fresh" : ""}" data-id="${esc(x.id)}" style="animation-delay:${Math.min(i, 10) * 0.03}s">
      <div class="sq${x.image ? " has-img" : ""}" style="background:${GR[c]}"><span class="mono">${mono(x)}</span>${img(x.image, 120)}</div>
      <div class="tx"><div class="meta">${tag(c)}<span class="rg">${esc(x.region)}</span>${ico(x.domain)}${esc(x.src)} · ${ago(x.published)}</div>
      <h3>${esc(x.title)}</h3><p>${esc(x.summary || "")}</p></div>${x.importance >= 3 ? '<span class="hot">!</span>' : ""}</button>`;
  }
  function gcard(x, i = 0) {
    const c = catOf(x);
    return `<button class="gcard rise" data-id="${esc(x.id)}" style="animation-delay:${Math.min(i, 10) * 0.03}s">
      <div class="gimg${x.image ? " has-img" : ""}" style="background:${GR[c] || GR.gds}"><span class="mono">${mono(x)}</span>${img(x.image, 200)}</div>
      <div class="meta">${ico(x.domain)}${esc(x.src)} · ${ago(x.published)}</div><h3>${esc(x.title)}</h3></button>`;
  }
  function mini(x) {
    const c = catOf(x);
    return `<button class="mini" data-id="${esc(x.id)}"><span class="cv${x.image ? " has-img" : ""}" style="background:${GR[c]}"><span class="mono">${mono(x)}</span>${img(x.image, 80)}</span>
      <span><b>${esc(x.title)}</b><small>${esc(RGN[x.region] || x.region)} · ${esc(x.src)} · ${ago(x.published)}</small></span></button>`;
  }
  function vcard(v, i) {
    return `<button class="vf rise" data-v="${i}"><div class="vthumb has-img" style="background:${GR.upd}">${img(v.thumb, 0, v.thumb_fb || "")}<span class="play"><svg><use href="#i-play"/></svg></span></div>
      <b>${esc(v.title)}</b><small>${esc(v.ch)} · ${ago(v.published)}</small></button>`;
  }
  const list = (arr, fn = card, n = 60) => arr.length ? `<div class="list">${arr.slice(0, n).map(fn).join("")}</div>` : empty("아직 소식이 없어요", "다음 수집 때 채워집니다");

  // ---------- page renderers ----------
  const PAGES = {};

  const RANKSRC = new Set(["TapTap", "bilibili"]);
  function storyRow(games) {
    return `<div class="stories">${games.map((g) => `<button class="story${g.unread ? " unread" : ""}" data-game="${esc(g.name)}"><span class="ring"><span class="av has-img">${img(g.image, 60)}<span class="mono">${esc(g.name[0])}</span></span></span>${g.unread ? `<i>${g.unread > 9 ? "9+" : g.unread}</i>` : ""}<small>${esc(g.name)}</small></button>`).join("")}
      <button class="story add" data-goch-game><span class="ring"><span class="av">＋</span></span><small>게임 추가</small></button></div>`;
  }
  PAGES.home = () => {
    const it = FEED.items, d = kstNow();
    const wd = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"][d.getUTCDay()];
    const since = Date.now() - 48 * 3600e3, today = kstDate();
    const fresh = it.filter(isNew), hot = it.filter((x) => x.importance >= 3 && new Date(x.published) > Date.now() - 24 * 3600e3);
    // banner: real news only, one per game, importance first
    const seenG = new Set();
    let picks = it.filter((x) => !RANKSRC.has(x.src) && x.image && new Date(x.published) > since && !x.goods)
      .sort((a, b) => (b.importance || 0) - (a.importance || 0) || (b.published > a.published ? 1 : -1))
      .filter((x) => { const k = x.game || x.id; if (seenG.has(k)) return false; seenG.add(k); return true; }).slice(0, 6);
    if (picks.length < 3) picks = it.filter((x) => x.image && !RANKSRC.has(x.src)).slice(0, 6);
    const ban = picks.map((x, i) => { const c = catOf(x); return `<button class="bslide${i ? "" : " on"}" data-id="${esc(x.id)}" style="background:${GR[c]}"><span class="mono">${mono(x)}</span>${img(x.image, 360)}<span class="bshade"></span>${ribbon(c)}<span class="btxt"><span class="meta">${esc(RGN[x.region] || x.region)} · ${esc(x.src)} · ${ago(x.published)}</span><h3>${esc(x.title)}</h3></span></button>`; }).join("");
    // key 3: important, recent, distinct games, not already in banner top
    const used = new Set(picks.slice(0, 1).map((x) => x.id)), kg = new Set();
    const key3 = it.filter((x) => !RANKSRC.has(x.src) && !used.has(x.id) && new Date(x.published) > since)
      .sort((a, b) => (b.importance || 0) - (a.importance || 0) || (b.published > a.published ? 1 : -1))
      .filter((x) => { const k = x.game || x.id; if (kg.has(k)) return false; kg.add(k); return true; }).slice(0, 3);
    // my games
    const idx = gameIndex(), fol = idx.filter((g) => ME.follow.has(g.name));
    const storyGames = (fol.length ? fol : idx.slice(0, 8)).map((g) => ({ ...g, unread: gameItems(g.name).filter(isNew).length }));
    const myFeed = fol.length ? it.filter((x) => ME.follow.has(x.game) && !x.goods).slice(0, 6) : [];
    const up = it.filter((x) => x.event_date && x.event_date >= today && !x.goods && !x.collab).sort((a, b) => a.event_date.localeCompare(b.event_date)).slice(0, 4);
    const upd = it.filter(isUpd).slice(0, 4);
    const aniTop = (FEED.ranks.anime_season || []).slice(0, 3);
    const orc = (FEED.ranks.manga_oricon || []).slice(0, 3);
    const goods = it.filter((x) => x.goods && x.image).slice(0, 4);
    const upAt = FEED.updated_at ? new Date(FEED.updated_at) : null;
    return `<div class="hero2 rise"><div class="h-date"><small>TODAY</small><b>${String(d.getUTCMonth() + 1).padStart(2, "0")}.${String(d.getUTCDate()).padStart(2, "0")}</b><em>${wd}</em>${upAt ? `<span class="h-upd">${String(upAt.getHours()).padStart(2, "0")}:${String(upAt.getMinutes()).padStart(2, "0")} 수집</span>` : ""}</div>
        <div class="h-stats"><button data-goch="game"><b>${fresh.length}</b><small>새 소식</small></button><button id="bellBtn2"><b>${hot.length}</b><small>중요</small></button><button data-goch="update"><b>${it.filter(isUpd).length}</b><small>업데이트</small></button></div>
        ${fresh.length ? `<button class="h-read" id="readAll">새 소식 모두 읽음</button>` : ""}</div>
      <div class="sub-h"><b>${fol.length ? "내 게임" : "많이 언급된 게임"}</b><small>${fol.length ? "새 글 수 표시" : "게임 화면에서 ★ 누르면 여기 고정"}</small></div>
      ${storyRow(storyGames)}
      ${ban ? `<div class="banner rise" id="banner"><div class="bslides" id="pickList">${ban}</div><div class="bdots" id="bdots">${picks.map((_, i) => `<button class="${i ? "" : "on"}" data-b="${i}" aria-label="${i + 1}번"></button>`).join("")}</div></div>` : ""}
      ${key3.length ? `<div class="sub-h"><b>지금 볼 소식 3</b></div><div class="key3">${key3.map((x, i) => `<button class="k3" data-id="${esc(x.id)}"><em>${i + 1}</em><span><b>${esc(x.title)}</b>${x.summary ? `<small>${esc(x.summary)}</small>` : ""}<i>${esc(RGN[x.region] || x.region)} · ${esc(x.src)} · ${ago(x.published)}</i></span></button>`).join("")}</div>` : ""}
      ${myFeed.length ? `<div class="sub-h"><b>내 게임 소식</b></div><div class="u-list">${myFeed.map(updRow).join("")}</div>` : ""}
      ${up.length ? `<div class="sub-h"><b>다가오는 일정</b><button data-goch="new">신작 →</button></div><div class="panelbox hl-strip">${up.map((x) => `<button class="mini" data-id="${esc(x.id)}"><span class="cv has-img" style="background:${GR[catOf(x)]}"><span class="mono">${mono(x)}</span>${img(x.image, 80)}</span><span><b>${esc(x.game || x.title)}</b><small>${esc(x.event_date.slice(5).replace("-", "."))} · ${esc(x.event_label || "일정")}</small></span></button>`).join("")}</div>` : ""}
      ${upd.length ? `<div class="sub-h"><b>게임 업데이트</b><button data-goch="update">업데이트 →</button></div><div class="u-list">${upd.map(updRow).join("")}</div>` : ""}
      ${aniTop.length ? `<div class="sub-h"><b>이번 분기 애니 TOP 3</b><button data-goch="anime">애니 →</button></div><div class="rank">${aniTop.map((a) => `<a class="rk-row" href="${esc(a.url)}" target="_blank" rel="noopener"><span class="no">${a.rank}</span><span class="cv has-img">${img(a.image, 60)}</span><span><b>${esc(nm(a))}</b><small>${esc(a.studio)}</small></span></a>`).join("")}</div>` : ""}
      ${orc.length ? `<div class="sub-h"><b>만화 판매 TOP 3</b><button data-goch="manga">만화 →</button></div><div class="rank">${orc.map(oriconRow).join("")}</div>` : ""}
      ${goods.length ? `<div class="sub-h"><b>새 굿즈</b><button data-goch="goods">굿즈 →</button></div><div class="ggrid">${goods.map(gcard).join("")}</div>` : ""}`;
  };

  let ANIME_IPS = new Set();
  const isGame = (x) => !x.goods && !(/^루리웹/.test(x.src) && !x.game && !/^\s*\[/.test(x.title)) && !ANIME_SRC.has(x.src) && x.src !== "MoguLive" && x.src !== "TapTap" && x.src !== "bilibili" && !(x.cat === "ani" && !x.game) && !ANIME_IPS.has(x.game);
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
  const isUpd = (x) => isGame(x) && !GUIDE_DOM.test(x.domain || "") && !GUIDE_T.test((x.title_orig || "") + x.title) && x.game && !/^\[/.test(x.game) && (x.upd || (x.upd == null && UPD_RX.test((x.title_orig || "") + " " + x.title)));
  function updRow(x) {
    return `<button class="u-row${ME.read.has(x.id) ? " read" : ""}${isNew(x) ? " fresh" : ""}" data-id="${esc(x.id)}"><span class="u-th has-img">${img(x.image, 90)}</span><span class="u-tx"><b>${esc(x.title)}</b>${x.summary ? `<small>${esc(x.summary)}</small>` : ""}<em>${esc(RGN[x.region] || x.region)} · ${esc(x.src)} · ${ago(x.published)}</em></span>${x.importance >= 3 ? '<span class="hot">!</span>' : ""}</button>`;
  }
  PAGES.update = () => {
    const all = FEED.items.filter(isUpd);
    const byG = {};
    all.forEach((x) => (byG[x.game] = byG[x.game] || []).push(x));
    const games = Object.entries(byG).sort((a, b) => (b[1][0].published > a[1][0].published ? 1 : -1));
    const head = `<div class="ph"><h2>UPDATE<small>게임별 업데이트 · 픽업 · 생방송</small></h2><span class="count">${all.length}건</span></div>
      ${seg("updView", [["game", "게임별"], ["latest", "최신순"]], ST.updView)}`;
    if (!all.length) return head + empty("업데이트 소식이 아직 없어요", "다음 수집 때 채워집니다");
    if (ST.updView === "latest") {
      const arr = ST.updGame ? byG[ST.updGame] || [] : all;
      return head + chips("updGame", [["", "전체"], ...games.map(([g, a]) => [g, `${g} ${a.length}`])], ST.updGame) + `<div class="u-list">${arr.slice(0, 80).map(updRow).join("")}</div>`;
    }
    return head + games.map(([g, a]) => {
      const cover = (a.find((x) => x.image) || {}).image;
      return `<section class="u-game"><button class="u-gh" data-game="${esc(g)}"><span class="u-gi has-img">${img(cover, 60)}</span><b>${esc(g)}</b><small>${a.length}건 · ${ago(a[0].published)}</small><span class="u-more">전체 →</span></button>
        <div class="u-list">${a.slice(0, 3).map(updRow).join("")}</div></section>`;
    }).join("");
  };
  const baseCh = (n) => String(n || "").replace(/\s*\(.*?\)\s*/g, "").trim();
  function gameItems(name) { return FEED.items.filter((x) => x.game === name); }
  function gameIndex() {
    const m = {};
    for (const x of FEED.items) {
      if (!x.game || ANIME_IPS.has(x.game) || /^\[/.test(x.game)) continue;
      const g = (m[x.game] = m[x.game] || { name: x.game, n: 0, upd: 0, hot: 0, image: "", latest: "", t: "" });
      g.n++; if (isUpd(x)) g.upd++; if (x.importance >= 3) g.hot++;
      if (!g.image && x.image && !x.goods) g.image = x.image;
      if (x.published > g.t && !x.goods) { g.t = x.published; g.latest = x.title; }
    }
    return Object.values(m).sort((a, b) => (ME.follow.has(b.name) - ME.follow.has(a.name)) || b.upd * 2 + b.n - (a.upd * 2 + a.n));
  }
  function gameVideos(name) {
    const b = baseCh(name);
    return FEED.videos.map((v, i) => [v, i]).filter(([v]) => { const c = baseCh(v.ch); return c && (c === b || b.startsWith(c) || c.startsWith(b)); });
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
    const cover = (arr.find((x) => x.image && !x.goods) || {}).image;
    $("#gameTitle").textContent = name; CUR_GAME = name; paintFollow();
    $("#gameBody").innerHTML = `${cover ? `<div class="g-cover has-img">${img(cover, 200)}<span class="g-name">${esc(name)}</span></div>` : ""}
      ${ev.length ? `<div class="sub-h"><b>다가오는 일정</b></div><div class="tl">${ev.map((x) => `<div class="tl-day">${dayLabel(x.event_date, today)}</div>` + tlRow(x)).join("")}</div>` : ""}
      <div class="sub-h"><b>주요 업데이트</b><small>${upd.length}건</small></div>${upd.length ? `<div class="list">${upd.slice(0, 15).map(card).join("")}</div>` : empty("업데이트 소식이 아직 없어요", "")}
      ${vids.length ? `<div class="sub-h"><b>공식 영상</b></div><div class="vfeed">${vids.map(([v, i]) => vcard(v, i)).join("")}</div>` : ""}
      ${gc.length ? `<div class="sub-h"><b>굿즈 · 콜라보</b></div><div class="ggrid">${gc.slice(0, 6).map(gcard).join("")}</div>` : ""}
      <div class="sub-h"><b>전체 소식</b><small>${arr.length}건</small></div>${list(arr, card, 40)}`;
    closeMenu(); $$(".sheetpage.on").forEach((s) => s.classList.remove("on"));
    $("#sp-game").classList.add("on"); $("#sp-game .sp-body").scrollTop = 0;
  }
  function kindOf(x) { const l = (x.event_label || "") + " " + x.title; return /출시|정식|launch/i.test(l) ? ["출시", "k-launch"] : /테스트|CBT|베타/i.test(l) || x.cbt ? ["테스트", "k-test"] : /사전|예약/.test(l) ? ["사전등록", "k-pre"] : /업데이트/.test(l) ? ["업데이트", "k-upd"] : ["일정", "k-etc"]; }
  const WD = ["일", "월", "화", "수", "목", "금", "토"];
  function dayLabel(d, today) { const t = new Date(d + "T00:00:00+09:00"); const diff = Math.round((t - new Date(today + "T00:00:00+09:00")) / 864e5); return `${d.slice(5).replace("-", ".")} (${WD[new Date(d + "T12:00:00Z").getUTCDay()]})<small>${diff === 0 ? "오늘" : diff > 0 ? `D-${diff}` : ""}</small>`; }
  function tlRow(x) { const c = catOf(x), k = kindOf(x); return `<button class="tl-item" data-id="${esc(x.id)}"><span class="ti${x.image ? " has-img" : ""}" style="background:${GR[c]}"><span class="mono">${mono(x)}</span>${img(x.image, 100)}</span><span><b><span class="tl-kind ${k[1]}">${k[0]}</span>${esc(x.game || x.title)}</b><small>${esc(x.game ? x.title : x.summary || "")}</small><small>${esc(RGN[x.region] || x.region)} · ${esc(x.src)}</small></span></button>`; }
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
    const items = FEED.items.filter((x) => catOf(x) === "new" || x.cbt);
    let body = "";
    if (ST.newSeg === "plan") {
      const up = items.filter((x) => x.event_date && x.event_date >= today).sort((a, b) => a.event_date.localeCompare(b.event_date));
      let h = "", last = "";
      for (const x of up) { if (x.event_date !== last) { h += `<div class="tl-day">${dayLabel(x.event_date, today)}</div>`; last = x.event_date; } h += tlRow(x); }
      body = h ? `<div class="tl">${h}</div>` : empty("다가오는 일정이 없어요", "출시·테스트 날짜가 잡히면 여기에 쌓입니다");
    } else if (ST.newSeg === "news") {
      const rest = items.filter((x) => !(x.event_date && x.event_date >= today));
      let h = "", last = "";
      for (const x of rest.slice(0, 60)) { const d = kstDate(new Date(x.published)); if (d !== last) { h += `<div class="tl-day past">${dayLabel(d, today)}</div>`; last = d; } h += tlRow(x); }
      body = h ? `<div class="tl">${h}</div>` : empty("신작 소식이 없어요", "");
    } else {
      const bili = FEED.ranks.bili_reserve || [];
      const tap = FEED.charts || [];
      body = `<div class="sub-h"><b>빌리빌리 예약 순위</b><small>2차원 태그만</small></div><div class="rank">${bili.map((g, i) => chinaRow(g, i, "bilibili")).join("") || empty("데이터 없음", "")}</div>
        <div class="sub-h"><b>TapTap 예약 순위</b><small>2차원 태그만</small></div><div class="rank">${tap.map((g, i) => chinaRow(g, i, "TapTap")).join("") || empty("데이터 없음", "")}</div>`;
    }
    return `<div class="ph"><h2>NEW GAME<small>신작 · 테스트 · 사전등록</small></h2></div>${seg("newSeg", [["plan", "다가오는 일정"], ["news", "신작 소식"], ["rank", "중국 예약 순위"]], ST.newSeg)}${body}`;
  };

  function slotRow(a) {
    return `<a class="slot" href="${esc(a.url)}" target="_blank" rel="noopener"><span class="tm">${esc(a.time || "")}</span><span class="cv has-img">${img(a.image, 60)}</span>
      <span><b>${esc(nm(a))}</b><small>${a.next_ep ? `${a.next_ep}화 · ` : ""}${esc(a.studio || "")}</small></span></a>`;
  }
  function acard(a) {
    const d = a.date || "", when = !d ? "미정" : d.length === 10 ? d.slice(5).replace("-", ".") : d.length === 7 ? `${d.slice(0, 4)}.${d.slice(5)}` : d;
    return `<a class="acard" href="${esc(a.url)}" target="_blank" rel="noopener"><span class="acover has-img">${img(a.cover || a.image, 150)}<span class="when">${esc(when)}</span></span><b>${esc(nm(a))}</b><small>${esc([a.kind, a.studio].filter(Boolean).join(" · "))}</small></a>`;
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
      body = r.length ? `<a class="rk-hero" href="${esc(r[0].url)}" target="_blank" rel="noopener">${img(r[0].image, 0)}<span class="t"><em>1</em><b>${esc(nm(r[0]))}</b><small>${esc(r[0].studio)}${r[0].score ? ` · 평점 ${r[0].score}` : ""}</small></span></a>
        <div class="rank">${r.slice(1).map((a) => `<a class="rk-row" href="${esc(a.url)}" target="_blank" rel="noopener"><span class="no">${a.rank}</span><span class="cv has-img">${img(a.image, 60)}</span><span><b>${esc(nm(a))}</b><small>${esc(a.title_ko ? a.title : "")}</small><small>${esc(a.studio)}${a.score ? ` · 평점 ${a.score}` : ""}</small></span></a>`).join("")}</div>
        <p class="updated">${esc(FEED.ranks.season_name || "")} 화제도 순위 (AniList)</p>` : empty("순위 데이터가 없어요", "");
    } else if (ST.aniSeg === "new") {
      const A = FEED.anime || [], today = kstDate();
      const tv = A.filter((a) => a.type === "anime" && a.date && a.date.length === 10 && a.date >= today).sort((p, q) => (p.date + (p.time || "")).localeCompare(q.date + (q.time || "")));
      const later = A.filter((a) => a.type === "anime" && (!a.date || a.date.length < 10)).sort((p, q) => (q.popularity || 0) - (p.popularity || 0)).slice(0, 18);
      let h = "", last = "";
      for (const a of tv) { if (a.date !== last) { h += `<div class="tl-day">${dayLabel(a.date, today)}</div>`; last = a.date; } h += `<a class="tl-item" href="${esc(a.url)}" target="_blank" rel="noopener"><span class="ti has-img" style="background:${GR.ani}"><span class="mono">${esc((nm(a)[0] || "A"))}</span>${img(a.cover || a.image, 80)}</span><span><b><span class="tl-kind k-launch">${esc(a.time || "방영")}</span>${esc(nm(a))}</b><small>${esc(a.title_ko ? a.title : "")}</small><small>${esc([a.kind, a.studio].filter(Boolean).join(" · "))}</small></span></a>`; }
      body = (h ? `<div class="sub-h"><b>일본 TV 첫 방영</b><small>しょぼいカレンダー</small></div><div class="tl">${h}</div>` : "") + (later.length ? `<div class="sub-h"><b>방영 예정 기대작</b></div><div class="agrid">${later.map(acard).join("")}</div>` : "") || empty("신작 정보가 없어요", "");
    } else {
      body = list(FEED.items.filter((x) => (ANIME_SRC.has(x.src) || (x.cat === "ani" && RX.anime.test((x.title_orig || "") + x.title))) && !RX.manga.test(x.title_orig || "")), card, 60);
    }
    return `<div class="ph"><h2>ANIME<small>인기 순위 · 신작 · 소식</small></h2></div>${seg("aniSeg", [["rank", "인기 순위"], ["new", "신작"], ["news", "소식"]], ST.aniSeg)}${body}`;
  };

  function oriconRow(m) {
    return `<a class="rk-row" href="${esc(m.url)}" target="_blank" rel="noopener"><span class="no">${m.rank}</span><span class="cv has-img">${img(m.image, 60)}</span><span><b>${esc(nm(m))}</b><small>${esc(m.title_ko ? m.title : "")}</small><small>${esc([m.author, m.publisher].filter(Boolean).join(" · "))}</small>${m.sales ? `<span class="hl">추정 ${esc(m.sales)}</span>` : ""}</span></a>`;
  }
  PAGES.manga = () => {
    let body = "";
    if (ST.mangaSeg === "rank") {
      const r = FEED.ranks.manga_oricon || [];
      body = r.length ? `<a class="rk-hero" href="${esc(r[0].url)}" target="_blank" rel="noopener" style="aspect-ratio:3/2">${img(r[0].image, 0)}<span class="t"><em>1</em><b>${esc(nm(r[0]))}</b><small>${esc([r[0].author, r[0].publisher, r[0].sales].filter(Boolean).join(" · "))}</small></span></a>
        <div class="rank">${r.slice(1).map(oriconRow).join("")}</div><p class="updated">오리콘 주간 코믹 판매 순위 · ${esc(r[0].period || "")}</p>` : empty("순위 데이터가 없어요", "");
    } else if (ST.mangaSeg === "new") {
      const m = (FEED.anime || []).filter((a) => a.type === "manga").sort((p, q) => (q.popularity || 0) - (p.popularity || 0)).slice(0, 30);
      body = m.length ? `<div class="agrid">${m.map(acard).join("")}</div><p class="updated">최근 연재 시작한 일본 만화 (AniList 인기순)</p>` : empty("신작 만화 정보가 없어요", "");
    } else {
      body = list(FEED.items.filter((x) => RX.manga.test((x.title_orig || "") + " " + x.title) && !x.goods), card, 60);
    }
    return `<div class="ph"><h2>MANGA<small>판매 순위 · 신작 · 소식</small></h2></div>${seg("mangaSeg", [["rank", "판매 순위"], ["new", "신작 연재"], ["news", "소식"]], ST.mangaSeg)}${body}`;
  };

  const MAKERS = [["all", "전체"], ["gsc", "굿스마일"], ["koto", "코토부키야"], ["alter", "알터"], ["mf", "맥스팩토리"], ["prize", "프라이즈"], ["kuji", "제일복권"], ["anx", "애니플렉스"], ["game", "게임 공식"]];
  const MK_RX = { gsc: /グッドスマイル|グッスマ|ねんどろいど|POP UP PARADE|굿스마일|넨도로이드/i, koto: /コトブキヤ|壽屋|코토부키야/i, alter: /アルター|ALTER|알터/i, mf: /マックスファクトリー|figma|맥스팩토리/i,
    prize: /プライズ|セガ|タイトー|フリュー|FuRyu|バンダイスピリッツ|프라이즈/i, kuji: /一番くじ|くじ|제일복권/i, anx: /ANIPLEX|アニプレックス|애니플렉스/i };
  PAGES.goods = () => {
    let arr = FEED.items.filter((x) => x.goods);
    if (ST.goodsMk === "game") arr = arr.filter((x) => x.game);
    else if (ST.goodsMk !== "all") arr = arr.filter((x) => MK_RX[ST.goodsMk].test((x.title_orig || "") + " " + x.title + " " + x.src));
    return `<div class="ph"><h2>GOODS<small>굿즈 · 피규어 · 프라이즈</small></h2><span class="count">${arr.length}건</span></div>${chips("goodsMk", MAKERS, ST.goodsMk)}
      ${arr.length ? `<div class="ggrid">${arr.slice(0, 80).map(gcard).join("")}</div>` : empty("해당 굿즈가 없어요", "다른 제작사를 골라보세요")}`;
  };

  PAGES.collab = () => {
    let arr = FEED.items.filter((x) => x.collab);
    const cnt = (r) => FEED.items.filter((x) => x.collab && x.region === r).length;
    if (ST.colRg !== "all") arr = arr.filter((x) => x.region === ST.colRg);
    return `<div class="ph"><h2>COLLAB<small>콜라보 · 카페 · 팝업</small></h2><span class="count">${arr.length}건</span></div>
      ${chips("colRg", [["all", "전체"], ...["KR", "JP", "CN", "TW", "US"].map((r) => [r, `${RGN[r]} ${cnt(r)}`])], ST.colRg)}${list(arr, card, 60)}`;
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
  $("#menuNav").innerHTML = CHANNELS.map(([k, l], i) => `<button data-goch="${k}"><b>${k.toUpperCase()}</b><small>${l}</small></button><span class="sep"></span>`).join("") +
    `<button data-sheet="calendar"><b>CALENDAR</b><small>캘린더</small></button><span class="sep"></span><button data-sheet="issue"><b>ISSUE</b><small>이슈</small></button><span class="sep"></span><button data-sheet="prefs"><b>SETTING</b><small>설정</small></button>`;
  let curIdx = 0;
  function renderPage(k) { const el = $("#pg-" + k); if (el) el.innerHTML = PAGES[k](); if (k === "home") startBanner(); }
  function renderAll() { CHANNELS.forEach(([k]) => renderPage(k)); renderIssue(); renderCal(); updateMeta(); }
  function setActive(i) {
    curIdx = i;
    $$("#chanbar button").forEach((b, j) => b.setAttribute("aria-current", j === i));
    const b = $$("#chanbar button")[i], ind = $("#ind");
    if (b) { ind.style.width = b.offsetWidth - 16 + "px"; ind.style.transform = `translateX(${b.offsetLeft + 8}px)`; b.scrollIntoView({ inline: "center", block: "nearest", behavior: "smooth" }); }
    if (location.hash !== "#" + CHANNELS[i][0]) history.replaceState(null, "", "#" + CHANNELS[i][0]);
    $$(".dk").forEach((d) => d.classList.toggle("on", d.dataset.sheet === "home" && i === 0));
  }
  function goCh(key, smooth = true) {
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
  $("#menuBtn").onclick = () => menu.classList.add("on");
  $("#menuClose").onclick = closeMenu;
  document.addEventListener("click", (e) => {
    const t = e.target;
    const ch = t.closest("[data-ch]"); if (ch) { goCh(CHANNELS[+ch.dataset.ch][0]); return; }
    const gc = t.closest("[data-goch]"); if (gc) { closeMenu(); closeSheets(); goCh(gc.dataset.goch); return; }
    const sh = t.closest("[data-sheet]"); if (sh) { openSheet(sh.dataset.sheet); return; }
    if (t.closest("[data-close-sheet]")) { closeSheets(); return; }
    const sg = t.closest(".segs button"); if (sg) { const id = sg.parentElement.dataset.seg; ST[id] = sg.dataset.v; rerenderOwner(sg); return; }
    const cp = t.closest(".chips button"); if (cp) { const id = cp.parentElement.dataset.chip; ST[id] = cp.dataset.v; rerenderOwner(cp); return; }
    const wk = t.closest("[data-wk] button"); if (wk) { ST.wday = +wk.dataset.v; rerenderOwner(wk); return; }
    const gt = t.closest("[data-game]"); if (gt) { openGame(gt.dataset.game); return; }
    if (t.closest("[data-goch-game]")) { ST.gameView = "bygame"; renderPage("game"); goCh("game"); return; }
    if (t.closest("#followBtn")) { toggleFollow(CUR_GAME); return; }
    if (t.closest("#readAll")) { FEED.items.forEach((x) => isNew(x) && markRead(x.id)); renderAll(); toast("모두 읽음 처리했어요"); return; }
    if (t.closest("#bellBtn2")) { $("#bellBtn").click(); return; }
    if (t.closest("#searchBtn")) { openSearch(); return; }
    if (t.closest("#popShare")) { sharePop(); return; }
    const pg = t.closest("#popGame"); if (pg) { const g = pg.dataset.g; closePop(); openGame(g); return; }
    const bd = t.closest("[data-b]"); if (bd) { showSlide(+bd.dataset.b); restartBanner(); return; }
    const c = t.closest("[data-id]"); if (c && c.dataset.id) { const x = FEED.items.find((i) => i.id === c.dataset.id); if (x) openNews(x); return; }
    const v = t.closest("[data-v]"); if (v && v.classList.contains("vf")) { openVid(FEED.videos[+v.dataset.v]); return; }
    if (t.closest("[data-close]") || t === pop) closePop();
  });
  function rerenderOwner(el) { const p = el.closest(".page"); if (!p) return; const k = p.dataset.page; const top = p.scrollTop; renderPage(k); p.scrollTop = Math.min(top, p.scrollHeight); }
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") { closePop(); closeMenu(); closeVid(); closeSheets(); } });

  // ---------- detail popup ----------
  function openNews(x) {
    const c = catOf(x);
    pop.style.setProperty("--cat", CAT[c][2]);
    $("#popTitle").textContent = x.title; $("#popSum").textContent = x.summary || "";
    $("#popCat").textContent = CAT[c][0]; $("#popSrc").textContent = `${x.src} · ${ago(x.published)}`;
    $("#popRegion").textContent = RGN[x.region] || x.region;
    $("#popPts").innerHTML = (x.points || []).map((p) => `<li>${esc(p)}</li>`).join(""); $("#popPtsLbl").hidden = !(x.points || []).length;
    $("#popMeta").innerHTML = `${tag(c)}<span class="rg">${esc(x.region)}</span>${ico(x.domain)}${esc(x.src)}${x.game ? " · " + esc(x.game) : ""}`;
    $("#popMedia").innerHTML = x.image ? `<div class="popimg has-img">${img(x.image, 200)}</div>` : "";
    $("#popLink").href = x.url;
    $("#popOrig").textContent = x.title_orig ? "원문: " + x.title_orig : ""; $("#popOrig").hidden = !x.title_orig;
    const ask = `다음 기사를 한국어로 읽기 쉽게 요약해줘. 핵심 3줄, 날짜·보상·플랫폼 같은 구체 정보, 서브컬쳐 팬 입장에서 중요한 점 순서로.\n제목: ${x.title_orig || x.title}\n링크: ${x.url}`;
    $("#popClaude").href = "https://claude.ai/new?q=" + encodeURIComponent(ask);
    POP_X = x; markRead(x.id); $$(`[data-id="${CSS.escape(x.id)}"]`).forEach((el) => el.classList.add("read"));
    const rel = x.game ? FEED.items.filter((y) => y.game === x.game && y.id !== x.id && !y.goods).slice(0, 3) : [];
    $("#popRel").innerHTML = rel.length ? `<span class="lbl">같은 게임 소식</span>${rel.map(mini).join("")}` : "";
    $("#popGame").hidden = !x.game || ANIME_IPS.has(x.game); $("#popGame").dataset.g = x.game || ""; $("#popGame").textContent = `${x.game || ""} 전체 보기 →`;
    pop.classList.add("on");
  }
  let POP_X = null;
  async function sharePop() {
    const x = POP_X; if (!x) return;
    try { if (navigator.share) { await navigator.share({ title: x.title, text: x.summary || x.title, url: x.url }); return; } } catch (e) { return; }
    try { await navigator.clipboard.writeText(`${x.title}\n${x.url}`); toast("제목과 링크를 복사했어요"); } catch (e) { toast("복사하지 못했어요"); }
  }
  function closePop() { pop.classList.remove("on"); $("#popMedia").innerHTML = ""; }
  function openVid(v) {
    if (!v) return;
    $("#vframe").innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(v.id)}?playsinline=1&autoplay=1&rel=0" title="${esc(v.title)}" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>`;
    $("#vtitle").textContent = v.title; $("#vch").textContent = `${v.ch} · ${ago(v.published)}`;
    $("#vyt").href = `https://www.youtube.com/watch?v=${encodeURIComponent(v.id)}`;
    $("#vpop").classList.add("on");
  }
  function closeVid() { $("#vpop").classList.remove("on"); $("#vframe").innerHTML = ""; }
  $("#vclose").onclick = closeVid;
  $("#vpop").addEventListener("click", (e) => { if (e.target.id === "vpop") closeVid(); });

  // ---------- banner ----------
  let bTimer = null, bIdx = 0;
  function showSlide(i) { const s = $$("#pickList .bslide"); if (!s.length) return; bIdx = (i + s.length) % s.length; s.forEach((el, k) => el.classList.toggle("on", k === bIdx)); $$("#bdots button").forEach((el, k) => el.classList.toggle("on", k === bIdx)); }
  function startBanner() { clearInterval(bTimer); bIdx = 0; bTimer = setInterval(() => showSlide(bIdx + 1), 5000); }
  function restartBanner() { clearInterval(bTimer); bTimer = setInterval(() => showSlide(bIdx + 1), 5000); }

  // ---------- search ----------
  function openSearch() { closeMenu(); closeSheets(); $("#sp-search").classList.add("on"); const f = $("#qField"); f.value = ""; runSearch(""); setTimeout(() => f.focus(), 250); }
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
    $("#issueList").innerHTML = arr.length ? arr.slice(0, 50).map(card).join("") : empty("이슈가 없어요", "논란·매출·업계 소식이 생기면 모입니다");
  }
  let cy, cm, sel;
  function events() {
    const ev = {};
    for (const x of FEED.items) if (x.event_date) (ev[x.event_date] = ev[x.event_date] || []).push(x);
    for (const a of FEED.anime || []) if (a.type === "anime" && a.date && a.date.length === 10) (ev[a.date] = ev[a.date] || []).push({ id: "", cat: "ani", title: nm(a), game: nm(a), event_label: `${a.kind} 첫 방영${a.time ? " " + a.time : ""}` });
    return ev;
  }
  function renderCal() {
    const EV = events(); $("#calTitle").textContent = `${cy}.${String(cm + 1).padStart(2, "0")}`;
    const first = new Date(cy, cm, 1).getDay(), days = new Date(cy, cm + 1, 0).getDate(), prev = new Date(cy, cm, 0).getDate(), today = kstDate();
    let h = WD.map((d) => `<span class="wd">${d}</span>`).join("");
    for (let i = 0; i < first; i++) h += `<span class="day mute">${prev - first + 1 + i}</span>`;
    for (let d = 1; d <= days; d++) {
      const k = `${cy}-${String(cm + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`, ev = EV[k] || [];
      h += `<button class="day${k === today ? " today" : ""}" data-k="${k}" aria-pressed="${k === sel}">${d}<span class="dots">${ev.slice(0, 3).map((e) => `<i style="background:${CAT[catOf(e)][2]}"></i>`).join("")}</span></button>`;
    }
    $("#calGrid").innerHTML = h;
    const up = Object.keys(EV).filter((k) => k >= sel).sort().slice(0, 14);
    $("#evList").innerHTML = up.length ? up.map((k) => EV[k].map((e) => `<button class="ev" data-id="${esc(e.id)}" style="text-align:left;width:100%"><span class="chip" style="background:${CAT[catOf(e)][2]}">${k.slice(5).replace("-", ".")}</span><div><b>${esc(e.event_label || e.title)}</b><small>${esc(e.game || e.title)}</small></div></button>`).join("")).join("") : '<p class="updated">이후 일정이 없습니다</p>';
  }
  $("#calGrid").addEventListener("click", (e) => { const b = e.target.closest("button.day"); if (!b) return; e.stopPropagation(); sel = b.dataset.k; renderCal(); });
  $("#calPrev").onclick = () => { cm--; if (cm < 0) { cm = 11; cy--; } renderCal(); };
  $("#calNext").onclick = () => { cm++; if (cm > 11) { cm = 0; cy++; } renderCal(); };
  { const n = new Date(); cy = n.getFullYear(); cm = n.getMonth(); sel = kstDate(); }

  function updateMeta() {
    const up = FEED.updated_at ? new Date(FEED.updated_at) : null;
    $("#updLabel").textContent = up ? `${String(up.getHours()).padStart(2, "0")}:${String(up.getMinutes()).padStart(2, "0")} 업데이트` : "";
    const hot = FEED.items.filter((x) => x.importance >= 3 && new Date(x.published) > Date.now() - 24 * 3600e3).length;
    $("#bellBtn .bang").textContent = hot; $("#bellBtn .bang").hidden = !hot;
    $("#dataInfo").textContent = FEED.updated_at ? `마지막 수집: ${new Date(FEED.updated_at).toLocaleString("ko-KR")} · 소식 ${FEED.items.length}건` : "아직 수집 전";
  }
  $("#bellBtn").onclick = () => {
    const arr = FEED.items.filter((x) => x.importance >= 3 && new Date(x.published) > Date.now() - 48 * 3600e3);
    $("#hotList").innerHTML = arr.length ? arr.map(card).join("") : empty("최근 이틀간 중요 소식이 없어요", "");
    openSheet("hot");
  };

  async function load() {
    try {
      const r = await fetch("data/feed.json?ts=" + Date.now(), { cache: "no-store" });
      if (!r.ok) throw new Error(r.status);
      FEED = Object.assign({ items: [], videos: [], charts: [], briefing: [], anime: [], ranks: {} }, await r.json());
      ANIME_IPS = new Set(FEED.anime_ips || []);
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
  $("#collectBtn").onclick = collect; $("#menuCollect").onclick = collect;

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

  // ---------- boot ----------
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
  renderAll();
  const WANT = (location.hash.slice(1) || "home").replace(/[^a-z]/g, "") || "home";
  requestAnimationFrame(() => goCh(WANT, false));
  load().then(() => requestAnimationFrame(() => goCh(CHANNELS[curIdx] && curIdx ? CHANNELS[curIdx][0] : WANT, false)));
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") load(); });
  setTimeout(() => { const s = $("#splash"); if (s) s.remove(); }, 2400);
})();
