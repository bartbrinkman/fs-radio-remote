/* fs-radio-remote: phone remote for Frontier Silicon radios, through the bridge (bridge/server.py). */
"use strict";

/* ------------------------------------------------------------------ words */
const WORDS = {
  en: {
    favs: "Favourites", own: "Own audio", settings: "Settings", IR: "Internet", DAB: "DAB", FM: "FM", Spotify: "Spotify", MP: "Music",
    DMR: "Own audio", standby: "Standby", radioOff: "The radio is in standby.", turnOn: "Turn on",
    onSource: s => `The radio is on ${s}.`, switchTo: s => `Switch to ${s}`, switching: "Switching…",
    cachedHint: "Last list seen on the radio. Tap a station to switch and play it.",
    noCache: "Switch the radio to this source to see its stations.",
    top: "Top", back: "Back", filter: n => `Filter ${n} entries`, searchIR: "Filter, or search all stations", search: "Search",
    noMatch: q => `Nothing matches “${q}”.`, emptyList: "This list is empty.", loading: "Loading…",
    favsEmpty: "No favourites yet. Tap the star next to any station to keep it here.",
    recent: "Recently played", presets: "Radio presets", removed: n => `Removed ${n}.`, undo: "Undo", added: n => `${n} is a favourite now.`,
    mute: "Mute", unmute: "Unmute",
    favAdd: n => `Add ${n} to favourites`, favRemove: n => `Remove ${n} from favourites`,
    seekDown: "Seek down", seekUp: "Seek up", tuneTo: "Tune to (MHz)", tune: "Tune",
    spotifyNote: "Choose music in the Spotify app and pick this radio as the speaker. Then play, pause and skip here.",
    sendFile: "Send a file", chooseFile: "Choose audio file", fileNote: "MP3, AAC, M4A, WAV or FLAC play as they are. Other audio is converted on the PC first.",
    uploading: p => `Sending… ${p}%`, converting: "Converting and starting…", streamUrl: "Play a stream address", play: "Play",
    yourFiles: "Your files", noFiles: "Nothing sent yet.", stop: "Stop", remove: "Remove", playing: "Playing on the radio.",
    sound: "Sound", language: "Language", bridge: "Bridge", radio: "Radio", firmware: "Firmware", address: "Address", change: "Change",
    connectTitle: "Connect to the bridge", connectBody: "This app talks to the radio through the bridge on your PC.",
    connectHttps: "This page is on https, so the browser will not let it reach a plain http bridge on your home network. Open the app from the bridge itself instead, or give the bridge an https address (for example with Tailscale).",
    openLocal: "Open the app from the bridge", connect: "Connect", unreachable: "The bridge does not answer. Is the PC on and the bridge running?",
    radioGone: "The radio does not answer. Is it plugged in and on the network?",
    vol: "Volume", onAir: "On air", folder: "Folder", item: "Station",
    name: "Name", more: "Show more", shown: (n, t) => `${n.toLocaleString("en")} of ${t.toLocaleString("en")}`,
  },
  nl: {
    favs: "Favorieten", own: "Eigen audio", settings: "Instellingen", IR: "Internet", DAB: "DAB", FM: "FM", Spotify: "Spotify", MP: "Muziek",
    DMR: "Eigen audio", standby: "Stand-by", radioOff: "De radio staat op stand-by.", turnOn: "Aanzetten",
    onSource: s => `De radio staat op ${s}.`, switchTo: s => `Naar ${s}`, switching: "Bezig met wisselen…",
    cachedHint: "De laatste lijst van de radio. Tik op een zender om te wisselen en te spelen.",
    noCache: "Zet de radio op deze bron om de zenders te zien.",
    top: "Begin", back: "Terug", filter: n => `Filter ${n} regels`, searchIR: "Filter, of zoek alle zenders", search: "Zoek",
    noMatch: q => `Niets gevonden voor “${q}”.`, emptyList: "Deze lijst is leeg.", loading: "Laden…",
    favsEmpty: "Nog geen favorieten. Tik op de ster naast een zender om hem hier te bewaren.",
    recent: "Laatst gespeeld", presets: "Voorkeuzes van de radio", removed: n => `${n} verwijderd.`, undo: "Ongedaan", added: n => `${n} is nu een favoriet.`,
    mute: "Geluid uit", unmute: "Geluid aan",
    favAdd: n => `${n} toevoegen aan favorieten`, favRemove: n => `${n} uit favorieten halen`,
    seekDown: "Zoek omlaag", seekUp: "Zoek omhoog", tuneTo: "Afstemmen op (MHz)", tune: "Afstemmen",
    spotifyNote: "Kies muziek in de Spotify-app en kies deze radio als speaker. Daarna kun je hier spelen, pauzeren en overslaan.",
    sendFile: "Stuur een bestand", chooseFile: "Kies een audiobestand", fileNote: "MP3, AAC, M4A, WAV of FLAC spelen direct. Andere audio wordt eerst op de pc omgezet.",
    uploading: p => `Versturen… ${p}%`, converting: "Omzetten en starten…", streamUrl: "Speel een streamadres", play: "Speel",
    yourFiles: "Je bestanden", noFiles: "Nog niets verstuurd.", stop: "Stop", remove: "Verwijder", playing: "Speelt op de radio.",
    sound: "Geluid", language: "Taal", bridge: "Bridge", radio: "Radio", firmware: "Firmware", address: "Adres", change: "Wijzig",
    connectTitle: "Verbinden met de bridge", connectBody: "Deze app praat met de radio via de bridge op je pc.",
    connectHttps: "Deze pagina staat op https, dus de browser laat hem geen gewone http-bridge in je thuisnetwerk bereiken. Open de app vanaf de bridge zelf, of geef de bridge een https-adres (bijvoorbeeld met Tailscale).",
    openLocal: "Open de app vanaf de bridge", connect: "Verbind", unreachable: "De bridge antwoordt niet. Staat de pc aan en draait de bridge?",
    radioGone: "De radio antwoordt niet. Zit de stekker erin en is hij verbonden?",
    vol: "Volume", onAir: "Nu", folder: "Map", item: "Zender",
    name: "Naam", more: "Toon meer", shown: (n, t) => `${n.toLocaleString("nl")} van ${t.toLocaleString("nl")}`,
  },
};
let lang = localStorage.getItem("lang") || ((navigator.language || "").toLowerCase().startsWith("nl") ? "nl" : "en");
const t = (k, ...a) => { const w = WORDS[lang][k] ?? WORDS.en[k] ?? k; return typeof w === "function" ? w(...a) : w; };

