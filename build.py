#!/usr/bin/env python3
"""Build index.html from report.md (a Markdown export of the Claude Doc).

Usage: python3 build.py <site-dir>  (reads report.md and site.json)
Needs: pip install markdown
Drops the doc's byline and any "open questions" section, which are notes
for the owner rather than for public readers.
"""
import html
import re
import sys
from pathlib import Path

import json

import markdown

CSS = """
:root{--bg:#f6f4ef;--card:#fff;--ink:#1d2a2a;--muted:#5d6b6b;--line:#e2ddd2;--accent:#1f6f6b;--chip:#e8f1ef}
@media (prefers-color-scheme:dark){:root{--bg:#121716;--card:#1a2120;--ink:#e6ecea;--muted:#9aa8a6;--line:#2b3533;--accent:#6cc3bd;--chip:#21302e}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
header{position:relative;color:#fff;min-height:min(62vh,520px);display:flex;align-items:flex-end;background:#0d2a2a center/cover no-repeat;background-image:linear-gradient(180deg,rgba(5,20,22,.15) 0%,rgba(5,20,22,.35) 45%,rgba(5,20,22,.88) 100%),var(--hero)}
header .wrap{max-width:1200px;width:100%;margin:0 auto;padding:3rem 1.2rem 2rem}
header .kicker{display:inline-block;font-size:.78rem;font-weight:700;letter-spacing:.14em;text-transform:uppercase;background:rgba(255,255,255,.16);backdrop-filter:blur(4px);padding:.3rem .7rem;border-radius:999px;margin-bottom:.9rem}
header h1{margin:0 0 .5rem;font-size:clamp(2rem,5.5vw,3.6rem);line-height:1.05;letter-spacing:-.02em;text-shadow:0 2px 18px rgba(0,0,0,.45)}
header .tagline{margin:0 0 1rem;font-size:clamp(1rem,2.2vw,1.25rem);max-width:46rem;opacity:.95}
header .meta{font-size:.9rem;opacity:.85}
header .credit{position:absolute;right:.8rem;top:.6rem;font-size:.72rem;opacity:.75}
header .credit a{color:#fff}
main{max-width:1200px;margin:0 auto;padding:1.2rem}
h2{margin:2.2rem 0 .6rem;padding-bottom:.3rem;border-bottom:2px solid var(--line);font-size:1.35rem}
h3{margin:1.6rem 0 .5rem;font-size:1.1rem}
a{color:var(--accent)}
.table-wrap{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:10px;margin:1rem 0}
table{border-collapse:collapse;width:100%;font-size:.92rem}
th,td{text-align:left;vertical-align:top;padding:.6rem .7rem;border-bottom:1px solid var(--line)}
th{position:sticky;top:0;background:var(--chip);font-weight:600;white-space:nowrap}
tr:last-child td{border-bottom:0}
td:first-child{font-weight:600;min-width:11rem}
.viewbar{position:sticky;top:0;z-index:1100;background:var(--bg);border-bottom:1px solid var(--line)}
.viewbar .wrap{max-width:1200px;margin:0 auto;padding:.7rem 1.2rem;display:flex;align-items:center;gap:1rem;flex-wrap:wrap}
.seg{display:inline-flex;background:var(--card);border:1px solid var(--line);border-radius:999px;padding:3px}
.seg button{font:inherit;font-weight:600;font-size:.92rem;border:0;background:transparent;color:var(--muted);padding:.42rem 1.1rem;border-radius:999px;cursor:pointer}
.seg button[aria-pressed="true"]{background:var(--accent);color:#fff}
.viewbar .count{color:var(--muted);font-size:.88rem}
#mapview{max-width:1200px;margin:0 auto;padding:1rem 1.2rem}
#map{height:min(72vh,720px);border-radius:12px;border:1px solid var(--line)}
.legend{display:flex;gap:1.2rem;flex-wrap:wrap;margin:.8rem 0 0;color:var(--muted);font-size:.88rem}
.legend span::before{content:"";display:inline-block;width:.8rem;height:.8rem;border-radius:50%;margin-right:.4rem;vertical-align:-1px;background:var(--c);border:2px solid #fff;box-shadow:0 0 0 1px rgba(0,0,0,.3)}
.maphint{color:var(--muted);font-size:.85rem;margin:.5rem 0 0}
.leaflet-tooltip.fish-tip,.leaflet-popup-content{max-width:340px;white-space:normal;font:13px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;color:#1d2a2a}
.fish-tip{width:320px}
.tip-entry+.tip-entry{border-top:1px solid #ddd;margin-top:.5rem;padding-top:.5rem}
.tip-entry h4{margin:0 0 .25rem;font-size:14px}
.tip-entry .grp{display:inline-block;font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:#fff;border-radius:4px;padding:1px 6px;margin-bottom:.3rem}
.tip-entry dl{margin:0;display:grid;grid-template-columns:auto 1fr;gap:.1rem .5rem}
.tip-entry dt{font-weight:600;color:#5d6b6b}
.tip-entry dd{margin:0}
[hidden]{display:none!important}
footer{max-width:1200px;margin:2rem auto;padding:1rem 1.2rem;color:var(--muted);font-size:.85rem;border-top:1px solid var(--line)}
@media (max-width:700px){th,td{padding:.5rem}}
.hint-touch{display:none}
@media (hover:none),(pointer:coarse){.hint-hover{display:none}.hint-touch{display:inline}}
@media (max-width:760px){
  body{font-size:15px}
  header{min-height:auto}
  header .wrap{padding:3.2rem 1rem 1.3rem}
  header .kicker{font-size:.68rem;margin-bottom:.6rem}
  header .tagline{font-size:.98rem;margin-bottom:.6rem}
  header .credit{font-size:.62rem;left:.8rem;right:.8rem;text-align:right}
  main,#mapview{padding:.8rem}
  .viewbar .wrap{padding:.55rem .8rem;justify-content:space-between}
  .viewbar .wrap{flex-wrap:nowrap;gap:.6rem}
  .seg{flex:0 1 210px}.seg button{flex:1;padding:.5rem .8rem}
  .viewbar .count{font-size:.8rem;white-space:nowrap}
  h2{font-size:1.18rem;margin-top:1.8rem}
  #map{height:calc(100svh - 150px);min-height:380px;border-radius:10px}
  .legend{gap:.7rem;font-size:.82rem}
  /* Tables become one card per row */
  .table-wrap{background:transparent;border:0;overflow:visible}
  .table-wrap table,.table-wrap tbody,.table-wrap tr,.table-wrap td{display:block;width:100%}
  .table-wrap thead{display:none}
  .table-wrap tr{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:.7rem .85rem;margin:0 0 .75rem}
  .table-wrap td{border:0;padding:.22rem 0;display:grid;grid-template-columns:7.2rem 1fr;gap:.6rem}
  .table-wrap td::before{content:attr(data-label);font-weight:600;color:var(--muted);font-size:.85rem}
  .table-wrap td:first-child{display:block;font-size:1.05rem;padding-bottom:.4rem;margin-bottom:.25rem;border-bottom:1px solid var(--line)}
  .table-wrap td:first-child::before{content:none}
  .table-wrap td:empty{display:none}
}
"""

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" crossorigin="">
<style>{css}</style>
</head>
<body>
<header style="--hero:url('{hero}')"><div class="credit">{credit}</div><div class="wrap"><span class="kicker">{kicker}</span><h1>{title}</h1><p class="tagline">{tagline}</p><div class="meta">Updated {updated}</div></div></header>
<nav class="viewbar" aria-label="View"><div class="wrap"><div class="seg" role="group"><button type="button" data-view="list" aria-pressed="true">List</button><button type="button" data-view="map" aria-pressed="false">Map</button></div><span class="count">{count} spots on the map</span></div></nav>
<section id="mapview" hidden><div id="map" role="region" aria-label="Map of report locations"></div><div class="legend">{legend}</div><p class="maphint"><span class="hint-hover">Hover over a pin to see the report; click it for full details.</span><span class="hint-touch">Tap a pin to see the report.</span> Pins are approximate public access points unless the report pins an exact spot.</p></section>
<main id="listview">
{body}
</main>
<footer>Header image: {credit}. Compiled from public fly shop, guide, charter and social media reports. Map pins are approximate public access points, not exact holes. Check CDFW regulations and closures before you go.</footer>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" crossorigin=""></script>
<script>
const SPOTS = {spots};
const GROUPS = {groups};
{js}
</script>
</body>
</html>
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


