"""Renders docs/part2/index.html: the Part 2 overview tab of the dashboard, one card per idea.

The card text lives in docs/part2/overview.json and is drawn in the browser, like the ads and email pages: edit that
file (on GitHub or locally) and the page changes after the next GitHub Pages deploy, with no tracker run.
This script only draws the page around the cards (sidebar, top bar). Rebuild it with:
    python tracker/part2_page.py
The scheduled tracker run (track.py) also rebuilds it every time.
"""
import json
from pathlib import Path

from dashboard import CSS, GITHUB, JS, _ICON_PATHS, icon

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs" / "part2" / "index.html"

EXTRA_CSS = """
.p2lead{font-size:14px;line-height:1.5;color:var(--ink);max-width:860px;margin:0 0 22px}
.p2grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;align-items:stretch;padding-top:10px}
a.p2c{display:flex;flex-direction:column;gap:12px;color:var(--ink);position:relative;transition:border-color .15s,box-shadow .15s,transform .15s}
a.p2c:hover{text-decoration:none;border-color:#B9CCF2;box-shadow:0 10px 28px rgba(6,78,227,.09);transform:translateY(-2px)}
a.p2c.feat{border:2px solid var(--blue);padding:17px 19px}
.p2c .badge{position:absolute;top:-11px;left:18px;background:var(--blue);color:#fff;font-size:11px;font-weight:700;padding:3px 10px;border-radius:99px;letter-spacing:.02em}
.p2c .ch1{display:flex;align-items:center;justify-content:space-between;gap:10px}
.p2c .chan{display:flex;align-items:center;gap:8px;font-size:13px;font-weight:600;color:var(--muted)}
.p2c .chan .ic{width:30px;height:30px;border-radius:9px;background:var(--blue-soft);color:var(--blue);display:flex;align-items:center;justify-content:center}
.p2c h2{font-size:19px;line-height:1.25;letter-spacing:-.01em;margin:2px 0 0;font-weight:700}
.p2c .idea{margin:0;font-size:13.5px;line-height:1.5}
.p2c .num{background:var(--blue-50);border-radius:12px;padding:12px 14px}
.p2c .num b{display:block;font-size:28px;font-weight:700;color:var(--blue);letter-spacing:-.02em;line-height:1.1;margin-bottom:2px}
.p2c .num span{font-size:12.5px;line-height:1.45}
.p2c .num .src{display:block;font-size:11px;color:var(--muted);margin-top:6px}
.p2c ul{margin:0;padding-left:18px;font-size:13px;line-height:1.5}.p2c li{margin:3px 0}
.p2c .aud{font-size:12px;color:var(--muted);line-height:1.45}.p2c .aud b{color:var(--ink);font-weight:600}
.p2c .go{margin-top:auto;display:flex;align-items:center;justify-content:space-between;gap:10px;padding-top:12px;border-top:1px solid var(--line)}
.p2c .go .b{border-radius:10px;padding:8px 14px;font-weight:600;font-size:13px;background:#fff;color:var(--blue);border:1px solid var(--blue-soft);white-space:nowrap}
.p2c.feat .go .b{background:var(--blue);color:#fff;border-color:var(--blue)}
.p2c .go .op{font-size:11.5px;color:var(--muted);text-align:right}
.p2err{border-color:var(--red);color:var(--red)}
@media(max-width:1100px){.p2grid{grid-template-columns:1fr}}
"""

PAGE_JS = """
const ICONS = %s;
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const svg = (n, s) => ICONS[n] ? `<svg class='svgi' width='${s}' height='${s}' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'>${ICONS[n]}</svg>` : "";
const both = (en, nl) => `<span class="en">${esc(en)}</span><span class="nl">${esc(nl || en)}</span>`;
function card(c) {
  const find = [c.channel, c.title, c.idea, c.number, c.number_text, c.audience, ...(c.points || [])].join(" ").toLowerCase();
  return `<a class="card p2c${c.featured ? " feat" : ""}" href="${esc(c.link)}" target="_blank" rel="noopener" data-s="${esc(find)}">
${c.featured && c.badge ? `<span class="badge">${esc(c.badge)}</span>` : ""}
<div class="ch1"><span class="chan"><span class="ic">${svg(c.icon, 16)}</span>${esc(c.channel)}</span><span class="chip ${esc(c.status_tone || "grey")}">${esc(c.status)}</span></div>
<h2>${esc(c.title)}</h2>
<p class="idea">${esc(c.idea)}</p>
${c.number ? `<div class="num"><b>${esc(c.number)}</b><span>${esc(c.number_text)}</span>${c.source ? `<span class="src">${esc(c.source)}</span>` : ""}</div>` : ""}
${(c.points || []).length ? `<ul>${c.points.map(p => `<li>${esc(p)}</li>`).join("")}</ul>` : ""}
${c.audience ? `<div class="aud"><b>For:</b> ${esc(c.audience)}</div>` : ""}
<div class="go"><span class="b">${esc(c.link_label || "Open")} ↗</span><span class="op">${esc(c.opens || "")}</span></div></a>`;
}
fetch("overview.json", {cache: "no-store"})
  .then(r => { if (!r.ok) throw new Error(`overview.json: HTTP ${r.status}`); return r.json(); })
  .then(d => {
    if (d.heading) { document.getElementById("ptitle").innerHTML = both(d.heading, d.heading_nl); document.title = d.heading + " · GoDutch competitor tracker"; }
    if (d.lead) document.getElementById("plead").innerHTML = both(d.lead, d.lead_nl);
    document.getElementById("cards").innerHTML = (d.cards || []).map(card).join("");
  })
  .catch(e => { document.getElementById("cards").innerHTML = `<div class="card p2err"><b>The cards didn't load.</b> ${esc(e.message)}. Check that docs/part2/overview.json exists and is valid JSON.</div>`; });
"""