/* ------------------------------------------------------------------ small helpers */
const $ = id => document.getElementById(id);
function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else if (k === "style") el.style.cssText = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const c of kids.flat()) if (c != null && c !== false) el.append(c.nodeType ? c : String(c));
  return el;
}
/* replaceChildren, skipping the parts a page leaves out (null / false) */
function put(el, ...kids) { el.replaceChildren(...kids.flat().filter(k => k != null && k !== false)); }
function icon(name) {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const u = document.createElementNS("http://www.w3.org/2000/svg", "use");
  u.setAttribute("href", "#i-" + name); s.append(u); s.setAttribute("aria-hidden", "true");
  return s;
}
const norm = s => (s || "").trim().toLowerCase().replace(/\s+/g, " ");
const sameFav = (a, b) => a.mode === b.mode && a.name === b.name && JSON.stringify(a.path || []) === JSON.stringify(b.path || []);

function toast(msg, kind = "", action) {
  const el = h("div", { class: "toast " + kind }, h("i", { class: "dot" }), h("p", {}, msg),
    action ? h("button", { onclick: () => { action.run(); el.remove(); } }, action.label) : null);
  $("toasts").append(el);
  while ($("toasts").children.length > 3) $("toasts").firstChild.remove();
  setTimeout(() => el.remove(), action ? 6000 : kind === "err" ? 6000 : 3000);
}

/* ------------------------------------------------------------------ the bridge */
let BASE = "";
async function api(path, body, method) {
  const opt = { method: method || (body !== undefined ? "POST" : "GET"), headers: {} };
  if (body !== undefined && !(body instanceof Blob)) { opt.body = JSON.stringify(body); opt.headers["Content-Type"] = "application/json"; }
  let r;
  try { r = await fetch(BASE + "/api/" + path, opt); }
  catch { throw new Error(t("unreachable")); }
  let j = null;
  try { j = await r.json(); } catch { /* not json */ }
  if (!r.ok) {
    const e = (j && j.error) || r.statusText;
    throw new Error(/not reachable/i.test(e) ? t("radioGone") : e);
  }
  return j;
}
const fail = e => toast(e.message || String(e), "err");

/* ------------------------------------------------------------------ state */
const S = {
  state: null, favs: [], recents: [], media: [], presets: null,
  page: new URLSearchParams(location.search).get("page") || localStorage.getItem("page") || "favs",
  browse: null, filter: "", busy: false, volHold: 0, searchKey: null, lastMode: null, lastPower: null,
};
const modes = () => (S.state?.info.modes || []).filter(m => m.selectable && m.label);
const modeById = id => (S.state?.info.modes || []).find(m => m.id === id);
const modeLabel = idx => { const m = (S.state?.info.modes || []).find(x => x.index === idx); return m ? (WORDS[lang][m.id] ? t(m.id) : m.label) : ""; };
const curMode = () => S.state?.status.mode;

