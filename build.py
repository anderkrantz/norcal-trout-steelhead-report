#!/usr/bin/env python3
"""Build index.html from report.md (a Markdown export of the Claude Doc).

Usage: python3 build.py <site-dir>  (reads report.md and site.json)
Needs: pip install markdown

The page is a map beside a list of rivers. Every table row in the report is
sorted under its river (see RIVERS), so shop reports and social posts for one
river read together. Every row with an Apple Maps ll= link becomes a map pin.
The "Fishing well / Tough / ..." labels come from the report's own wording (see
rate()); a row that matches no rule gets no rating.
Drops the doc's byline and the "Questions for you" checklist, which are notes
for the owner rather than for public readers.
"""
import html
import json
import re
import sys
from datetime import date
from pathlib import Path

import markdown

# id, name, short map label, pattern in the Location column. The earliest match
# in a location wins. Locations that match nothing get an entry of their own.
RIVERS = [
    ("salmon", "Sacramento salmon", "Sac salmon", r"Sacramento River salmon"),
    ("lower-sac", "Lower Sacramento", "Lower Sac", r"Lower Sac(?:ramento)?(?: River)?"),
    ("upper-sac", "Upper Sacramento", "Upper Sac", r"Upper Sac(?:ramento)?(?: River)?"),
    ("sacramento", "Sacramento River", "Sacramento", r"Sacramento River(?! salmon)"),
    ("trinity", "Trinity River", "Trinity", r"Trinity(?: River)?"),
    ("pit", "Pit River", "Pit", r"Pit River"),
    ("yuba", "Lower Yuba", "Yuba", r"(?:Lower )?Yuba(?: River)?"),
    ("american", "American River", "American", r"American River"),
    ("eel", "Main Eel", "Eel", r"(?:Main )?Eel(?: River)?"),
    ("mccloud", "Lower McCloud", "McCloud", r"(?:Lower )?McCloud(?: River)?"),
    ("feather", "Feather River", "Feather", r"Feather(?: River)?"),
    ("hat", "Hat Creek", "Hat Creek", r"Hat Creek"),
    ("rubicon", "Rubicon arm", "Rubicon", r"Rubicon(?: arm| River)?"),
    ("mokelumne", "Mokelumne River", "Mokelumne", r"(?:North Fork )?Mokelumne(?: River)?"),
    ("russian", "Russian River", "Russian", r"Russian River"),
    ("klamath", "Klamath River", "Klamath", r"Klamath(?: River)?"),
    ("putah", "Putah Creek", "Putah", r"Putah Creek"),
    ("folsom", "Folsom Lake", "Folsom Lake", r"Folsom Lake"),
    ("barge", "Barge Canal", "Barge Canal", r"Barge Canal(?: Recreation Access)?"),
]
GROUPS = [("well", "Fishing well"), ("fair", "Fair to tough"), ("recent", "Other recent reports"),
          ("wait", "Wait on these"), ("old", "Older reports")]
OLD_DAYS = 21

CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#0f1c22);--ink:light-dark(#0f2b36,#e6f0f2);--mut:light-dark(#4d6670,#9bb2ba);--line:light-dark(#d8e2e4,#26393f);--edge:light-dark(#a9bcc1,#41575f);--acc:light-dark(#d23b22,#ff7a5e);--hover:light-dark(#e6f0f3,#1a2d35)}
*{box-sizing:border-box;min-width:0}
[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 Overpass,system-ui,sans-serif;-webkit-text-size-adjust:100%;-webkit-tap-highlight-color:transparent}
h1,h2,h3,h4,p,ul,dl,dd{margin:0;padding:0}
h1,h2,h3{text-wrap:balance}p{text-wrap:pretty}
button{font:inherit;color:inherit;cursor:pointer}
a{color:inherit;text-underline-offset:.18em;text-decoration-color:color-mix(in srgb,currentColor 45%,transparent)}
a:hover{text-decoration-color:currentColor}
:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
.app{display:grid;grid-template-columns:minmax(360px,430px) minmax(0,1fr);height:100vh;height:100dvh}
aside{display:flex;flex-direction:column;height:100vh;height:100dvh;border-right:1px solid var(--line)}
header{flex:none;color:#fff;min-height:190px;padding:5rem 1.4rem 1rem;display:flex;flex-direction:column;justify-content:flex-end;background:linear-gradient(rgb(6 22 28/.05) 5%,rgb(6 22 28/.88)),var(--hero) center 45%/cover #17323c}
h1{font-size:1.7rem;line-height:1.1;font-weight:800;letter-spacing:-.015em}
.panel{flex:1;overflow-y:auto;overscroll-behavior:contain;padding:1rem 1.4rem 2.5rem}
.panel h2{font-size:1rem;font-weight:700;margin:1.5rem 0 .2rem}
.panel h3{font-size:1.05rem;margin:1.6rem 0 .3rem}
.panel h4{font-size:.95rem;margin:.9rem 0 .1rem}
.sub{color:var(--mut);font-size:.9rem;margin-top:.4rem}
.meta{color:var(--mut)}
.list,.posts,.flies{list-style:none}
.list button{width:calc(100% + 1.4rem);margin-inline:-.7rem;padding:.65rem .7rem;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:1rem;text-align:left;border:0;background:none;border-radius:10px;transition:background 120ms ease-out}
.list button:hover{background:var(--hover)}
.list strong{display:block;font-size:1.13rem;font-weight:700;line-height:1.25}
.list small{display:block;color:var(--mut);font-size:.88rem;line-height:1.35}
.list .g-well strong::after{content:"";display:inline-block;width:.55em;height:.55em;border-radius:50%;background:var(--acc);margin-left:.45em}
.list .fl{text-align:right;font-weight:600;white-space:nowrap}
.back{display:inline-flex;align-items:center;gap:.4rem;min-height:44px;border:0;background:none;padding:0 .6rem 0 0;font-weight:600}
.back svg,.x svg{width:16px;fill:none;stroke:currentColor;stroke-width:2}
.panel .big{font-size:2.1rem;line-height:1.05;font-weight:800;letter-spacing:-.02em;margin:.4rem 0 .2rem;outline:none}
dl{display:flex;flex-wrap:wrap;gap:.6rem 1.8rem;margin:1.1rem 0}
dt{font-size:.88rem;color:var(--mut)}dd{font-size:1.25rem;font-weight:700;line-height:1.2}
.btn{display:inline-flex;align-items:center;min-height:44px;padding:.5rem 1.1rem;background:var(--ink);color:var(--bg);border:0;border-radius:10px;font-weight:600;text-decoration:none;transition:transform 140ms ease-out,opacity 140ms ease-out}
.btn:hover{opacity:.88}.btn:active{transform:scale(.98)}
.flies li{display:flex;justify-content:space-between;gap:1rem;padding:.34rem 0;border-bottom:1px solid var(--line)}
.flies b{font-weight:500;color:var(--mut);white-space:nowrap}
.posts li{padding:.8rem 0;border-top:1px solid var(--line)}
.posts strong{display:block;line-height:1.3;margin-bottom:.2rem}
.notes{margin-top:2rem;border-top:1px solid var(--line);font-size:.93rem}
.notes ul{padding-left:1.1rem}.notes li,.notes p{margin-top:.45rem;overflow-wrap:anywhere}
.notes summary{cursor:pointer;font-weight:700;font-size:1rem;margin-top:1.5rem;min-height:44px;display:flex;align-items:center}
footer{margin-top:1.4rem;color:var(--mut)}
.seg{display:none}
.mapbox{position:relative;height:100%;isolation:isolate;background:#cfe0dc}
#map{height:100%;font:inherit;background:#cfe0dc}
#map .leaflet-control{font-size:13px;color:#0f2b36}
#map .leaflet-control a{color:#0f2b36}
.pin{display:grid;place-items:center;outline:none}
.pin i{display:block;width:18px;height:18px;border-radius:50%;background:#0f2b36;border:3px solid #fff;box-shadow:0 1px 4px rgb(8 34 44/.5);transition:transform 160ms cubic-bezier(.23,1,.32,1)}
.pin.g-well i{background:#d23b22}.pin.g-old i{background:#fff;border-color:#0f2b36}
.pin.hot i{transform:scale(1.45)}.pin:focus-visible i{outline:3px solid #d23b22;outline-offset:2px}
.pin span{position:absolute;left:34px;top:50%;transform:translateY(-50%);white-space:nowrap;font-weight:700;font-size:14px;line-height:1;padding:4px 6px;border-radius:5px;background:rgb(255 255 255/.9);color:#0f2b36}
.pin.left span{left:auto;right:34px}.pin.nolab span{display:none}.pin.hot span{display:block}
.tip{position:absolute;z-index:1100;width:min(310px,calc(100% - 16px));padding:.8rem .95rem;background:#0f2b36;color:#fff;border-radius:10px;font-size:.9rem;line-height:1.4;pointer-events:none}
.tip strong{display:block;font-size:1.05rem}.tip span{opacity:.82}.tip p{margin-top:.35rem}
.key{position:absolute;z-index:1000;left:10px;bottom:10px;padding:.5rem .7rem;border-radius:8px;background:rgb(255 255 255/.92);color:#0f2b36;font-size:.84rem;display:grid;gap:.1rem}
.key span::before{content:"";display:inline-block;width:.7em;height:.7em;margin-right:.5em;border-radius:50%;background:#0f2b36;border:2px solid #0f2b36}
.key .k1::before{background:#d23b22;border-color:#d23b22}.key .k3::before{background:#fff}
.nomap{position:absolute;inset:0;display:grid;place-items:center;text-align:center;padding:2rem;color:#0f2b36}
.card{display:none}
@media(max-width:859px){
.app{display:flex;flex-direction:column;height:auto;min-height:100vh;min-height:100dvh}
aside{display:contents}
header{min-height:130px;padding:2.8rem 1rem .8rem}h1{font-size:1.5rem}
.seg{order:1;display:flex;margin:.6rem 1rem;border:1px solid var(--edge);border-radius:10px;padding:3px;gap:2px}
.seg button{flex:1;border:0;background:none;min-height:44px;border-radius:8px;font-weight:600;color:var(--mut)}
.seg button[aria-pressed=true]{background:var(--ink);color:var(--bg)}
main{order:2;flex:1}
.mapbox{height:max(420px,calc(100vh - 202px));height:max(420px,calc(100dvh - 202px))}
.panel{order:3;overflow:visible;padding-inline:1rem}
[data-show=map] .panel,[data-show=list] main{display:none}
.card{display:block;position:fixed;left:10px;right:10px;bottom:12px;z-index:1200;background:var(--bg);border-radius:14px;padding:1rem 1.1rem;box-shadow:0 10px 34px rgb(8 34 44/.32);animation:rise 200ms cubic-bezier(.23,1,.32,1)}
.card strong{font-size:1.3rem;padding-right:2.5rem;display:block}
.acts{display:flex;align-items:center;gap:1.2rem;margin-top:.8rem}
.x{position:absolute;right:6px;top:6px;width:44px;height:44px;border:0;background:none}
.pin span{font-size:13px}
}
@keyframes rise{from{opacity:0;transform:translateY(12px)}}
@media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
"""

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>@@TITLE@@</title>
<meta name="description" content="@@DESC@@">
<meta property="og:title" content="@@TITLE@@">
<meta property="og:description" content="@@DESC@@">
<meta property="og:image" content="@@HERO@@">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230f2b36'/%3E%3Cpath d='M4 16c5-7 13-7 18 0l6-5v10l-6-5c-5 7-13 7-18 0z' fill='%23fff'/%3E%3Ccircle cx='10' cy='15' r='1.5' fill='%23d23b22'/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Overpass:wght@400..800&display=swap">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" crossorigin="">
<style>@@CSS@@</style>
</head>
<body>
<div class="app" data-show="map">
<aside><header style="--hero:url('@@HERO@@')"><h1>@@TITLE@@</h1><p>Updated @@UPDATED@@</p></header><div class="panel"></div></aside>
<div class="seg" role="group" aria-label="View"><button type="button" data-view="map" aria-pressed="true">Map</button><button type="button" data-view="list" aria-pressed="false">List</button></div>
<main><div class="mapbox"><div id="map" role="region" aria-label="Map of report locations"></div><div class="tip" hidden></div><p class="key"><span class="k1">Fishing well</span><span>Other recent reports</span><span class="k3">Older reports</span></p></div></main>
<section class="card" aria-live="polite" hidden></section>
</div>
<template id="intro">@@INTRO@@</template>
<template id="notes"><section class="notes">@@NOTES@@<footer>Compiled from public fly shop, guide and social media reports. Map pins are approximate public access points unless marked as named. Check CDFW regulations and closures before you go. @@CREDIT@@.</footer></section></template>
<noscript><style>.app{display:none}</style><div style="max-width:60rem;margin:auto;padding:1rem"><h1>@@TITLE@@</h1><p>Updated @@UPDATED@@</p>@@PLAIN@@</div></noscript>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" crossorigin=""></script>
<script>
const RIVERS = @@RIVERS@@;
const GROUPS = @@GROUPS@@;
@@JS@@
</script>
</body>
</html>
"""

JS = r"""
(function(){
  const $ = s => document.querySelector(s), all = s => [...document.querySelectorAll(s)];
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const link = (u, t, c) => '<a href="' + esc(u) + '" target="_blank" rel="noopener"' + (c ? ' class="' + c + '"' : '') + '>' + esc(t) + '</a>';
  const byId = Object.fromEntries(RIVERS.map(r => [r.id, r]));
  const app = $('.app'), panel = $('.panel'), card = $('.card'), tip = $('.tip'), box = $('.mapbox');
  const narrow = matchMedia('(max-width: 859px)'), still = matchMedia('(prefers-reduced-motion: reduce)');
  const mainRow = r => r.shop[0] || r.posts[0];
  let listScroll = 0, held = null, mapApi = null;

  /* ---- list and report panel ---- */
  function mark(id){ all('.pin').forEach(p => p.classList.toggle('hot', !!id && p.dataset.id === id)); }
  function view(s){
    app.dataset.show = s;
    all('[data-view]').forEach(b => b.setAttribute('aria-pressed', b.dataset.view === s));
    card.hidden = true;
  }
  function showList(){
    held = null; mark(null); card.hidden = true;
    panel.innerHTML = $('#intro').innerHTML + GROUPS.map(([g, t]) => {
      const rs = RIVERS.filter(r => r.group === g);
      return rs.length ? '<h2>' + esc(t) + '</h2><ul class="list">' + rs.map(r => {
        const label = g === 'fair' || g === 'wait' ? r.rate : r.flow ? r.date : '';
        return '<li><button type="button" data-go="' + r.id + '" class="g-' + g + '"><span><strong>' + esc(r.name) + '</strong><small>' + esc(r.line) + '</small></span><span class="fl">' + esc(r.flow || r.date) + (label ? '<small>' + esc(label) + '</small>' : '') + '</span></button></li>';
      }).join('') + '</ul>' : '';
    }).join('') + $('#notes').innerHTML;
    panel.scrollTop = listScroll;
    if (mapApi) mapApi.fitAll();
  }
  const pinNote = p => p === 'Named' ? 'Spot named or confirmed in the report' : 'Best guess at public access';
  function flies(row){
    if (!row.flies.length && !row.notes.length) return '<p class="sub">' + esc(row.tackle || 'No flies named in the report.') + '</p>';
    return row.flies.map(([label, items]) => (label ? '<h4>' + esc(label) + '</h4>' : '') + '<ul class="flies">' +
      items.map(([n, s]) => '<li><span>' + esc(n) + '</span>' + (s ? '<b>' + esc(s) + '</b>' : '') + '</li>').join('') + '</ul>').join('') +
      row.notes.map(n => '<p class="sub">' + esc(n) + '</p>').join('');
  }
  function showRiver(id){
    const r = byId[id], m = mainRow(r);
    if (panel.querySelector('.list')) listScroll = panel.scrollTop;
    held = id; mark(id); card.hidden = true;
    panel.innerHTML = '<button type="button" class="back" data-back><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M10 3L5 8l5 5"/></svg>All rivers</button>' +
      '<h2 class="big" tabindex="-1">' + esc(r.name) + '</h2><p class="meta">' + esc(r.place) + '</p><dl><div><dt>Fishing</dt><dd>' + esc(r.rate) + '</dd></div>' +
      (r.flow ? '<div><dt>' + (/°F/.test(r.flow) ? 'Water' : 'Flow') + '</dt><dd>' + esc(r.flow) + '</dd></div>' : '') +
      '<div><dt>' + (r.shop.length ? 'Report' : 'Post') + '</dt><dd>' + esc(r.date) + '</dd></div></dl>' +
      (m.map ? link(m.map[1], 'Open ' + m.map[0] + ' in Apple Maps', 'btn') + '<p class="sub">' + pinNote(m.pin) + '</p>' : '') +
      r.shop.map(s => '<h3>Conditions' + (r.shop.length > 1 ? ', ' + esc(s.date) : '') + '</h3><p>' + esc(s.text) + '</p><p class="sub">From ' + s.links.map(l => link(l[1], l[0])).join(', ') + '</p><h3>Flies and tackle</h3>' + flies(s)).join('') +
      (r.posts.length ? '<h3>Seen on social</h3><ul class="posts">' + r.posts.map(p => '<li><strong>' + esc(p.title) + '</strong><p>' + esc(p.text) + '</p>' + (p.tackle ? '<p class="sub">' + esc(p.tackle) + '</p>' : '') +
        '<p class="sub">' + esc(p.date) + ', ' + p.links.map(l => link(l[1], l[0])).join(', ') + (p.map ? '. ' + link(p.map[1], p.map[0]) + ' in Apple Maps (' + esc(p.pin.toLowerCase()) + ' pin)' : '') + '</p></li>').join('') + '</ul>' : '');
    panel.scrollTop = 0;
    if (narrow.matches) { view('list'); scrollTo(0, 0); }
    if (mapApi) mapApi.focus(r);
  }
  // Each river has its own address (#trinity), so the back button and shared links work.
  function route(){
    const id = location.hash.slice(1);
    if (Object.hasOwn(byId, id)) showRiver(id); else showList();
  }
  function go(id){ if (location.hash === '#' + id) route(); else location.hash = id; }
  function clearHash(){ if (location.hash) history.pushState(null, '', location.pathname + location.search); showList(); }

  document.addEventListener('click', e => {
    const g = e.target.closest('[data-go]'), v = e.target.closest('[data-view]');
    if (g) { go(g.dataset.go); const h = panel.querySelector('.big'); if (h) h.focus({preventScroll: true}); }
    else if (e.target.closest('[data-back]')) { const id = held; clearHash(); const b = panel.querySelector('[data-go="' + id + '"]'); if (b) b.focus({preventScroll: narrow.matches ? false : true}); }
    else if (e.target.closest('[data-x]')) { card.hidden = true; mark(null); }
    else if (v) { if (held) clearHash(); view(v.dataset.view); }
  });
  panel.addEventListener('pointerover', e => { const g = e.target.closest('[data-go]'); if (g && e.pointerType === 'mouse') mark(g.dataset.go); });
  panel.addEventListener('pointerleave', () => mark(held));
  addEventListener('hashchange', route);
  addEventListener('popstate', route);

  /* ---- map ---- */
  const cut = (t, n) => t.length > n ? t.slice(0, n).replace(/[\s,;]+\S*$/, '') + '…' : t;
  function openCard(r){
    const m = mainRow(r); mark(r.id); card.hidden = false;
    card.innerHTML = '<button type="button" class="x" aria-label="Close" data-x><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8"/></svg></button><strong>' + esc(r.name) + '</strong><p class="meta">' + esc([r.rate, r.date, r.flow].filter(Boolean).join(', ')) + '</p><p>' + esc(r.line) + '</p><div class="acts"><button type="button" class="btn" data-go="' + r.id + '">Full report</button>' + (m.map ? link(m.map[1], 'Apple Maps') : '') + '</div>';
  }
  function initMap(){
    if (!window.L) { $('#map').innerHTML = '<p class="nomap">The map could not load. Every report still has an Apple Maps link in the list.</p>'; $('.key').hidden = true; return; }
    const map = L.map('map', {zoomControl: false, zoomAnimation: !still.matches, zoomSnap: .25, minZoom: 5});
    map.setView([39.9, -122.2], 7); // Markers need a view; the real one is set once the map has a size.
    L.control.zoom({position: 'topleft'}).addTo(map);
    // Several basemaps from different providers, so one blocked or failing
    // tile server never leaves the map blank.
    const OSM = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
    const esri = n => 'https://server.arcgisonline.com/ArcGIS/rest/services/' + n + '/MapServer/tile/{z}/{y}/{x}';
    const bases = [
      ['Topo', L.tileLayer(esri('World_Topo_Map'), {maxZoom: 19, attribution: 'Tiles &copy; Esri'})],
      ['Streets', L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png', {maxZoom: 19, subdomains: 'abcd', attribution: OSM + ' &copy; <a href="https://carto.com/attributions">CARTO</a>'})],
      ['Satellite', L.tileLayer(esri('World_Imagery'), {maxZoom: 19, attribution: 'Imagery &copy; Esri, Maxar, Earthstar Geographics'})],
      ['OpenStreetMap', L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom: 19, referrerPolicy: 'strict-origin-when-cross-origin', attribution: OSM})]
    ];
    let current = 0;
    const loads = bases.map(() => 0), errors = bases.map(() => 0);
    bases.forEach(([name, layer], k) => {
      layer.on('tileload', () => { loads[k]++; });
      layer.on('tileerror', () => {
        errors[k]++;
        // Switch to the next provider if this one keeps failing and has loaded nothing.
        if (k !== current || loads[k] > 0 || errors[k] < 3 || current >= bases.length - 1) return;
        current = k + 1;
        map.removeLayer(layer);
        bases[current][1].addTo(map);
      });
    });
    map.on('baselayerchange', e => { current = bases.findIndex(b => b[1] === e.layer); });

    // One pin per river at each distinct place. The river's main pin carries its name.
    const spots = new Map();
    RIVERS.forEach(r => [...r.shop, ...r.posts].forEach(row => {
      if (!row.ll) return;
      const k = r.id + row.ll.map(n => n.toFixed(4));
      if (!spots.has(k)) spots.set(k, {r, ll: row.ll, rows: [], main: row === mainRow(r)});
      spots.get(k).rows.push(row);
    }));
    const hide = () => { tip.hidden = true; mark(held); };
    const pins = [...spots.values()].map(s => {
      const m = L.marker(s.ll, {alt: s.r.name + ', ' + s.r.rate, riseOnHover: true, zIndexOffset: (s.main ? 500 : 0) + (s.r.group === 'well' ? 200 : 0),
        icon: L.divIcon({className: 'pin nolab g-' + s.r.group, iconSize: [36, 36], html: '<i></i>' + (s.main ? '<span>' + esc(s.r.short) + '</span>' : '')})}).addTo(map);
      const el = m.getElement();
      el.dataset.id = s.r.id;
      el.setAttribute('aria-label', s.r.name + ', ' + s.r.rate);
      const show = () => {
        mark(s.r.id);
        const row = s.rows[0], fl = row.flies.flatMap(f => f[1].map(i => i.join(' ').trim())).join(', ') || row.tackle;
        tip.innerHTML = '<strong>' + esc(s.r.name) + '</strong><span>' + esc([s.r.rate, row.date, row === mainRow(s.r) ? s.r.flow : ''].filter(Boolean).join(', ')) + '</span><p>' + esc(cut(row.text, 170)) + '</p>' + (fl ? '<p><b>Flies and tackle</b> ' + esc(cut(fl, 110)) + '</p>' : '') + (s.rows.length > 1 ? '<p>+ ' + (s.rows.length - 1) + ' more here</p>' : '');
        tip.hidden = false;
        const b = box.getBoundingClientRect(), p = el.getBoundingClientRect(), y = p.top - b.top;
        tip.style.left = Math.max(8, Math.min(b.width - tip.offsetWidth - 8, p.left + p.width / 2 - b.left - tip.offsetWidth / 2)) + 'px';
        tip.style.top = (y - tip.offsetHeight - 4 > 8 ? y - tip.offsetHeight - 4 : y + p.height + 4) + 'px';
      };
      el.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') show(); });
      el.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse') hide(); });
      el.addEventListener('focus', () => { if (el.matches(':focus-visible')) show(); });
      el.addEventListener('blur', () => { tip.hidden = true; if (card.hidden) mark(held); });
      m.on('click', () => { tip.hidden = true; if (narrow.matches) openCard(s.r); else go(s.r.id); });
      return {s, el};
    });
    // Show a name only where it covers no pin or other name; try the right side, then the left.
    function labels(){
      const hit = (a, b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
      const frame = box.getBoundingClientRect(), dots = pins.map(p => p.el.querySelector('i').getBoundingClientRect()), used = [];
      const rank = GROUPS.map(g => g[0]);
      pins.map((p, i) => ({...p, i})).filter(p => p.s.main).sort((a, b) => rank.indexOf(a.s.r.group) - rank.indexOf(b.s.r.group)).forEach(({el, i}) => {
        const ok = ['', 'left'].some(side => {
          el.classList.remove('nolab'); el.classList.toggle('left', side === 'left');
          const r = el.querySelector('span').getBoundingClientRect();
          if (r.left < frame.left || r.right > frame.right || dots.some((d, j) => j !== i && hit(r, d)) || used.some(u => hit(r, u))) return false;
          used.push(r); return true;
        });
        if (!ok) { el.classList.add('nolab'); el.classList.remove('left'); }
      });
    }
    map.on('zoomend moveend', labels);
    map.on('movestart', () => { tip.hidden = true; });
    map.on('click', () => { card.hidden = true; mark(held); });

    const everything = L.latLngBounds([...spots.values()].map(s => s.ll));
    let ready = false;
    const move = {animate: !still.matches};
    mapApi = {
      fitAll(){ if (ready) map.fitBounds(everything, {paddingTopLeft: [40, 40], paddingBottomRight: [70, 40], ...move}); },
      focus(r){
        const pts = [...r.shop, ...r.posts].filter(x => x.ll).map(x => x.ll);
        if (ready && pts.length) map.fitBounds(L.latLngBounds(pts), {padding: [90, 90], maxZoom: 11, ...move});
      }
    };
    // The map can start out hidden on a phone, so wait until it has a size.
    new ResizeObserver(() => {
      if (!box.clientWidth) return;
      map.invalidateSize();
      if (!ready) {
        ready = true;
        map.fitBounds(everything, {paddingTopLeft: [40, 40], paddingBottomRight: [70, 40], animate: false});
        bases[0][1].addTo(map);
        L.control.layers(Object.fromEntries(bases), null, {position: 'topright', collapsed: true}).addTo(map);
        if (held) mapApi.focus(byId[held]);
        if (document.fonts) document.fonts.ready.then(labels);
      } else labels();
    }).observe(box);
  }

  initMap();
  route();
})();
"""


HIDDEN_COLUMNS = re.compile(r"clue", re.I)


def split_row(line: str) -> list:
    # Split a Markdown table row on pipes that are not escaped.
    cells = re.split(r"(?<!\\)\|", line.strip())
    return cells[1:-1]


def drop_hidden_columns(text: str) -> str:
    """Remove table columns whose header names the clues used for a pin."""
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        if line.lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            header = split_row(line)
            keep = [k for k, h in enumerate(header) if not HIDDEN_COLUMNS.search(h)]
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                cells = split_row(lines[i])
                out.append("|" + "|".join(cells[k] for k in keep if k < len(cells)) + "|")
                i += 1
            continue
        out.append(line)
        i += 1
    return "\n".join(out)


LL = re.compile(r"\((https://maps\.apple\.com/\?[^)]*?ll=(-?[0-9.]+),(-?[0-9.]+)[^)]*)\)")
LINK = re.compile(r"\[([^\]]*)\]\(((?:[^()]|\([^()]*\))*)\)")
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def plain(cell: str) -> str:
    return LINK.sub(r"\1", cell).replace("\\", "").replace("**", "").strip()


def parse_date(text: str):
    """Last day named in "Dec 24, 2026", "Dec 12 to 21, 2026" or "Dec 28 to Jan 3, 2027"."""
    year = re.search(r"\b(20\d\d)\b", text)
    months = re.findall(r"\b(" + "|".join(MONTHS) + r")", text)
    days = re.findall(r"\b(\d{1,2})\b", text)
    if not (year and months and days):
        return None
    try:
        return date(int(year.group(1)), MONTHS.index(months[-1]) + 1, int(days[-1]))
    except ValueError:
        return None


def upper_first(s: str) -> str:
    return s[:1].upper() + s[1:]


def sentences(text: str) -> list:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9#])", text) if s.strip()]


def parse_flies(text: str):
    """Turn the flies cell into labelled lists, plus notes that are not flies."""
    if not text or re.search(r"not (?:in|stated)|^salmon tackle", text, re.I):
        return [], []
    lists, notes = [], []
    for s in sentences(text):
        s = s.rstrip(".")
        if re.search(r"\b(with|have|has|had|produced|rod|wt)\b", s):
            notes.append(s)
            continue
        label = ""
        m = re.match(r"([^:,#]{3,40}): (.+)", s)
        if m:
            label, s = m.groups()
        items = []
        for part in re.split(r"[,;]\s+", re.sub(r"^Also ", "", s)):
            two = re.match(r"([A-Z][^#]*) and (.+)$", part)
            items += two.groups() if two else [re.sub(r"^and ", "", part)]
        out = []
        for it in items:
            size = re.search(r"#\d+(?:-\d+)?", it)
            name = re.sub(r"\s+", " ", re.sub(r"#\d+(?:-\d+)?", "", it)).strip()
            out.append([upper_first(name), size.group(0) if size else ""])
        if lists and not label and not lists[-1][0]:
            lists[-1][1].extend(out)
        else:
            lists.append([label, out])
    return lists, notes


def summary(text: str) -> str:
    """A short line for the list: the first sentences that say more than a rating or a flow."""
    s = [x for x in sentences(text) if not re.match(r"(Rated \w+|Older report)\.$", x)]
    if len(s) > 1 and re.match(r"(About )?[\d,]+ cfs", s[0]) and "blow out" not in s[0]:
        s = s[1:]
    out = ""
    for x in s:
        if len(out) > 35 and len(out) + len(x) > 105:
            break
        out = (out + " " + x).strip()
        if len(out) > 60:
            break
    return out if len(out) <= 135 else re.sub(r"[\s,;:]+\S*$", "", out[:125]) + "…"


def rate(e: dict, intro: str, today) -> tuple:
    """Group and label for a river, from the words of its newest shop or guide report."""
    shop = e["shop"]
    text = " ".join(r["text"] for r in (shop or e["posts"]))
    newest = max((r["day"] for r in shop + e["posts"] if r["day"]), default=None)
    if newest and today and (today - newest).days > OLD_DAYS or shop and "Older report" in text and not e["posts"]:
        return "old", "Older report"
    if re.search(r"\bblow(?:n|ing)? out\b", text):
        return "wait", "Blowing out"
    if re.search(r"season\b[^.]{0,80}\bclosed\b", text):
        return "wait", "Season closed"
    if re.search(r"\bwon[’']t fish\b", text):
        return "wait", "High water"
    m = re.search(r"\b(" + "|".join(MONTHS) + r") (\d{1,2}) [\w-]+ opener", text)
    if m and today:
        opens = date(today.year, MONTHS.index(m.group(1)) + 1, int(m.group(2)))
        if opens < today and (today - opens).days > 180:
            opens = opens.replace(year=today.year + 1)
        if opens > today:
            return "wait", f"Opens {m.group(1)} {m.group(2)}"
    if not shop:
        return "recent", "Social post" if len(e["posts"]) == 1 else "Social posts"
    best = re.search(r"([^.;]*)\b(?:is|are) fishing (?:best|well)\b", intro)
    if best and re.search(r"\b" + re.escape(e["short"]) + r"\b", best.group(1)):
        return "well", "Fishing well"
    # Sentences about how it fished before a storm don't rate it now.
    text = " ".join(x for x in re.split(r"(?<=\.)\s+", text) if not re.match(r"Before\b", x))
    if re.search(r"\b(rated fair)\b", text, re.I):
        return "fair", "Fair"
    if re.search(r"\b(sparse|tough|sluggish|slow fishing|rated (?:poor|slow))\b", text, re.I):
        return "fair", "Tough"
    if re.search(r"(?<!not )\b(rated (?:good|great|excellent)|(?:good|great|excellent) fishing|fishing (?:well|great))\b", text, re.I):
        return "well", "Fishing well"
    return "recent", "Recent report"


def collect(text: str) -> list:
    """Read every table row, in order, and sort the rows under their rivers."""
    entries, lines, i = {}, text.split("\n"), 0
    while i < len(lines):
        if not (lines[i].lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1])):
            i += 1
            continue
        header = [plain(h).lower() for h in split_row(lines[i])]
        i += 2
        while i < len(lines) and lines[i].lstrip().startswith("|"):
            row = dict(zip(header, split_row(lines[i])))
            i += 1
            if "location" not in row:
                continue
            title = plain(row["location"])
            hits = [(m.start(), k) for k, r in enumerate(RIVERS) for m in [re.search(r[3], title, re.I)] if m]
            if hits:
                rid, name, short, pat = RIVERS[min(hits)[1]]
                place = re.sub(pat, "", title, count=1, flags=re.I)
                place = re.sub(r"\s*,\s+(?=(?:near|above|below|at|in|off)\b)", " ", re.sub(r"\s+", " ", place))
                place = upper_first(place.strip(" ,;"))
            else:
                name, _, place = title.partition(",")
                short, place = name, upper_first(place.strip())
                rid = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
            e = entries.setdefault(rid, {"id": rid, "name": name, "short": short, "shop": [], "posts": []})
            pin = LL.search(row.get("map", ""))
            when = plain(row.get("report date") or row.get("post date") or "")
            cond = plain(row.get("conditions", ""))
            social = "post" in row
            lists, notes = ([], []) if social else parse_flies(plain(row.get("flies and tackle", "")))
            tackle = plain(row.get("flies and tackle", ""))
            e["posts" if social else "shop"].append({
                "title": title, "place": place, "text": cond, "day": parse_date(when),
                "date": re.sub(r",? 20\d\d$", "", when),
                "flies": lists, "notes": notes,
                "tackle": "" if re.match(r"not in", tackle, re.I) else tackle,
                "links": [[plain(a), u] for a, u in LINK.findall(row.get("post") or row.get("source") or "")],
                "pin": plain(row.get("pin", "")),
                "map": [plain(LINK.search(row["map"]).group(1)), pin.group(1)] if pin else None,
                "ll": [float(pin.group(2)), float(pin.group(3))] if pin else None})
    return list(entries.values())


def rivers(text: str, intro: str, today) -> list:
    out = []
    for e in collect(text):
        e["posts"].sort(key=lambda r: r["day"] or date.min, reverse=True)
        e["shop"].sort(key=lambda r: r["day"] or date.min, reverse=True)
        e["group"], e["rate"] = rate(e, intro, today)
        main = (e["shop"] or e["posts"])[0]
        flow = re.search(r"(?:\b[Aa]bout )?[\d,]+ cfs|\b(?:low|mid|high) \d0s °F", main["text"])
        e.update(place=main["place"], date=main["date"], line=summary(main["text"]),
                 flow=upper_first(flow.group(0)) if flow else "")
        for r in e["shop"] + e["posts"]:
            r.pop("day")
        out.append(e)
    order = [g for g, _ in GROUPS]
    # Rivers named as fishing best keep the order the introduction gives them.
    named = lambda e: intro.find(e["short"]) if e["group"] == "well" and e["short"] in intro else 9999
    return sorted(out, key=lambda e: (order.index(e["group"]), named(e)))


def section(text: str, name: str) -> str:
    m = re.search(rf"^## {re.escape(name)}\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1) if m else ""


def without_tables(text: str) -> str:
    return "\n".join(l for l in text.split("\n") if not l.lstrip().startswith("|")).strip()


def to_html(md: str) -> str:
    out = markdown.markdown(md, extensions=["tables", "sane_lists"])
    return re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', out)


def build(site: Path) -> None:
    cfg = json.loads((site / "site.json").read_text(encoding="utf-8"))
    lines = (site / "report.md").read_text(encoding="utf-8").splitlines()
    # The second non-empty line is "Dec 18, 2026 · @Name": keep only the date.
    rest = lines[1:]
    k = next(i for i, l in enumerate(rest) if l.strip())
    updated = rest[k].split("·")[0].strip()
    text = "\n".join(rest[k + 1:])
    # Owner-only parts: an "Open questions" section and the "Questions for you" checklist.
    text = re.sub(r"\n## Open questions\n.*?(?=\n## |\Z)", "\n", text, flags=re.S)
    text = re.sub(r"\nQuestions for you:\n(?:\s*[-*] .*\n?)+", "\n", text)
    text = drop_hidden_columns(text.replace("## Guesses and open questions", "## Notes on the pins"))

    intro = without_tables(section(text, "Running list"))
    social = next((h for h in re.findall(r"^## (.+)$", text, re.M) if h.startswith("From ")), "")
    data = rivers(text, plain(intro), parse_date(updated))
    if not data or not any(r["ll"] for e in data for r in e["shop"] + e["posts"]):
        sys.exit("No report rows with map links found in report.md; index.html left unchanged.")
    notes = "".join(f"<h2>{html.escape(t)}</h2>{to_html(b)}" for t, b in [
        ("Notes on the pins", section(text, "Notes on the pins")),
        ("How to read this", section(text, "How to read this list")),
        ("Social posts", without_tables(section(text, social)) if social else "")] if b.strip())
    if section(text, "Sources").strip():
        notes += f"<details><summary>Sources</summary>{to_html(section(text, 'Sources'))}</details>"
    esc = lambda s: html.escape(s, quote=True)
    js = lambda v: json.dumps(v, ensure_ascii=False).replace("</", "<\\/")
    values = {"TITLE": esc(cfg["title"]), "DESC": esc(cfg["tagline"]), "HERO": esc(cfg["hero"]), "CREDIT": cfg["credit_html"],
              "UPDATED": esc(updated), "INTRO": to_html(intro), "NOTES": notes, "PLAIN": to_html(text),
              "RIVERS": js(data), "GROUPS": js(GROUPS), "CSS": CSS, "JS": JS}
    out = re.sub(r"@@([A-Z]+)@@", lambda m: values[m.group(1)], PAGE)
    (site / "index.html").write_text(out, encoding="utf-8")
    print(f"built {site / 'index.html'}")
    for e in data:
        print(f"  {e['rate']:14} {e['name']} ({len(e['shop'])} shop, {len(e['posts'])} social)")


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "."))