COLORS = ["#1f6f6b", "#e07a1f", "#7b4fd1", "#c2384f"]
TITLE_KEYS = ("location", "exact spot", "spot")
SKIP_KEYS = ("map",)
LL = re.compile(r"\(https://maps\.apple\.com/\?[^)]*?ll=(-?[0-9.]+),(-?[0-9.]+)[^)]*\)")


def plain(cell: str) -> str:
    cell = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", cell)
    return cell.replace("\\", "").replace("**", "").strip()


def collect_spots(text: str):
    """Find every table row with an Apple Maps link and return map points."""
    spots, groups, heading = [], [], ""
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("#"):
            heading = line.lstrip("#").strip()
        if line.lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            header = [plain(h) for h in split_row(line)]
            i += 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                cells = split_row(lines[i])
                m = next((LL.search(c) for c in cells if LL.search(c)), None)
                if m:
                    if heading not in groups:
                        groups.append(heading)
                    fields = []
                    title = ""
                    for h, c in zip(header, cells):
                        key = h.lower()
                        if key in SKIP_KEYS or HIDDEN_COLUMNS.search(h):
                            continue
                        if not title and key in TITLE_KEYS:
                            title = plain(c)
                            continue
                        fields.append([h, plain(c)])
                    url = re.search(r"\((https://maps\.apple\.com/[^)]*)\)", next(c for c in cells if LL.search(c))).group(1)
                    spots.append({"lat": float(m.group(1)), "lng": float(m.group(2)), "title": title or plain(cells[0]),
                                  "group": groups.index(heading), "fields": fields, "url": url})
                i += 1
            continue
        i += 1
    return spots, groups