/* ------------------------------------------------------------------ now playing */
function renderNow() {
  const st = S.state.status, info = S.state.info;
  $("radioName").textContent = (info.name || "").replace(/\s+[0-9a-f]{12}$/i, "");
  $("power").setAttribute("aria-pressed", st.power);
  $("now").classList.toggle("off", !st.power);
  const src = $("nowSrc");
  put(src, h("i", { class: "dot" + (st.power && st.playStatus === 2 ? "" : " off") }),
    st.power ? modeLabel(st.mode) : t("standby"));
  $("nowName").textContent = st.power ? (st.name || modeLabel(st.mode)) : t("standby");
  const line = [st.artist, st.text && st.text !== st.artist ? st.text : "", st.album].filter(Boolean).join(" · ");
  $("nowText").textContent = st.power ? line : "";
  const art = $("art");
  if (st.power && st.art) {
    art.hidden = false;
    const img = art.querySelector("img");
    if (!img || img.getAttribute("src") !== st.art) put(art, h("img", { src: st.art, alt: "", onerror: () => { art.hidden = true; } }));
  } else art.hidden = true;
  const id = (info.modes.find(m => m.index === st.mode) || {}).id;
  const skip = ["FM", "Spotify", "MP", "DMR"].includes(id);
  // Show only what this source can do: the volume gets the rest of the line.
  $("prev").hidden = $("next").hidden = !st.power || !skip;
  $("playpause").hidden = !st.power || id === "DAB" || id === "FM";
  put($("playpause"), icon(st.playStatus === 2 ? (id === "IR" ? "stop" : "pause") : "play"));
  $("prev").setAttribute("aria-label", id === "FM" ? t("seekDown") : "Previous");
  $("next").setAttribute("aria-label", id === "FM" ? t("seekUp") : "Next");
  const steps = (info.volumeSteps || 33) - 1;
  const vol = $("vol");
  vol.max = steps;
  if (Date.now() > S.volHold) { vol.value = st.volume; $("volFig").textContent = st.volume; }
  vol.style.setProperty("--fill", (vol.value / steps * 100) + "%");
  $("mute").setAttribute("aria-pressed", st.mute);
  $("mute").setAttribute("aria-label", st.mute ? t("unmute") : t("mute"));
  // The star only shows when something is on air that the app can find again.
  const cur = st.power && [1, 2, 4].includes(st.playStatus) ? currentAsFav() : null;   // buffering, playing, rebuffering
  const isFav = !!(cur && S.favs.some(f => sameFav(f, cur)));
  $("favNow").hidden = !cur;
  $("favNow").setAttribute("aria-pressed", isFav);
  $("favNow").setAttribute("aria-label", cur ? t(isFav ? "favRemove" : "favAdd", cur.name) : "");
}

/* The station on air as a favourite: from the radio's list path when the app played it. */
function currentAsFav() {
  const st = S.state.status;
  const id = (S.state.info.modes.find(m => m.index === st.mode) || {}).id;
  if (id === "FM" && st.frequency > 0 && st.frequency < 200000)
    return { mode: st.mode, path: [], name: `FM ${(st.frequency / 1000).toFixed(2)}`, freq: st.frequency };
  if (id === "Spotify" || id === "DMR" || !st.name) return null;
  const r = S.recents[0];
  if (r && r.mode === st.mode && matches(r.name, st.name)) return { mode: r.mode, path: r.path, name: r.name };
  // Picked on the radio itself, but it is in the list the app has open.
  const b = S.browse;
  if (b && b.live && b.mode === st.mode && b.items) {
    const it = onAirItem(b.items);
    if (it) return { mode: b.mode, path: b.path, name: it.name };
  }
  if (id === "DAB" && st.name) {
    const items = S.browse && S.browse.mode === st.mode && !S.browse.path.length ? S.browse.items || [] : [];
    const it = onAirItem(items);
    return { mode: st.mode, path: [], name: it ? it.name : st.name.trim() };
  }
  return null;
}
const matches = (item, playing) => { const a = norm(item), b = norm(playing); return !!a && (a === b || b.startsWith(a + " ") || a.startsWith(b + " ")); };
function onAirItem(items) {
  const st = S.state.status;
  if (!st.power || !st.name) return null;
  let best = null;
  for (const it of items) if (it.kind === "item" && matches(it.name, st.name) && (!best || it.name.length > best.name.length)) best = it;
  return best;
}

/* ------------------------------------------------------------------ page bar */
function pageList() {
  const p = [{ id: "favs", label: t("favs") }];
  for (const m of modes()) p.push({ id: m.id, label: t(m.id) !== m.id ? t(m.id) : m.label, mode: m.index });
  p.push({ id: "own", label: t("own") }, { id: "settings", label: t("settings") });
  return p;
}
function renderPages() {
  const bar = $("pages");
  const cur = curMode();
  const curId = (S.state.info.modes.find(m => m.index === cur) || {}).id;
  put(bar, ...pageList().map(p => h("button", {
    role: "tab", "aria-selected": String(S.page === p.id), id: "tab-" + p.id,
    onclick: () => openPage(p.id),
  }, p.label, S.state.status.power && (p.id === curId || (p.id === "own" && curId === "DMR")) ? h("i", { class: "live", "aria-label": t("onAir") }) : null)));
  const sel = bar.querySelector('[aria-selected="true"]');
  if (sel) sel.scrollIntoView({ block: "nearest", inline: "nearest" });
}
function openPage(id, fromHistory) {
  if (S.page !== id) { S.filter = ""; S.searchKey = null; }
  S.page = id; localStorage.setItem("page", id);
  if (!fromHistory) histPush();
  renderPages(); renderPage(true);
  window.scrollTo({ top: 0 });
}

/* ------------------------------------------------------------------ history
   Every page and every folder gets a history entry, so the phone's back
   gesture (swipe from the edge) walks back through them. */
