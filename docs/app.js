/* 오타쿠news app */
(function () {
  "use strict";
  const REPO = "Korrieau/otaku-news";
  const $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} },
  };

  // ---------- decorative assets (same as design) ----------
  const enc = (s) => "url(\"data:image/svg+xml," + encodeURIComponent(s) + "\")";
  const rs = document.documentElement.style;
  rs.setProperty("--pat", enc(`<svg xmlns='http://www.w3.org/2000/svg' width='220' height='220'><g fill='white' fill-opacity='.18' font-family='Poppins,sans-serif' font-weight='900'><text x='6' y='40' font-size='26'>OTAKU</text><text x='118' y='150' font-size='26'>news</text></g><g fill='white' fill-opacity='.22'><path d='M180 30c.4 3 2 5.4 6 6.6-4 1.2-5.6 3.6-6 6.6-.4-3-2-5.4-6-6.6 4-1.2 5.6-3.6 6-6.6z'/><path d='M40 160c.5 4 2.6 7 8 8.6-5.4 1.6-7.5 4.6-8 8.6-.5-4-2.6-7-8-8.6 5.4-1.6 7.5-4.6 8-8.6z'/><circle cx='110' cy='90' r='3'/><circle cx='200' cy='200' r='2.5'/></g></svg>`));
  rs.setProperty("--pat2", enc(`<svg xmlns='http://www.w3.org/2000/svg' width='200' height='110'><g fill='white' fill-opacity='.13' font-family='Poppins,sans-serif' font-weight='900' font-size='22'><text x='8' y='34'>OTAKU news</text><text x='-92' y='88'>OTAKU news</text><text x='108' y='88'>OTAKU news</text></g></svg>`));
  rs.setProperty("--wavemask", enc(`<svg xmlns='http://www.w3.org/2000/svg' width='400' height='34' viewBox='0 0 400 34'><path d='M0 18 C50 4 100 4 150 18 S250 32 300 18 S350 4 400 18 V34 H0Z'/></svg>`));
  rs.setProperty("--wavehead", enc(`<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 400 110' preserveAspectRatio='none'><path d='M0 0H400V40C330 70 290 30 220 62S90 96 0 80Z'/></svg>`));
  rs.setProperty("--clouds", enc(`<svg xmlns='http://www.w3.org/2000/svg' width='360' height='360'><g fill='white' fill-opacity='.55'><ellipse cx='70' cy='80' rx='60' ry='22'/><ellipse cx='100' cy='66' rx='34' ry='24'/><ellipse cx='270' cy='240' rx='70' ry='24'/><ellipse cx='240' cy='222' rx='36' ry='26'/></g></svg>`));
  rs.setProperty("--wipemask", enc(`<svg xmlns='http://www.w3.org/2000/svg' width='120' height='400' viewBox='0 0 120 400' preserveAspectRatio='none'><path d='M0 0H60C120 50 0 100 60 150S120 250 60 300 0 350 60 400H0Z'/></svg>`));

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

  let FEED = { items: [], videos: [], charts: [], briefing: [] };
  let curCat = "all", curRg = "all", newsLimit = 40, cbtTab = "news", goodsTab = "all";

  // ---------- helpers ----------
  function ago(iso) {
    const s = (Date.now() - new Date(iso).getTime()) / 1000;
    if (s < 3600) return Math.max(1, Math.round(s / 60)) + "분 전";
    if (s < 86400) return Math.round(s / 3600) + "시간 전";
    return Math.round(s / 86400) + "일 전";
  }
  const kstDate = (d = new Date()) => new Date(d.getTime() + 9 * 3600e3).toISOString().slice(0, 10);
  function mono(x) {
    const t = (x.game || x.src || "N").replace(/[^\p{L}\p{N}]/gu, "");
    return esc(t.slice(0, /[A-Za-z]/.test(t[0]) ? 2 : 1).toUpperCase());
  }
  // min = smallest acceptable natural width; smaller images look blurry when enlarged, so they fall back to the color tile
  const img = (src, min = 0, alt2 = "") => src ? `<img src="${esc(src)}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" data-fb data-min="${min}"${alt2 ? ` data-alt="${esc(alt2)}"` : ""}>` : "";
  const ico = (d) => d ? `<img class="srcico" src="icons/src/${esc(d)}.png" alt="" loading="lazy" data-fb>` : "";
  const ribbon = (c) => `<span class="ribbon ${CAT[c][1]}"><span>${CAT[c][0]}</span></span>`;
  const tag = (c) => `<span class="tag ${CAT[c][1]}"><span>${CAT[c][0]}</span></span>`;
  // broken image -> fall back to gradient tile
  function dropImg(t) { t.parentElement && t.parentElement.classList.remove("has-img"); t.remove(); }
  document.addEventListener("error", (e) => {
    const t = e.target;
    if (t.tagName !== "IMG" || !t.hasAttribute("data-fb")) return;
    if (t.dataset.alt) { const a = t.dataset.alt; t.removeAttribute("data-alt"); t.src = a; return; }
    dropImg(t);
  }, true);
  document.addEventListener("load", (e) => {
    const t = e.target;
    if (t.tagName === "IMG" && t.hasAttribute("data-fb") && t.naturalWidth < (+t.dataset.min || 0)) dropImg(t);
  }, true);

  // ---------- render ----------
  function card(x, i) {
    const c = catOf(x);
    return `<button class="card rise" data-id="${esc(x.id)}" style="animation-delay:${Math.min(i, 10) * 0.03}s">
      <div class="sq${x.image ? " has-img" : ""}" style="background:${GR[c]}"><span class="mono">${mono(x)}</span>${img(x.image, 120)}</div>
      <div class="tx"><div class="meta">${tag(c)}<span class="rg">${esc(x.region)}</span>${ico(x.domain)}${esc(x.src)} · ${ago(x.published)}</div>
      <h3>${esc(x.title)}</h3><p>${esc(x.summary || "")}</p></div>${x.importance >= 3 ? '<span class="hot">!</span>' : ""}</button>`;
  }
  function pickCard(x) {
    const c = catOf(x);
    return `<button class="pick" data-id="${esc(x.id)}">${ribbon(c)}<div class="thumb${x.image ? " has-img" : ""}" style="background:${GR[c]}"><span class="mono">${mono(x)}</span>${img(x.image)}</div>
      <div class="body"><div class="meta"><span class="rg">${esc(x.region)}</span>${ico(x.domain)}${esc(x.src)} · ${ago(x.published)}${x.importance >= 3 ? '<span class="hot" style="margin-left:auto;position:static">!</span>' : ""}</div>
      <h3>${esc(x.title)}</h3><p>${esc(x.summary || "")}</p></div></button>`;
  }
  const empty = (t, s) => `<div class="empty"><b>${t}</b>${s}</div>`;

  function renderHome() {
    const it = FEED.items;
    const d = new Date();
    const wd = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"][d.getDay()];
    const up = FEED.updated_at ? new Date(FEED.updated_at) : null;
    $("#today").innerHTML = `TODAY<b>${String(d.getMonth() + 1).padStart(2, "0")}.${String(d.getDate()).padStart(2, "0")} ${wd}</b>${up ? `${String(up.getHours()).padStart(2, "0")}:${String(up.getMinutes()).padStart(2, "0")} 업데이트` : "아직 수집 전"}`;
    $("#brief").innerHTML = (FEED.briefing || []).length ? FEED.briefing.map((x) => `<li><i></i>${esc(x)}</li>`).join("") : "<li><i></i>첫 수집이 끝나면 여기에 오늘의 핵심 3줄이 나옵니다</li>";
    const since = Date.now() - 48 * 3600e3;
    let picks = it.filter((x) => x.importance >= 2 && new Date(x.published) > since).sort((a, b) => b.importance - a.importance || (b.published > a.published ? 1 : -1)).slice(0, 6);
    if (picks.length < 3) picks = [...it].sort((a, b) => (b.importance || 0) - (a.importance || 0)).slice(0, 6);
    picks = [...picks.filter((x) => x.image), ...picks.filter((x) => !x.image)].slice(0, 6);
    $("#pickList").innerHTML = picks.length ? picks.map((x, i) => {
      const c = catOf(x);
      return `<button class="bslide${i ? "" : " on"}" data-id="${esc(x.id)}" style="background:${GR[c]}"><span class="mono">${mono(x)}</span>${img(x.image, 360)}<span class="bshade"></span>${ribbon(c)}
        <span class="btxt"><span class="meta">${esc(RGN[x.region] || x.region)} · ${esc(x.src)} · ${ago(x.published)}</span><h3>${esc(x.title)}</h3></span></button>`;
    }).join("") : empty("아직 소식이 없어요", "수집이 끝나면 채워집니다");
    $("#bdots").innerHTML = picks.map((_, i) => `<button class="${i ? "" : "on"}" data-b="${i}" aria-label="${i + 1}번 소식"></button>`).join("");
    startBanner();
    $("#homeList").innerHTML = it.slice(0, 5).map(card).join("");
    const nw = FEED.items.filter((x) => catOf(x) === "new").slice(0, 3);
    $("#homeCbt").innerHTML = nw.length ? nw.map(card).join("") : (FEED.charts[0] ? chartRow(FEED.charts[0]) : "");
    const ht = $$(".tab")[1].querySelector(".bang");
    const fresh = it.filter((x) => new Date(x.published) > Date.now() - 24 * 3600e3).length;
    ht.textContent = fresh > 99 ? "99+" : fresh; ht.hidden = !fresh;
    const hot = it.filter((x) => x.importance >= 3 && new Date(x.published) > Date.now() - 24 * 3600e3).length;
    $("#bellBtn .bang").textContent = hot; $("#bellBtn .bang").hidden = !hot;
  }

  function renderNews() {
    const list = FEED.items.filter((x) => (curCat === "all" || catOf(x) === curCat) && (curRg === "all" || x.region === curRg));
    $("#newsList").innerHTML = list.length ? list.slice(0, newsLimit).map(card).join("") + (list.length > newsLimit ? `<button class="btn sub" id="moreNews">더 보기 (${list.length - newsLimit})</button>` : "") : empty("해당 소식이 없어요", "다른 필터를 골라보세요");
  }

  function chartRow(g) {
    return `<a class="chart rise" href="${esc(g.url)}" target="_blank" rel="noopener"><span class="rk">${g.rank}</span><img class="ic" src="${esc(g.icon)}" alt="" loading="lazy" referrerpolicy="no-referrer" data-fb>
      <div><b>${esc(g.title_ko ? `${g.title_ko}` : g.title)}</b><small>${esc(g.title_ko ? g.title + " · " : "")}${esc((g.tags || []).join(" · "))}</small><span class="num">예약 ${Number(g.reserve || 0).toLocaleString("ko-KR")}명</span></div></a>`;
  }
  function renderCbt() {
    $$("#cbtTabs button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.t === cbtTab));
    if (cbtTab === "anime") { renderAnime(); return; }
    if (cbtTab === "chart") {
      $("#cbtList").innerHTML = FEED.charts.length ? `<div class="charts">${FEED.charts.map(chartRow).join("")}</div><p class="updated">TapTap 예약 순위 중 2차원 태그 게임만 표시</p>` : empty("순위 데이터가 없어요", "다음 수집 때 다시 시도합니다");
      return;
    }
    const list = cbtTab === "test" ? FEED.items.filter((x) => x.cbt) : FEED.items.filter((x) => catOf(x) === "new" || x.cbt);
    if (!list.length) { $("#cbtList").innerHTML = empty(cbtTab === "test" ? "테스트 소식이 아직 없어요" : "신작 소식이 아직 없어요", "새 소식이 들어오면 여기에 모입니다"); return; }
    const today = kstDate();
    const kindOf = (x) => { const l = (x.event_label || "") + " " + x.title; return /출시|정식|launch/i.test(l) ? ["출시", "k-launch"] : /테스트|CBT|베타/i.test(l) || x.cbt ? ["테스트", "k-test"] : /사전/.test(l) ? ["사전등록", "k-pre"] : /업데이트/.test(l) ? ["업데이트", "k-upd"] : ["소식", "k-etc"]; };
    const up = list.filter((x) => x.event_date && x.event_date >= today).sort((p, q) => p.event_date.localeCompare(q.event_date));
    const rest = list.filter((x) => !(x.event_date && x.event_date >= today));
    const wd = ["일", "월", "화", "수", "목", "금", "토"];
    const dayLabel = (d) => { const t = new Date(d + "T00:00:00+09:00"); const diff = Math.round((t - new Date(today + "T00:00:00+09:00")) / 864e5); return `${d.slice(5).replace("-", ".")} (${wd[t.getDay()]})<small>${diff === 0 ? "오늘" : diff > 0 ? `D-${diff}` : ""}</small>`; };
    const row = (x) => { const c = catOf(x), k = kindOf(x); return `<button class="tl-item" data-id="${esc(x.id)}"><span class="ti${x.image ? " has-img" : ""}" style="background:${GR[c]}"><span class="mono">${mono(x)}</span>${img(x.image, 100)}</span>
      <span><b><span class="tl-kind ${k[1]}">${k[0]}</span>${esc(x.game || x.title)}</b><small>${esc(x.game ? x.title : x.summary || "")}</small><small>${esc(RGN[x.region] || x.region)} · ${esc(x.src)}</small></span></button>`; };
    let h = "";
    if (up.length) {
      h += '<div class="sec" style="margin-top:18px"><h2 style="font-size:17px">UPCOMING<small>다가오는 일정</small></h2></div><div class="tl">';
      let last = "";
      for (const x of up) { if (x.event_date !== last) { h += `<div class="tl-day">${dayLabel(x.event_date)}</div>`; last = x.event_date; } h += row(x); }
      h += "</div>";
    }
    if (rest.length) {
      h += '<div class="sec" style="margin-top:22px"><h2 style="font-size:17px">LATEST<small>최근 신작 소식</small></h2></div><div class="tl">';
      let last = "";
      for (const x of rest.slice(0, 50)) { const d = kstDate(new Date(x.published)); if (d !== last) { h += `<div class="tl-day past">${dayLabel(d)}</div>`; last = d; } h += row(x); }
      h += "</div>";
    }
    $("#cbtList").innerHTML = h;
  }

  const aname = (a) => a.title_ko || a.title;
  const aWhen = (d) => !d ? "미정" : d.length === 10 ? d.slice(5).replace("-", ".") : d.length === 7 ? `${d.slice(0, 4)}.${d.slice(5)}` : d;
  function acard(a) {
    return `<a class="acard" href="${esc(a.url)}" target="_blank" rel="noopener"><span class="acover has-img">${img(a.cover || a.image, 150)}<span class="when">${esc(aWhen(a.date))}</span></span>
      <b>${esc(aname(a))}</b><small>${esc([a.kind, a.studio].filter(Boolean).join(" · "))}</small></a>`;
  }
  function renderAnime() {
    const A = FEED.anime || [], today = kstDate();
    const wd = ["일", "월", "화", "수", "목", "금", "토"];
    const tv = A.filter((a) => a.type === "anime" && a.date && a.date.length === 10 && a.date >= today).sort((p, q) => (p.date + (p.time || "")).localeCompare(q.date + (q.time || "")));
    const later = A.filter((a) => a.type === "anime" && (!a.date || a.date.length < 10) ).sort((p, q) => (q.popularity || 0) - (p.popularity || 0)).slice(0, 18);
    const airing = A.filter((a) => a.type === "anime" && a.src === "AniList" && a.date && a.date.length === 10 && a.date < today).sort((p, q) => (q.popularity || 0) - (p.popularity || 0)).slice(0, 12);
    const manga = A.filter((a) => a.type === "manga").sort((p, q) => (q.popularity || 0) - (p.popularity || 0)).slice(0, 18);
    const news = FEED.items.filter((x) => /アニメ化|放送決定|公開決定|新連載|連載開始|애니화|애니메이션화|신연재|动画化|定档|adaptation/i.test((x.title_orig || "") + " " + x.title)).slice(0, 20);
    let h = "";
    if (tv.length) {
      h += '<div class="sec" style="margin-top:18px"><h2 style="font-size:17px">ON AIR<small>일본 TV 신작 첫 방영</small></h2></div><div class="tl">';
      let last = "";
      for (const a of tv) {
        if (a.date !== last) { const t = new Date(a.date + "T00:00:00+09:00"); const diff = Math.round((t - new Date(today + "T00:00:00+09:00")) / 864e5); h += `<div class="tl-day">${a.date.slice(5).replace("-", ".")} (${wd[t.getDay()]})<small>${diff === 0 ? "오늘" : "D-" + diff}</small></div>`; last = a.date; }
        h += `<a class="tl-item" href="${esc(a.url)}" target="_blank" rel="noopener"><span class="ti has-img" style="background:${GR.ani}"><span class="mono">${esc((aname(a)[0] || "A"))}</span>${img(a.cover || a.image, 80)}</span>
          <span><b><span class="tl-kind k-launch">${esc(a.time || "방영")}</span>${esc(aname(a))}</b><small>${esc(a.title_ko ? a.title : "")}</small><small>${esc([a.kind, a.studio].filter(Boolean).join(" · "))}</small></span></a>`;
      }
      h += "</div>";
    }
    if (later.length) h += `<div class="sec" style="margin-top:22px"><h2 style="font-size:17px">COMING<small>방영 예정 기대작</small></h2></div><div class="agrid">${later.map(acard).join("")}</div>`;
    if (airing.length) h += `<div class="sec" style="margin-top:22px"><h2 style="font-size:17px">NEW SEASON<small>방영 중인 신작</small></h2></div><div class="agrid">${airing.map(acard).join("")}</div>`;
    if (manga.length) h += `<div class="sec" style="margin-top:22px"><h2 style="font-size:17px">MANGA<small>신작 만화</small></h2></div><div class="agrid">${manga.map(acard).join("")}</div>`;
    if (news.length) h += `<div class="sec" style="margin-top:22px"><h2 style="font-size:17px">NEWS<small>애니화 · 신연재 소식</small></h2></div><div class="list">${news.map(card).join("")}</div>`;
    $("#cbtList").innerHTML = h || empty("애니·만화 정보가 아직 없어요", "다음 수집 때 채워집니다");
  }

  function gcard(x, i) {
    const c = catOf(x);
    return `<button class="gcard rise" data-id="${esc(x.id)}" style="animation-delay:${Math.min(i, 10) * 0.03}s">
      <div class="gimg${x.image ? " has-img" : ""}" style="background:${GR[c] || GR.gds}"><span class="mono">${mono(x)}</span>${img(x.image, 200)}</div>
      <div class="meta">${ico(x.domain)}${esc(x.src)} · ${ago(x.published)}</div><h3>${esc(x.title)}</h3></button>`;
  }
  const isFig = (x) => /피규어|フィギュア|figure|ねんどろいど|넨도로이드|figma|プライズ|프라이즈|scale|스케일/i.test((x.title_orig || "") + " " + x.title);
  function renderGoods() {
    $$("#goodsTabs button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.t === goodsTab));
    let list = FEED.items.filter((x) => x.goods);
    if (goodsTab === "game") list = list.filter((x) => x.game);
    if (goodsTab === "fig") list = list.filter(isFig);
    $("#goodsList").innerHTML = list.length ? list.slice(0, 80).map(gcard).join("") : empty("굿즈 소식이 아직 없어요", "새 굿즈·피규어 소식이 들어오면 모입니다");
    $("#homeGoods").innerHTML = FEED.items.filter((x) => x.goods && x.image).slice(0, 4).map(gcard).join("");
  }
  function renderCollab() {
    const list = FEED.items.filter((x) => x.collab);
    $("#collabList").innerHTML = list.length ? list.slice(0, 60).map(card).join("") : empty("콜라보 소식이 아직 없어요", "콜라보·카페·팝업 소식이 들어오면 모입니다");
  }

  function renderIssue() {
    const list = FEED.items.filter((x) => catOf(x) === "iss").sort((a, b) => (b.importance || 0) - (a.importance || 0) || (b.published > a.published ? 1 : -1));
    $("#issueList").innerHTML = list.length ? list.slice(0, 40).map((x, i) => `<button class="issue rise" data-id="${esc(x.id)}" style="animation-delay:${Math.min(i, 8) * 0.04}s;width:100%">
      <div class="meta">${tag("iss")}<span class="rg">${esc(x.region)}</span>${ico(x.domain)}${esc(x.src)} · ${ago(x.published)}</div><h3>${esc(x.title)}</h3>
      <div class="temp">주목도<div class="bar"><i style="width:${25 + (x.importance || 0) * 25}%"></i></div>${["낮음", "보통", "높음", "매우 높음"][x.importance || 0]}</div>
      <p class="note">${esc(x.summary || "")}</p></button>`).join("") : empty("이슈가 없어요", "논란·매출·업계 소식이 생기면 모입니다");
  }

  function renderVideo() {
    $("#vidList").innerHTML = FEED.videos.length ? FEED.videos.map((v, i) => `<button class="vid rise" data-v="${i}" style="animation-delay:${Math.min(i, 8) * 0.03}s">
      <div class="vthumb has-img" style="background:${GR.upd}">${img(v.thumb, 0, v.thumb_fb || "")}<span class="play"><svg><use href="#i-play"/></svg></span></div>
      <h3>${esc(v.title)}</h3><small>${esc(v.ch)} · ${ago(v.published)}</small></button>`).join("") : empty("영상이 없어요", "공식 채널에 새 영상이 올라오면 모입니다");
  }

  // calendar
  let cy, cm, sel;
  function events() {
    const ev = {};
    for (const x of FEED.items) {
      if (!x.event_date) continue;
      (ev[x.event_date] = ev[x.event_date] || []).push(x);
    }
    for (const a of FEED.anime || []) {
      if (a.type !== "anime" || !a.date || a.date.length !== 10) continue;
      (ev[a.date] = ev[a.date] || []).push({ id: "", cat: "ani", title: a.title_ko || a.title, game: a.title_ko || a.title, event_label: `${a.kind} 첫 방영${a.time ? " " + a.time : ""}` });
    }
    return ev;
  }
  function renderCal() {
    const EV = events();
    $("#calTitle").textContent = `${cy}.${String(cm + 1).padStart(2, "0")}`;
    const first = new Date(cy, cm, 1).getDay(), days = new Date(cy, cm + 1, 0).getDate(), prev = new Date(cy, cm, 0).getDate();
    const today = kstDate();
    let h = ["일", "월", "화", "수", "목", "금", "토"].map((d) => `<span class="wd">${d}</span>`).join("");
    for (let i = 0; i < first; i++) h += `<span class="day mute">${prev - first + 1 + i}</span>`;
    for (let d = 1; d <= days; d++) {
      const k = `${cy}-${String(cm + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`, ev = EV[k] || [];
      h += `<button class="day${k === today ? " today" : ""}" data-k="${k}" aria-pressed="${k === sel}">${d}<span class="dots">${ev.slice(0, 3).map((e) => `<i style="background:${CAT[catOf(e)][2]}"></i>`).join("")}</span></button>`;
    }
    $("#calGrid").innerHTML = h;
    const up = Object.keys(EV).filter((k) => k >= sel).sort().slice(0, 12);
    $("#evList").innerHTML = up.length ? up.map((k) => EV[k].map((e) => `<button class="ev rise" data-id="${esc(e.id)}" style="text-align:left;width:100%"><span class="chip" style="background:${CAT[catOf(e)][2]}">${k.slice(5).replace("-", ".")}</span><div><b>${esc(e.event_label || e.title)}</b><small>${esc(e.game || e.title)}</small></div></button>`).join("")).join("") : '<p class="updated">이후 일정이 없습니다</p>';
  }

  function renderAll() {
    renderHome(); renderNews(); renderCbt(); renderGoods(); renderCollab(); renderIssue(); renderVideo(); renderCal();
    $("#dataInfo").textContent = FEED.updated_at ? `마지막 수집: ${new Date(FEED.updated_at).toLocaleString("ko-KR")} · 소식 ${FEED.items.length}건` : "아직 수집 전";
  }

  async function load() {
    try {
      const r = await fetch("data/feed.json?ts=" + Date.now(), { cache: "no-store" });
      if (!r.ok) throw new Error(r.status);
      FEED = Object.assign({ items: [], videos: [], charts: [], briefing: [] }, await r.json());
    } catch (e) { /* offline: keep what we have (service worker may serve cache) */ }
    renderAll();
    return FEED;
  }

  // ---------- routing ----------
  const VIEWS = ["home", "news", "cbt", "goods", "collab", "issue", "video", "calendar", "prefs"];
  let cur = null;
  function go(v) {
    if (!VIEWS.includes(v)) v = "home";
    if (cur && cur !== v && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
      const w = $("#wipe"); w.classList.remove("on"); void w.offsetWidth; w.classList.add("on");
      setTimeout(() => show(v), 260); setTimeout(() => w.classList.remove("on"), 640); closeMenu(); return;
    }
    show(v);
  }
  const TAB_VIEWS = ["home", "news", "cbt", "goods", "collab", "video"];
  const stack = [];
  let goingBack = false;
  function show(v) {
    if (cur && cur !== v && !goingBack) { stack.push(cur); if (stack.length > 20) stack.shift(); }
    goingBack = false;
    cur = v;
    $("#backBtn").hidden = TAB_VIEWS.includes(v);
    $$(".view").forEach((s) => s.classList.toggle("on", s.dataset.view === v));
    $$(".tab").forEach((t) => (t.dataset.go === v ? t.setAttribute("aria-current", "page") : t.removeAttribute("aria-current")));
    if (location.hash !== "#" + v) history.replaceState(null, "", "#" + v);
    closeMenu(); window.scrollTo({ top: 0 });
  }
  window.addEventListener("hashchange", () => go(location.hash.slice(1)));
  $("#backBtn").onclick = () => { let p = stack.pop(); while (p === cur) p = stack.pop(); goingBack = true; go(p || "home"); };

  // ---------- menu / popup ----------
  const menu = $("#menu"), pop = $("#pop");
  function closeMenu() { menu.classList.remove("on"); }
  $("#menuBtn").onclick = () => menu.classList.add("on");
  $("#menuClose").onclick = closeMenu;

  function openNews(x) {
    const c = catOf(x);
    pop.style.setProperty("--cat", CAT[c][2]);
    $("#popTitle").textContent = x.title; $("#popSum").textContent = x.summary || "";
    $("#popCat").textContent = CAT[c][0]; $("#popSrc").textContent = `${x.src} · ${ago(x.published)}`;
    $("#popRegion").textContent = RGN[x.region] || x.region;
    $("#popPts").innerHTML = (x.points || []).map((p) => `<li>${esc(p)}</li>`).join("");
    $("#popPtsLbl").hidden = !(x.points || []).length;
    $("#popMeta").innerHTML = `${tag(c)}<span class="rg">${esc(x.region)}</span>${ico(x.domain)}${esc(x.src)}${x.game ? " · " + esc(x.game) : ""}`;
    $("#popMedia").innerHTML = x.image ? `<div class="popimg">${img(x.image)}</div>` : "";
    $("#popIcon").setAttribute("href", "#t-news");
    $("#popLink").href = x.url; $("#popLink").innerHTML = '<svg><use href="#i-check"/></svg>원문 보기';
    $("#popOrig").textContent = x.title_orig ? "원문: " + x.title_orig : ""; $("#popOrig").hidden = !x.title_orig;
    const ask = `다음 기사를 한국어로 읽기 쉽게 요약해줘. 핵심 3줄, 날짜·보상·플랫폼 같은 구체 정보, 서브컬쳐 팬 입장에서 중요한 점 순서로.\n제목: ${x.title_orig || x.title}\n링크: ${x.url}`;
    $("#popClaude").href = "https://claude.ai/new?q=" + encodeURIComponent(ask); $("#popClaude").hidden = false;
    pop.classList.add("on");
  }
  function openVid(v) {
    $("#vframe").innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(v.id)}?playsinline=1&autoplay=1&rel=0" title="${esc(v.title)}" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>`;
    $("#vtitle").textContent = v.title; $("#vch").textContent = `${v.ch} · ${ago(v.published)}`;
    $("#vyt").href = `https://www.youtube.com/watch?v=${encodeURIComponent(v.id)}`;
    $("#vpop").classList.add("on");
  }
  function closeVid() { $("#vpop").classList.remove("on"); $("#vframe").innerHTML = ""; }
  $("#vclose").onclick = closeVid;
  $("#vpop").addEventListener("click", (e) => { if (e.target.id === "vpop") closeVid(); });

  function closePop() { pop.classList.remove("on"); $("#popMedia").innerHTML = ""; }

  document.addEventListener("click", (e) => {
    const g = e.target.closest("[data-go]"); if (g) { go(g.dataset.go); return; }
    const c = e.target.closest("[data-id]"); if (c) { const x = FEED.items.find((i) => i.id === c.dataset.id); if (x) openNews(x); return; }
    const v = e.target.closest("[data-v]"); if (v) { openVid(FEED.videos[+v.dataset.v]); return; }
    if (e.target.closest("[data-close]") || e.target === pop) closePop();
    if (e.target.id === "moreNews") { newsLimit += 40; renderNews(); }
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") { closePop(); closeMenu(); closeVid(); } });

  $("#catFilter").innerHTML = [["all", "전체"], ...Object.entries(CAT).map(([k, v]) => [k, v[0]])].map(([k, l]) => `<button data-c="${k}" aria-pressed="${k === "all"}">${l}</button>`).join("");
  $("#catFilter").addEventListener("click", (e) => { const b = e.target.closest("button"); if (!b) return; curCat = b.dataset.c; newsLimit = 40; $$("#catFilter button").forEach((x) => x.setAttribute("aria-pressed", x === b)); renderNews(); });
  $("#rgFilter").addEventListener("click", (e) => { const b = e.target.closest("button"); if (!b) return; curRg = b.dataset.r; newsLimit = 40; $$("#rgFilter button").forEach((x) => x.setAttribute("aria-pressed", x === b)); renderNews(); });
  $("#goodsTabs").addEventListener("click", (e) => { const b = e.target.closest("button"); if (!b) return; goodsTab = b.dataset.t; renderGoods(); });
  $("#cbtTabs").addEventListener("click", (e) => { const b = e.target.closest("button"); if (!b) return; cbtTab = b.dataset.t; renderCbt(); });
  $("#calGrid").addEventListener("click", (e) => { const b = e.target.closest("button.day"); if (!b) return; sel = b.dataset.k; renderCal(); });
  $("#calPrev").onclick = () => { cm--; if (cm < 0) { cm = 11; cy--; } renderCal(); };
  $("#calNext").onclick = () => { cm++; if (cm > 11) { cm = 0; cy++; } renderCal(); };
  { const n = new Date(); cy = n.getFullYear(); cm = n.getMonth(); sel = kstDate(); }

  // ---------- toast ----------
  let tt;
  function toast(m) { $("#toastTx").textContent = m; $("#toast").classList.add("on"); clearTimeout(tt); tt = setTimeout(() => $("#toast").classList.remove("on"), 2600); }

  // ---------- GitHub dispatch ----------
  const token = () => (store.get("on-token") || "").trim();
  async function dispatch(workflow, inputs) {
    const t = token();
    if (!t) { toast("설정에서 GitHub 토큰을 먼저 넣어주세요"); go("prefs"); return false; }
    try {
      const r = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${workflow}/dispatches`, {
        method: "POST", headers: { Authorization: "Bearer " + t, Accept: "application/vnd.github+json" },
        body: JSON.stringify({ ref: "main", inputs: inputs || {} }),
      });
      if (r.status === 204) return true;
      toast(r.status === 401 || r.status === 403 ? "토큰 권한을 확인해주세요 (Actions 읽기/쓰기)" : `요청 실패 (${r.status})`);
    } catch (e) { toast("인터넷 연결을 확인해주세요"); }
    return false;
  }

  // ---------- collect now ----------
  let polling = null;
  async function collect() {
    closeMenu();
    if (polling) { toast("이미 수집 중이에요. 2~4분 걸립니다"); return; }
    const w = $("#working");
    w.classList.remove("done"); w.classList.add("on");
    const ok = await dispatch("collect.yml");
    if (!ok) { w.classList.remove("on"); return; }
    setTimeout(() => { w.classList.remove("on"); toast("수집을 시작했어요. 끝나면 화면이 바뀝니다"); }, 1600);
    const before = FEED.updated_at, t0 = Date.now();
    polling = setInterval(async () => {
      if (Date.now() - t0 > 9 * 60e3) { clearInterval(polling); polling = null; toast("수집이 늦어지고 있어요. 잠시 뒤 다시 열어주세요"); return; }
      const f = await load();
      if (f.updated_at && f.updated_at !== before) {
        clearInterval(polling); polling = null;
        $("#newCount").textContent = f.new_count || 0;
        w.classList.add("on", "done");
        setTimeout(() => w.classList.remove("on", "done"), 2200);
      }
    }, 20000);
  }
  $("#collectBtn").onclick = collect; $("#menuCollect").onclick = collect;
  $("#bellBtn").onclick = () => { go("news"); };

  // ---------- settings ----------
  function setTheme(t) {
    t === "auto" ? document.documentElement.removeAttribute("data-theme") : document.documentElement.setAttribute("data-theme", t);
    $$("#themeSeg button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.t === t)); store.set("on-theme", t);
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = (t === "dark" || (t === "auto" && matchMedia("(prefers-color-scheme: dark)").matches)) ? "#0E1338" : "#ffffff";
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

  const tf = $("#tokenField");
  tf.value = token();
  tf.addEventListener("change", () => { store.set("on-token", tf.value.trim()); toast(tf.value.trim() ? "토큰을 이 폰에 저장했어요" : "토큰을 지웠어요"); });

  // ---------- push setup ----------
  const b64u = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  const unb64u = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), (c) => c.charCodeAt(0));
  async function vapidKeys() {
    const saved = store.get("on-vapid");
    if (saved) return JSON.parse(saved);
    const kp = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign"]);
    const pub = b64u(await crypto.subtle.exportKey("raw", kp.publicKey));
    const d = (await crypto.subtle.exportKey("jwk", kp.privateKey)).d;
    const k = { pub, d }; store.set("on-vapid", JSON.stringify(k)); return k;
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
  async function showKey() {
    const k = await vapidKeys();
    $("#vapidOut").value = k.d;
    $("#pushStep1").hidden = false;
  }
  $("#pushKeyBtn").onclick = showKey;
  $("#copyKey").onclick = async () => {
    const v = $("#vapidOut").value;
    try { await navigator.clipboard.writeText(v); toast("복사했어요"); } catch (e) { $("#vapidOut").select(); toast("길게 눌러 복사해주세요"); }
  };
  $("#pushOnBtn").onclick = async () => {
    const out = $("#pushState");
    if (!("serviceWorker" in navigator) || !("PushManager" in window)) {
      out.className = "err-line"; out.textContent = "이 화면에서는 알림을 쓸 수 없어요. 사파리 공유 버튼 → '홈 화면에 추가'로 설치한 앱에서 눌러주세요."; return;
    }
    if (!token()) { out.className = "err-line"; out.textContent = "아래 GitHub 토큰을 먼저 넣어주세요."; return; }
    try {
      const perm = await Notification.requestPermission();
      if (perm !== "granted") { out.className = "err-line"; out.textContent = "알림 권한이 꺼져 있어요. 아이폰 설정 → 알림 → 오타쿠news에서 켜주세요."; return; }
      const k = await vapidKeys();
      const reg = await navigator.serviceWorker.ready;
      let sub = await reg.pushManager.getSubscription();
      if (sub) await sub.unsubscribe();
      sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: unb64u(k.pub) });
      const blob = await encryptSub(JSON.stringify(sub.toJSON()), k.pub);
      if (await dispatch("settings.yml", { sub: blob, test: "1" })) {
        out.className = "ok-line"; out.textContent = "연결했어요. 1~2분 안에 테스트 알림이 옵니다.";
        store.set("on-push", "1");
      }
    } catch (e) { out.className = "err-line"; out.textContent = "연결 실패: " + (e && e.message ? e.message : e); }
  };
  if (store.get("on-push")) { $("#pushState").className = "ok-line"; $("#pushState").textContent = "이 폰은 알림이 연결되어 있어요."; }

  // ---------- banner ----------
  let bTimer = null, bIdx = 0;
  function showSlide(i) {
    const s = $$("#pickList .bslide"); if (!s.length) return;
    bIdx = (i + s.length) % s.length;
    s.forEach((el, k) => el.classList.toggle("on", k === bIdx));
    $$("#bdots button").forEach((el, k) => el.classList.toggle("on", k === bIdx));
  }
  function startBanner() { clearInterval(bTimer); bIdx = 0; bTimer = setInterval(() => showSlide(bIdx + 1), 5000); }
  $("#bdots").addEventListener("click", (e) => { const b = e.target.closest("[data-b]"); if (!b) return; e.stopPropagation(); showSlide(+b.dataset.b); startBannerFrom(+b.dataset.b); });
  function startBannerFrom(i) { clearInterval(bTimer); bIdx = i; bTimer = setInterval(() => showSlide(bIdx + 1), 5000); }
  // swipe on banner changes slide without scrolling the page sideways
  (() => { let x0 = null; const el = $("#banner");
    el.addEventListener("touchstart", (e) => { x0 = e.touches[0].clientX; }, { passive: true });
    el.addEventListener("touchend", (e) => { if (x0 === null) return; const dx = e.changedTouches[0].clientX - x0; if (Math.abs(dx) > 40) { showSlide(bIdx + (dx < 0 ? 1 : -1)); startBannerFrom(bIdx); } x0 = null; }, { passive: true });
  })();

  // ---------- install guide (Safari tab instead of home-screen app) ----------
  const standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
  if (!standalone && /iPhone|iPad|iPod/.test(navigator.userAgent) && !store.get("on-guide")) $("#guide").hidden = false;
  $("#guideOk").onclick = () => { $("#guide").hidden = true; store.set("on-guide", "1"); };

  // ---------- boot ----------
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
  go(location.hash.slice(1) || "home");
  load();
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") load(); });
  setTimeout(() => { const s = $("#splash"); if (s) s.remove(); }, 2600);
})();
