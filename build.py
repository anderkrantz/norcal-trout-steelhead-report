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
footer{max-width:1200px;margin:2rem auto;padding:1rem 1.2rem;color:var(--muted);font-size:.85rem;border-top:1px solid var(--line)}
@media (max-width:700px){header h1{font-size:1.5rem}th,td{padding:.5rem}}
"""

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<style>{css}</style>
</head>
<body>
<header style="--hero:url('{hero}')"><div class="credit">{credit}</div><div class="wrap"><span class="kicker">{kicker}</span><h1>{title}</h1><p class="tagline">{tagline}</p><div class="meta">Updated {updated}</div></div></header>
<main>
{body}
</main>
<footer>Header image: {credit}. Compiled from public fly shop, guide, charter and social media reports. Map pins are approximate public access points, not exact holes. Check CDFW regulations and closures before you go.</footer>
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
    text = drop_hidden_columns(text)
    body = markdown.markdown(text, extensions=["tables", "sane_lists"])
    body = body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    body = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', body)
    desc = re.sub(r"<[^>]+>", "", body.split("</p>")[0])[:200].strip()
    cfg = json.loads((site / "site.json").read_text(encoding="utf-8"))
    out = PAGE.format(title=html.escape(cfg.get("title", title)), desc=html.escape(desc, quote=True),
                      css=CSS, updated=html.escape(updated), body=body, hero=cfg["hero"],
                      kicker=html.escape(cfg["kicker"]), tagline=html.escape(cfg["tagline"]),
                      credit=cfg["credit_html"])
    (site / "index.html").write_text(out, encoding="utf-8")
    print(f"built {site / 'index.html'}")


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "."))