const H = JSON.parse(sessionStorage.getItem("hist") || "[]");   // our copy of the entries, by idx
const depth = () => (S.browse && S.browse.live && S.browse.mode === curMode() && S.page === pageOfMode(S.browse.mode)) ? S.browse.path.length : 0;
const pageOfMode = m => (S.state?.info.modes.find(x => x.index === m) || {}).id;
function histSave(st) { H[st.idx] = { page: st.page, depth: st.depth }; H.length = st.idx + 1; sessionStorage.setItem("hist", JSON.stringify(H)); }
function histPush() {
  const cur = history.state, st = { page: S.page, depth: depth(), idx: cur && cur.idx != null ? cur.idx + 1 : 0 };
  if (cur && cur.page === st.page && cur.depth === st.depth) return histReplace();
  history.pushState(st, "", "?page=" + S.page); histSave(st);
}
function histReplace() {
  const cur = history.state, st = { page: S.page, depth: depth(), idx: cur && cur.idx != null ? cur.idx : 0 };
  history.replaceState(st, "", "?page=" + S.page); histSave(st);
}
/* Go up n folders: through history when those entries are there, so they stay in step. */
function goUp(n) {
  const cur = history.state, d = depth();
  if (cur && cur.idx >= n && H.length > cur.idx) {
    const ok = [...Array(n)].every((_, i) => { const e = H[cur.idx - 1 - i]; return e && e.page === S.page && e.depth === d - 1 - i; });
    if (ok) return history.go(-n);
  }
  if (n > 1 && n >= d) return nav("browse/top");
  (async () => { for (let i = 0; i < n; i++) await nav("browse/up"); })();
}
const idle = async () => { while (S.busy) await new Promise(r => setTimeout(r, 100)); };
window.addEventListener("popstate", async e => {
  const st = e.state;
  if (!st || !S.state || !$("pages").childElementCount) return;
  await idle();
  if (st.page !== S.page) return openPage(st.page, true);
  const d = depth();
  if (st.depth === 0 && d > 1) await nav("browse/top", undefined, true);
  else for (let i = 0; i < d - st.depth; i++) await nav("browse/up", undefined, true);
  histReplace();
});

/* ------------------------------------------------------------------ pages */
function renderPage(load) {
  const main = $("page");
  const p = pageList().find(x => x.id === S.page) || pageList()[0];
  S.page = p.id;
  if (!S.state.status.power && p.id !== "settings" && p.id !== "own") {
    put(main, h("div", { class: "sec" }, h("div", { class: "notice" }, h("p", {}, t("radioOff")),
      h("button", { class: "btn main", onclick: () => act(() => api("power", { on: true })) }, icon("power"), t("turnOn")))),
      p.id === "favs" ? favsSection() : null);
    return;
  }
  if (p.id === "favs") return renderFavs(load);
  if (p.id === "own") return renderOwn(load);
  if (p.id === "settings") return renderSettings();
  if (p.id === "FM") return renderFM(load);
  if (p.id === "Spotify") return renderSpotify();
  return renderBrowse(p, load);
}

/* ---- favourites */
function favRow(f, opts = {}) {
  const st = S.state.status;
  const on = st.power && f.mode === st.mode && (f.freq ? f.freq === st.frequency : matches(f.name, st.name));
  const isFav = S.favs.some(x => sameFav(x, f));
  return h("li", { class: "row" + (on ? " onair" : "") },
    h("button", { class: "go", onclick: () => playFav(f) },
      h("span", { class: "name" }, f.name), h("i", { class: "lead" }),
      h("span", { class: "val" }, on ? t("onAir") : modeLabel(f.mode))),
    opts.star === false ? null : starBtn(f, isFav));
}
function starBtn(f, isFav) {
  return h("button", {
    class: "icon star", "aria-pressed": String(isFav), "aria-label": f.name,
    onclick: e => { e.stopPropagation(); toggleFav(f); },
  }, icon("star"));
}
function favsSection() {
  return h("div", { class: "sec" }, h("h3", {}, t("favs"), S.favs.length ? h("small", {}, S.favs.length) : null),
    S.favs.length ? h("ul", { class: "list" }, S.favs.map(f => favRow(f))) : h("p", { class: "empty" }, t("favsEmpty")));
}
async function renderFavs(load) {
  const main = $("page");
  const recents = S.recents.filter(r => !S.favs.some(f => sameFav(f, r))).slice(0, 8);
  put(main, favsSection(),
    recents.length ? h("div", { class: "sec" }, h("h3", {}, t("recent")), h("ul", { class: "list" }, recents.map(r => favRow(r)))) : null,
    S.presets && S.presets.length ? h("div", { class: "sec" }, h("h3", {}, t("presets"), h("small", {}, modeLabel(curMode()))),
      h("ul", { class: "list" }, S.presets.map(p => h("li", { class: "row" },
        h("button", { class: "go", onclick: () => act(() => api("presets/play", { key: p.key })) },
          h("span", { class: "name" }, p.name), h("i", { class: "lead" }), h("span", { class: "val" }, "P" + (p.key + 1))))))) : null);
  if (load) {
    try {
      [S.favs, S.recents] = await Promise.all([api("favourites"), api("recents")]);
      S.presets = await api("presets").catch(() => null);
    } catch (e) { return fail(e); }
    if (S.page === "favs") renderFavs(false);
  }
}
async function toggleFav(f) {
  const isFav = S.favs.some(x => sameFav(x, f));
  try {
    if (isFav) {
      S.favs = await api("favourites/remove", f);
      toast(t("removed", f.name), "", { label: t("undo"), run: () => toggleFav(f) });
    } else {
      S.favs = await api("favourites", f);
      toast(t("added", f.name), "ok");
    }
  } catch (e) { return fail(e); }
  renderNow(); renderPage(false);
}
async function playFav(f) {
  if (S.busy) return;
  await act(async () => {
    if (f.freq) {
      if (curMode() !== f.mode) await api("mode", { index: f.mode });
      await api("fm", { frequency: f.freq });
    } else await api("play", { mode: f.mode, path: f.path || [], name: f.name });
  }, true);
}