JS = r"""
(function(){
  const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const COLORS = %s;
  let map;
  const canHover = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
  const small = window.matchMedia('(max-width: 760px)').matches;
  const cut = (t, n) => t.length > n ? t.slice(0, n).replace(/\s+\S*$/, '') + '…' : t;
  function entry(s, full){
    const c = COLORS[s.group %% COLORS.length];
    return '<div class="tip-entry"><span class="grp" style="background:'+c+'">'+esc(GROUPS[s.group])+'</span><h4>'+esc(s.title)+'</h4><dl>'+
      s.fields.map(f => '<dt>'+esc(f[0])+'</dt><dd>'+esc(full ? f[1] : cut(f[1], 170))+'</dd>').join('')+'</dl></div>';
  }
  function initMap(){
    if (map) { map.invalidateSize(); return; }
    map = L.map('map', {scrollWheelZoom: !small, tap: true});
    // Several basemaps from different providers, so one blocked or failing
    // tile server never leaves the map blank.
    const OSM = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
    const bases = [
      ['Topo', L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}',
        {maxZoom: 19, attribution: 'Tiles &copy; Esri'})],
      ['Streets', L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png',
        {maxZoom: 19, subdomains: 'abcd', attribution: OSM + ' &copy; <a href="https://carto.com/attributions">CARTO</a>'})],
      ['Satellite', L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        {maxZoom: 19, attribution: 'Imagery &copy; Esri, Maxar, Earthstar Geographics'})],
      ['OpenStreetMap', L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',
        {maxZoom: 19, referrerPolicy: 'strict-origin-when-cross-origin', attribution: OSM})]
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
    bases[0][1].addTo(map);
    map.on('baselayerchange', e => { current = bases.findIndex(b => b[1] === e.layer); });
    L.control.layers(Object.fromEntries(bases), null, {position: 'topright', collapsed: true}).addTo(map);
    const byPos = new Map();
    SPOTS.forEach(s => { const k = s.lat.toFixed(4)+','+s.lng.toFixed(4); if(!byPos.has(k)) byPos.set(k, []); byPos.get(k).push(s); });
    const bounds = [];
    byPos.forEach(list => {
      const s = list[0];
      const m = L.circleMarker([s.lat, s.lng], {radius: list.length > 1 ? 10 : 8, color: '#fff', weight: 2,
        fillColor: COLORS[s.group %% COLORS.length], fillOpacity: .95}).addTo(map);
      const html = list.map(e => entry(e, false)).join('');
      const fullHtml = list.map(e => entry(e, true)).join('');
      if (canHover) m.bindTooltip(html + '<p style="margin:.4rem 0 0;color:#5d6b6b">Click the pin for full details.</p>', {className: 'fish-tip', direction: 'auto', sticky: false, opacity: 1});
      m.bindPopup(fullHtml + '<p style="margin:.5rem 0 0"><a href="'+esc(s.url)+'" target="_blank" rel="noopener">Open in Apple Maps</a></p>',
        {maxWidth: Math.min(340, window.innerWidth - 60), maxHeight: Math.min(420, Math.round(window.innerHeight * 0.55)), autoPanPadding: [20, 70]});
      m.on('click', () => m.closeTooltip());
      bounds.push([s.lat, s.lng]);
    });
    map.fitBounds(bounds, {padding: small ? [24, 24] : [60, 60]});
  }
  function show(view){
    document.querySelectorAll('.seg button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.view === view)));
    document.getElementById('listview').hidden = view !== 'list';
    document.getElementById('mapview').hidden = view !== 'map';
    if (view === 'map') initMap();
    history.replaceState(null, '', view === 'map' ? '#map' : location.pathname + location.search);
  }
  document.querySelectorAll('.seg button').forEach(b => b.addEventListener('click', () => show(b.dataset.view)));
  if (location.hash === '#map') show('map');
})();
""" % json.dumps(COLORS)