def render():
    def L(en, nl):
        return f"<span class='en'>{en}</span><span class='nl'>{nl}</span>"

    side_nav = [(icon("home"), ("Dashboard", "Dashboard"), "../index.html#top"), (icon("changes"), ("Recent changes", "Recente wijzigingen"), "../index.html#changes"),
                (icon("offer"), ("Offers & onboarding", "Aanbod en openen"), "../index.html#offers"), (icon("ranking"), ("Comparison sites", "Vergelijkingssites"), "../index.html#ranking"),
                (icon("ads"), ("Ads", "Advertenties"), "../index.html#ads"), (icon("ai"), ("AI share of voice", "AI share of voice"), "../index.html#ai"),
                (icon("features"), ("Feature comparison", "Functievergelijking"), "../features.html"),
                (icon("complaints"), ("Reviews and ratings", "Reviews en beoordelingen"), "../index.html#complaints"), (icon("sources"), ("Sources", "Bronnen"), "../index.html#sources"),
                (icon("data"), ("Data", "Gegevens"), "../index.html#data"), (icon("cards"), ("Part 2: overview", "Deel 2: overzicht"), "./"),
                (icon("bolt"), ("Part 2: switcher ads", "Deel 2: overstapadvertenties"), "ads/"),
                (icon("bolt"), ("Part 2: switcher ads (English)", "Deel 2: overstapadvertenties (Engels)"), "ads/?lang=en")]
    nav_html = "".join(f"<a href='{h}' class='{'active' if h == './' else ''}'><span class='l'><span class='ico'>{ic}</span>{L(*t)}</span></a>"
                       for ic, t, h in side_nav)

    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Part 2 · GoDutch competitor tracker</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Host+Grotesk:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>{CSS}{EXTRA_CSS}</style></head><body class="l-en"><div class="app" id="top">
<aside class="side">
<div class="brand"><div class="logo">go<small>dutch</small></div><div class="sub">{L('Competitor', 'Concurrentie')}<br>tracker</div></div>
<nav class="nav">{nav_html}</nav>
<div class="foot">{L("The card text is in docs/part2/overview.json. Edit it and the page updates after the next deploy, about a minute; no tracker run needed.",
                     "De tekst van de kaarten staat in docs/part2/overview.json. Pas die aan en de pagina is na de volgende deploy bijgewerkt, ongeveer een minuut; er hoeft geen tracker-run te draaien.")}<br>
<a href="{GITHUB}/edit/main/docs/part2/overview.json">{L('Edit the cards', 'Kaarten bewerken')} ↗</a></div>
</aside>
<main class="main">
<div class="top"><label class="search">⌕<input id="q" placeholder="Search competitor, offer, change…"><span class="small">CTRL + F</span></label>
<div class="right"><div class="lang" role="group" aria-label="Language"><button class="b-en" onclick="setLang('en')">EN</button><button class="b-nl" onclick="setLang('nl')">NL</button></div>
<a class="pill" href="{GITHUB}">{L('How it works', 'Hoe het werkt')} ↗</a><div class="avatar">G</div>
<div class="who">{L('Prepared for', 'Gemaakt voor')}<b>GoDutch Growth</b></div></div></div>
<div class="head"><h1 id="ptitle">{L('Part 2: overview', 'Deel 2: overzicht')}</h1></div>
<p class="p2lead" id="plead"></p>
<div class="p2grid" id="cards"></div>
</main></div><script>{JS}{PAGE_JS % json.dumps(_ICON_PATHS)}</script></body></html>"""


def build():
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    PAGE.write_text(render())
    return PAGE


if __name__ == "__main__":
    print("wrote", build())