/* ---- a source's list */
async function renderBrowse(p, load) {
  const main = $("page");
  const live = curMode() === p.mode;
  const b = S.browse && S.browse.mode === p.mode ? S.browse : null;
  const kids = [];
  if (!live) {
    kids.push(h("div", { class: "notice" }, h("p", {}, t("onSource", modeLabel(curMode()))),
      h("button", { class: "btn main", onclick: () => switchMode(p.mode) }, t("switchTo", p.label))));
  }
  if (live) kids.push(crumbs(b));
  if (live && p.id === "IR") kids.push(searchField(b));
  const items = b && b.items;
  if (items && items.length > 8 && !(live && p.id === "IR")) kids.push(filterField(b.total || items.length));
  if (!live) kids.push(h("p", { class: "note" }, items ? t("cachedHint") : t("noCache")));
  kids.push(items ? listEl(items, b, live) : live ? skeleton() : null);
  put(main, h("div", { class: "sec" }, ...kids));
  if (load || !b) {
    try {
      const r = await api("browse?mode=" + p.mode);
      S.browse = r;
      if (S.page === p.id) { renderBrowse(p, false); histReplace(); }
    } catch (e) { fail(e); }
  }
}
function crumbs(b) {
  const path = b ? b.path : [];
  return h("nav", { class: "crumbs", "aria-label": "Path" },
    path.length ? h("button", { class: "icon", "aria-label": t("back"), onclick: () => goUp(1) }, icon("back")) : null,
    h("ol", {}, h("li", {}, path.length ? h("button", { onclick: () => goUp(path.length) }, t("top")) : t("top")),
      path.map((n, i) => h("li", {}, i < path.length - 1 ? h("button", { onclick: () => upTo(path.length - 1 - i) }, n) : n))));
}
function filterField(n) {
  const inp = h("input", { type: "search", placeholder: t("filter", n), value: S.filter, "aria-label": t("filter", n), autocomplete: "off",
    oninput: e => { S.filter = e.target.value; const l = $("page").querySelector(".list"); if (l) l.replaceWith(listEl(S.browse.items, S.browse, curMode() === S.browse.mode)); } });
  return h("div", { class: "field" }, h("div", { class: "withicon" }, icon("search"), inp));
}
function searchField(b) {
  const target = b && b.items && b.items.find(i => i.kind === "search");
  const inp = h("input", { type: "search", id: "irSearch", placeholder: t("searchIR"), "aria-label": t("searchIR"), autocomplete: "off",
    value: S.filter, enterkeyhint: "search", onkeydown: e => { if (e.key === "Enter") go(); },
    oninput: e => { S.filter = e.target.value; const l = $("page").querySelector(".list"); if (l && S.browse && S.browse.items) l.replaceWith(listEl(S.browse.items, S.browse, true)); } });
  const go = () => {
    const term = inp.value.trim();
    if (!term) return inp.focus();
    const key = S.searchKey ?? (target ? target.key : null);
    const name = key != null ? (b.items.find(i => i.key === key) || target || {}).name : undefined;
    S.filter = "";
    nav("browse/search", key != null ? { key, name, term } : { term });
  };
  return h("div", { class: "field" }, h("div", { class: "withicon" }, icon("search"), inp),
    h("button", { class: "btn", onclick: go }, t("search")));
}
function skeleton() {
  return h("ul", { class: "skel", "aria-label": t("loading") }, [62, 44, 70, 38, 55, 48].map(w => h("li", { style: `--w:${w}%` })));
}
function listEl(items, b, live) {
  const q = norm(S.filter);
  const shown = q ? items.filter(i => norm(i.name).includes(q)) : items;
  if (!items.length) return h("p", { class: "empty list" }, t("emptyList"));
  if (!shown.length) return h("p", { class: "empty list" }, t("noMatch", S.filter));
  const air = live ? onAirItem(items) : null;
  const more = live && b.more ? h("li", { class: "row dir" }, h("button", { class: "go", onclick: () => nav("browse/more") },
    h("span", { class: "name" }, t("more")), h("i", { class: "lead" }),
    h("span", { class: "val" }, b.total ? t("shown", items.length, b.total) : ""))) : null;
  return h("ul", { class: "list" }, shown.map(it => {
    if (it.kind === "dir") return h("li", { class: "row dir" },
      h("button", { class: "go", onclick: () => nav("browse/open", { key: it.key, name: it.name }) },
        h("span", { class: "name" }, it.name), h("i", { class: "lead" }), h("span", { class: "val", "aria-label": t("folder") }, icon("chev"))));
    if (it.kind === "search") return h("li", { class: "row dir" },
      h("button", { class: "go", onclick: () => { S.searchKey = it.key; const s = $("irSearch"); if (s) { s.placeholder = it.name; s.focus(); } } },
        h("span", { class: "name" }, it.name), h("i", { class: "lead" }), h("span", { class: "val" }, icon("search"))));
    if (it.kind !== "item") return h("li", { class: "row msg" }, h("span", { class: "go" }, h("span", { class: "name" }, it.name)));
    const fav = { mode: b.mode, path: b.path, name: it.name };
    const on = it === air;
    return h("li", { class: "row" + (on ? " onair" : "") },
      h("button", { class: "go", onclick: () => playItem(b, it, live) },
        h("span", { class: "name" }, it.name), h("i", { class: "lead" }), on ? h("span", { class: "val" }, t("onAir")) : null),
      starBtn(fav, S.favs.some(f => sameFav(f, fav))));
  }), more);
}
async function nav(route, body, fromHistory) {
  if (S.busy) return;
  S.busy = true;
  const list = $("page").querySelector(".list");
  const slow = setTimeout(() => { const l = $("page").querySelector(".list, .empty"); if (l) l.replaceWith(skeleton()); }, 250);
  if (list) list.classList.add("loading");
  try {
    S.browse = await api(route, body || {});
    if (route !== "browse/search" && route !== "browse/more") S.filter = "";
    S.searchKey = null;
  } catch (e) { fail(e); }
  clearTimeout(slow);
  S.busy = false;
  renderPage(false);
  if (!fromHistory) (route === "browse/open" || route === "browse/search" ? histPush : histReplace)();
  const sec = $("page").querySelector(".crumbs");
  if (sec && sec.getBoundingClientRect().top < 0) sec.scrollIntoView({ block: "start" });
}
function upTo(n) { goUp(n); }
async function playItem(b, it, live) {
  if (S.busy) return;
  await act(() => api("play", { mode: b.mode, path: b.path, name: it.name, key: live ? it.key : undefined }), true);
}
async function switchMode(index) {
  if (S.busy) return;
  S.busy = true;
  const btn = $("page").querySelector(".notice .btn");
  if (btn) { btn.disabled = true; btn.textContent = t("switching"); }
  try { S.browse = await api("mode", { index }); } catch (e) { fail(e); }
  S.busy = false;
  await refresh();
  renderPage(false);
}