def label_cells(m) -> str:
    """Give every td a data-label with its column header, for the mobile card layout."""
    tbl = m.group(0)
    heads = [re.sub(r"<[^>]+>", "", h).strip() for h in re.findall(r"<th[^>]*>(.*?)</th>", tbl, flags=re.S)]

    def row(rm):
        k = -1

        def cell(cm):
            nonlocal k
            k += 1
            label = html.escape(heads[k] if k < len(heads) else "", quote=True)
            return f'<td{cm.group(1)} data-label="{label}">'
        return re.sub(r"<td([^>]*)>", cell, rm.group(0))
    return re.sub(r"<tr>.*?</tr>", row, tbl, flags=re.S)


def build(site: Path) -> None:
    md = (site / "report.md").read_text(encoding="utf-8")
    lines = md.splitlines()
    title = lines[0].lstrip("# ").strip()
    # Second non-empty line is "Dec 18, 2026 · @Name": keep only the date.
    rest = lines[1:]
    updated = ""
    for i, line in enumerate(rest):
        if line.strip():
            updated = line.split("·")[0].strip()
            rest = rest[i + 1:]
            break
    text = "\n".join(rest)
    # Drop owner-only sections ("Open questions", "Guesses and open questions" keeps
    # its notes but loses the "Questions for you" checklist).
    text = re.sub(r"\n## Open questions\n.*?(?=\n## |\Z)", "\n", text, flags=re.S)
    text = re.sub(r"\nQuestions for you:\n(?:\s*[-*] .*\n?)+", "\n", text)
    text = text.replace("## Guesses and open questions", "## Notes on the pins")
    spots, groups = collect_spots(text)
    groups = ["Shop and guide reports" if g.lower() == "running list" else g for g in groups]
    text = drop_hidden_columns(text)
    body = markdown.markdown(text, extensions=["tables", "sane_lists"])
    body = re.sub(r"<table>.*?</table>", label_cells, body, flags=re.S)
    body = body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    body = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', body)
    desc = re.sub(r"<[^>]+>", "", body.split("</p>")[0])[:200].strip()
    cfg = json.loads((site / "site.json").read_text(encoding="utf-8"))
    out = PAGE.format(title=html.escape(cfg.get("title", title)), desc=html.escape(desc, quote=True),
                      css=CSS, updated=html.escape(updated), body=body, hero=cfg["hero"],
                      kicker=html.escape(cfg["kicker"]), tagline=html.escape(cfg["tagline"]),
                      credit=cfg["credit_html"], count=len(spots),
                      legend="".join(f'<span style="--c:{COLORS[k % len(COLORS)]}">{html.escape(g)}</span>' for k, g in enumerate(groups)),
                      spots=json.dumps(spots).replace("</", "<\\/"), groups=json.dumps(groups).replace("</", "<\\/"), js=JS)
    (site / "index.html").write_text(out, encoding="utf-8")
    print(f"built {site / 'index.html'}")


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "."))