/* ---- FM */
function renderFM(load) {
  const main = $("page");
  const st = S.state.status, fm = S.state.info.fm || {};
  const m = modeById("FM");
  if (st.mode !== m.index) {
    put(main, h("div", { class: "sec" }, h("div", { class: "notice" }, h("p", {}, t("onSource", modeLabel(st.mode))),
      h("button", { class: "btn main", onclick: () => switchMode(m.index) }, t("switchTo", "FM")))),
      fmFavs());
    return;
  }
  const f = st.frequency > 0 && st.frequency < 200000 ? st.frequency : null;
  const step = fm.step || 50;
  const tuneBy = d => f && act(() => api("fm", { frequency: Math.min(fm.upper || 108000, Math.max(fm.lower || 87500, f + d)) }));
  const inp = h("input", { type: "text", inputmode: "decimal", placeholder: "101.2", "aria-label": t("tuneTo"), enterkeyhint: "go",
    onkeydown: e => { if (e.key === "Enter") tuneTo(); } });
  const tuneTo = () => {
    const v = parseFloat(inp.value.replace(",", "."));
    if (!(v >= (fm.lower || 87500) / 1000 && v <= (fm.upper || 108000) / 1000)) return toast(`${(fm.lower || 87500) / 1000}–${(fm.upper || 108000) / 1000} MHz`, "err");
    act(() => api("fm", { frequency: Math.round(v * 1000 / step) * step }));
  };
  put(main, h("div", { class: "sec" },
    h("div", { class: "freq" }, h("b", {}, f ? (f / 1000).toFixed(2) : "–"), h("span", {}, "MHz")),
    h("div", { class: "tune" },
      h("button", { class: "btn", onclick: () => control("prev"), "aria-label": t("seekDown") }, icon("prev")),
      h("button", { class: "btn", onclick: () => tuneBy(-step) }, "−" + (step / 1000).toFixed(2)),
      h("button", { class: "btn", onclick: () => tuneBy(step) }, "+" + (step / 1000).toFixed(2)),
      h("button", { class: "btn", onclick: () => control("next"), "aria-label": t("seekUp") }, icon("next"))),
    h("label", { class: "lab" }, t("tuneTo")),
    h("div", { class: "field" }, inp, h("button", { class: "btn", onclick: tuneTo }, t("tune")))),
    fmFavs());
}
function fmFavs() {
  const m = modeById("FM");
  const list = S.favs.filter(f => f.mode === m.index);
  return list.length ? h("div", { class: "sec" }, h("h3", {}, t("favs")), h("ul", { class: "list" }, list.map(f => favRow(f)))) : null;
}

/* ---- Spotify */
function renderSpotify() {
  const m = modeById("Spotify");
  const on = curMode() === m.index;
  put($("page"), h("div", { class: "sec" },
    on ? null : h("div", { class: "notice" }, h("p", {}, t("onSource", modeLabel(curMode()))),
      h("button", { class: "btn main", onclick: () => switchMode(m.index) }, t("switchTo", "Spotify"))),
    h("p", { class: "note" }, t("spotifyNote"))));
}

/* ---- own audio */
async function renderOwn(load) {
  const main = $("page");
  const file = h("input", { type: "file", id: "file", accept: "audio/*,.mp3,.m4a,.aac,.flac,.wav,.ogg,.opus", onchange: e => e.target.files[0] && upload(e.target.files[0]) });
  const drop = h("div", { class: "drop", id: "drop" },
    h("label", { class: "btn main", for: "file" }, t("chooseFile")), file,
    h("p", { class: "note", style: "margin:0" }, t("fileNote")),
    h("div", { class: "progress", id: "prog", hidden: true }, h("i")));
  drop.addEventListener("dragover", e => { e.preventDefault(); drop.classList.add("over"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("over"));
  drop.addEventListener("drop", e => { e.preventDefault(); drop.classList.remove("over"); const f = e.dataTransfer.files[0]; if (f) upload(f); });
  const url = h("input", { type: "url", placeholder: "https://…", "aria-label": t("streamUrl"), inputmode: "url", enterkeyhint: "go",
    onkeydown: e => { if (e.key === "Enter") playUrl(); } });
  const playUrl = () => { const u = url.value.trim(); if (u) act(() => api("media/play", { url: u, title: u.replace(/^https?:\/\//, "").split(/[/?]/)[0] })); };
  const dmr = modeById("DMR");
  const playingOwn = S.state.status.power && dmr && curMode() === dmr.index;
  put(main, 
    h("div", { class: "sec" }, h("h3", {}, t("sendFile")), drop),
    h("div", { class: "sec" }, h("h3", {}, t("streamUrl")), h("div", { class: "field" }, url, h("button", { class: "btn", onclick: playUrl }, t("play")))),
    h("div", { class: "sec" }, h("h3", {}, t("yourFiles"), playingOwn ? h("small", {}, h("button", { class: "btn", style: "min-height:32px", onclick: () => act(() => api("media/stop", {})) }, icon("stop"), t("stop"))) : null),
      S.media.length ? h("ul", { class: "list" }, S.media.map(m => {
        const on = playingOwn && matches(m.title, S.state.status.name);
        return h("li", { class: "row" + (on ? " onair" : "") },
          h("button", { class: "go", onclick: () => act(() => api("media/play", { id: m.id }), true) },
            h("span", { class: "name" }, m.title), h("i", { class: "lead" }), h("span", { class: "val" }, on ? t("onAir") : (m.size / 1048576).toFixed(1) + " MB")),
          h("button", { class: "icon rm", "aria-label": t("remove") + " " + m.title, onclick: () => removeMedia(m) }, icon("x")));
      })) : h("p", { class: "empty" }, t("noFiles"))));
  if (load) {
    try { S.media = await api("media"); } catch (e) { return fail(e); }
    if (S.page === "own") renderOwn(false);
  }
}
function upload(f) {
  const prog = $("prog"), bar = prog.firstChild, label = $("drop").querySelector("label");
  prog.hidden = false; label.textContent = t("uploading", 0); S.uploading = true;
  const x = new XMLHttpRequest();
  x.open("POST", BASE + "/api/media/upload");
  x.setRequestHeader("X-Filename", encodeURIComponent(f.name));
  x.upload.onprogress = e => { if (e.lengthComputable) { const p = Math.round(e.loaded / e.total * 100); bar.style.width = p + "%"; label.textContent = p < 100 ? t("uploading", p) : t("converting"); } };
  x.onload = async () => {
    S.uploading = false;
    let j = {}; try { j = JSON.parse(x.responseText); } catch { }
    if (x.status >= 300) fail(new Error(j.error || x.statusText)); else toast(t("playing"), "ok");
    await refresh(); renderOwn(true);
  };
  x.onerror = () => { S.uploading = false; fail(new Error(t("unreachable"))); renderOwn(false); };
  x.send(f);
}
async function removeMedia(m) {
  try { await api("media/" + m.id, undefined, "DELETE"); S.media = S.media.filter(x => x.id !== m.id); } catch (e) { return fail(e); }
  renderOwn(false);
}

/* ---- settings */
function renderSettings() {
  const st = S.state.status, info = S.state.info;
  const seg = (items, cur, onpick) => h("div", { class: "seg", role: "group" }, items.map(([v, label]) =>
    h("button", { "aria-pressed": String(v === cur), onclick: () => onpick(v) }, label)));
  const kv = (k, v) => h("div", { class: "kv" }, h("span", {}, k), h("i", { class: "lead" }), h("span", {}, v));
  put($("page"), 
    h("div", { class: "sec" }, h("h3", {}, t("sound")),
      seg(info.eqPresets.map(e => [e.index, e.label]), st.eq, v => act(() => api("eq", { index: v })))),
    h("div", { class: "sec" }, h("h3", {}, t("language")),
      seg([["en", "English"], ["nl", "Nederlands"]], lang, v => { lang = v; localStorage.setItem("lang", v); document.documentElement.lang = v; renderAll(); })),
    h("div", { class: "sec" }, h("h3", {}, t("radio")), kv(t("name"), (info.name || "")), kv(t("firmware"), (info.version || "").split("_").pop())),
    h("div", { class: "sec" }, h("h3", {}, t("bridge")), kv(t("address"), BASE || location.origin),
      BASE ? h("p", { class: "note" }, h("button", { class: "btn", onclick: () => { localStorage.removeItem("bridge"); location.reload(); } }, t("change"))) : null));
}

/* ------------------------------------------------------------------ actions */
async function act(fn, recents) {
  try { await fn(); } catch (e) { fail(e); }
  if (recents) S.recents = await api("recents").catch(() => S.recents);
  await refresh();
  setTimeout(refresh, 1500);
}
const control = action => act(() => api("control", { action }));

function wireNow() {
  $("power").onclick = () => act(() => api("power", { on: !S.state.status.power }));
  $("prev").onclick = () => control("prev");
  $("next").onclick = () => control("next");
  $("playpause").onclick = () => {
    const st = S.state.status;
    const id = (S.state.info.modes.find(m => m.index === st.mode) || {}).id;
    control(st.playStatus === 2 ? (id === "IR" ? "stop" : "pause") : "play");
  };
  $("mute").onclick = () => act(() => api("mute", { on: !S.state.status.mute }));
  $("favNow").onclick = () => { const f = currentAsFav(); if (f) toggleFav(f); };
  const vol = $("vol");
  let timer;
  const send = () => api("volume", { value: +vol.value }).catch(fail);
  vol.oninput = () => {
    S.volHold = Date.now() + 2000;
    $("volFig").textContent = vol.value;
    vol.style.setProperty("--fill", (vol.value / vol.max * 100) + "%");
    clearTimeout(timer); timer = setTimeout(send, 120);
  };
  const nudge = d => { S.volHold = Date.now() + 1500; vol.value = Math.max(0, Math.min(+vol.max, +vol.value + d)); vol.oninput(); };
  $("volDown").onclick = () => nudge(-1);
  $("volUp").onclick = () => nudge(1);
}

/* ------------------------------------------------------------------ refresh loop */
async function refresh() {
  try { S.state = await api("state"); }
  catch (e) { return; }
  const st = S.state.status;
  const changed = st.mode !== S.lastMode || st.power !== S.lastPower;
  S.lastMode = st.mode; S.lastPower = st.power;
  // Another phone or the MCP may have picked the station: get the recents it added.
  if (st.name !== S.lastName) { S.lastName = st.name; S.recents = await api("recents").catch(() => S.recents); }
  renderNow();
  if (changed) { renderPages(); if (!S.busy) renderPage(S.page !== "favs" && S.page !== "own"); }
  else if (!S.busy) refreshOnAir();
}
/* Keep the on-air marks right without rebuilding a list the user is reading. */
function refreshOnAir() {
  if (S.page === "own" && S.uploading) return;
  if (["favs", "own", "FM"].includes(S.page)) { const y = scrollY; const a = document.activeElement; if (!a || a.tagName !== "INPUT") renderPage(false); scrollTo(0, y); return; }
  const list = $("page").querySelector(".list");
  if (!list || !S.browse || !S.browse.items) return;
  const live = curMode() === S.browse.mode;
  list.replaceWith(listEl(S.browse.items, S.browse, live));
}
function renderAll() { renderNow(); renderPages(); renderPage(false); }

/* ------------------------------------------------------------------ start: find the bridge */
async function tryBase(b) {
  try {
    const r = await fetch(b + "/api/state", { cache: "no-store" });
    if (!r.ok) return false;
    BASE = b; S.state = await r.json(); return true;
  } catch { return false; }
}
function renderConnect(err) {
  document.documentElement.lang = lang;
  $("now").hidden = true; $("pages").hidden = true; $("power").hidden = true;
  const saved = localStorage.getItem("bridge") || "";
  const inp = h("input", { type: "url", value: saved, placeholder: "https://pc.tailnet.ts.net/radio", "aria-label": t("address") });
  const httpsBlocked = location.protocol === "https:" && /^http:/.test(saved);
  put($("page"), h("div", { class: "connect" },
    h("h2", {}, t("connectTitle")), h("p", { class: "note" }, t("connectBody")),
    err ? h("p", { class: "note", style: "color:var(--red)" }, err) : null,
    h("div", { class: "field" }, inp, h("button", { class: "btn main", onclick: async () => {
      const v = inp.value.trim().replace(/\/+$/, "");
      if (!v) return;
      localStorage.setItem("bridge", v);
      if (location.protocol === "https:" && v.startsWith("http:")) return renderConnect();
      if (await tryBase(v)) start(); else renderConnect(t("unreachable"));
    } }, t("connect"))),
    httpsBlocked ? h("div", {}, h("p", { class: "note" }, t("connectHttps")),
      h("a", { class: "btn", href: saved + "/" }, t("openLocal"))) : null));
}
async function start() {
  document.documentElement.lang = lang;
  $("now").hidden = false; $("pages").hidden = false; $("power").hidden = false;
  wireNow();
  S.lastMode = S.state.status.mode; S.lastPower = S.state.status.power;
  try { [S.favs, S.recents] = await Promise.all([api("favourites"), api("recents")]); } catch { }
  histReplace();
  renderNow(); renderPages(); renderPage(true);
  setInterval(() => { if (!document.hidden) refresh(); }, 2500);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh(); });
}
(async () => {
  const onPages = /github\.io$/.test(location.hostname);
  if (!onPages && await tryBase("")) return start();
  const saved = localStorage.getItem("bridge");
  if (saved && !(location.protocol === "https:" && saved.startsWith("http:")) && await tryBase(saved)) return start();
  renderConnect(saved ? t("unreachable") : "");
})();
if ("serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("sw.js").catch(() => { });
