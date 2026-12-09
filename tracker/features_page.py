"""Renders docs/features.html: the feature comparison tab of the dashboard.

The data lives in tracker/features.json (researched by hand from public pages, 9 Dec 2026), with features ordered
from most to least important for sign-ups. The first `key_count` features are shown; the rest sit behind a
"Show all features" button.

Edit features.json, then rebuild both pages without fetching anything:
    python tracker/features_page.py
The scheduled tracker run (track.py) also rebuilds this page every time.
"""
import json
import re
from pathlib import Path

from dashboard import CSS, GITHUB, JS, E, icon

ROOT = Path(__file__).resolve().parent.parent
FEATURES = ROOT / "tracker" / "features.json"
PAGE = ROOT / "docs" / "features.html"

EXTRA_CSS = """
.fwrap{overflow-x:auto}
table.ft{min-width:1180px}
table.ft th,table.ft td{font-size:12.5px;line-height:1.4}
table.ft td.f{position:sticky;left:0;background:#fff;min-width:190px;max-width:220px}
table.ft th.f{position:sticky;left:0;z-index:1}
table.ft td.f b{display:block;font-size:13px}
table.ft td.f .why{color:var(--muted);font-size:11.5px;margin-top:2px}
table.ft td.c{min-width:120px}
table.ft td.us,table.ft th.us{background:var(--blue-50)}
table.ft th.us{color:var(--blue)}
.rank{display:inline-block;min-width:20px;font-size:11px;font-weight:700;color:var(--blue);margin-right:4px}
td.y{box-shadow:inset 3px 0 0 #BFE5CF}td.n{box-shadow:inset 3px 0 0 #F3C2BD}td.u{color:var(--muted)}td.w{box-shadow:inset 3px 0 0 #F2D28C}
tbody.more{display:none}body.showall tbody.more{display:table-row-group}
.more-btn{margin-top:14px;cursor:pointer;font:inherit;font-weight:600}
body.showall .more-btn .closed,body:not(.showall) .more-btn .open{display:none}
.keyline td{border-bottom:2px solid var(--blue-soft)}
.qm{display:inline-flex;align-items:center;justify-content:center;width:16px;height:16px;border-radius:50%;background:#ECEAE6;color:var(--muted);font-weight:700;font-size:11px}
.mk{display:inline-flex;vertical-align:-2px;margin-right:2px}.mk .svgi{stroke-width:2.6}.mk-y{color:#1E8E4E}.mk-n{color:#D23B2E}.mk-p,.mk-w{color:#B7791F}
.legend2{display:flex;flex-wrap:wrap;gap:14px;font-size:12px;color:var(--muted);margin:0 0 12px}
"""


# Simple marks instead of emoji: green tick, red cross, amber euro (paid extra), amber warning (conflicting)
MARK = {"y": f"<span class='mk mk-y'>{icon('check', 14)}</span>", "n": f"<span class='mk mk-n'>{icon('x', 14)}</span>",
        "p": f"<span class='mk mk-p'>{icon('euro', 14)}</span>", "w": f"<span class='mk mk-w'>{icon('warn', 14)}</span>"}


def cell_html(text):
    t = E(text)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"⚠\ufe0f?", MARK["w"], t)
    for k, v in (("✅", MARK["y"]), ("❌", MARK["n"]), ("💶", MARK["p"])):
        t = t.replace(k, v)
    return t.replace("❔", "<span class='qm'>?</span>")


def cell_class(text):
    s = text.strip()
    if s.startswith("⚠"):
        return "w"
    if s.startswith("✅") or s.startswith("💶"):
        return "y"
    if s.startswith("❌"):
        return "n"
    if s.startswith("❔"):
        return "u"
    return ""




def render_features(data):
    def L(en, nl):
        return f"<span class='en'>{en}</span><span class='nl'>{nl}</span>"

    companies = data["companies"]
    feats = data["features"]
    k = data["key_count"]
    head = "".join(f"<th class='{'us' if c == 'GoDutch' else ''}'>{E(c)}</th>" for c in companies)

    def row(i, f, last_key=False):
        tds = "".join(
            f"<td class='c {cell_class(v)} {'us' if companies[j] == 'GoDutch' else ''}'>{cell_html(v)}</td>"
            for j, v in enumerate(f["cells"]))
        search = E(" ".join([f["feature"], f["why"], *f["cells"]]).lower(), quote=True)
        return (f"<tr data-s='{search}' class='{'keyline' if last_key else ''}'><td class='f'><b><span class='rank'>{i}</span>{E(f['feature'])}</b>"
                f"<div class='why'>{E(f['why'])}</div></td>{tds}</tr>")

    key_rows = "".join(row(i + 1, f) for i, f in enumerate(feats[:k]))
    more_rows = "".join(row(i + k + 1, f) for i, f in enumerate(feats[k:]))
    n_more = len(feats) - k

    side_nav = [(icon("home"), ("Dashboard", "Dashboard"), "index.html#top"), (icon("changes"), ("Recent changes", "Recente wijzigingen"), "index.html#changes"),
                (icon("offer"), ("Offers & onboarding", "Aanbod en openen"), "index.html#offers"), (icon("ranking"), ("Comparison sites", "Vergelijkingssites"), "index.html#ranking"),
                (icon("ads"), ("Ads", "Advertenties"), "index.html#ads"), (icon("features"), ("Feature comparison", "Functievergelijking"), "features.html"),
                (icon("complaints"), ("Complaints", "Klachten"), "index.html#complaints"), (icon("sources"), ("Sources", "Bronnen"), "index.html#sources"),
                (icon("data"), ("Data", "Gegevens"), "index.html#data")]
    nav_html = "".join(f"<a href='{h}' class='{'active' if h == 'features.html' else ''}'><span class='l'><span class='ico'>{ic}</span>{L(*t)}</span></a>"
                       for ic, t, h in side_nav)

    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Feature comparison · GoDutch competitor tracker</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Host+Grotesk:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>{CSS}{EXTRA_CSS}</style></head><body class="l-en"><div class="app" id="top">
<aside class="side">
<div class="brand"><div class="logo">go<small>dutch</small></div><div class="sub">{L('Competitor', 'Concurrentie')}<br>tracker</div></div>
<nav class="nav">{nav_html}</nav>
<div class="foot">{L(f"Researched by hand from public pages on {data['read_on']}. Not updated by the scheduled runs.",
                     f"Met de hand onderzocht op openbare pagina’s op {data['read_on']}. Niet bijgewerkt door de geplande runs.")}<br>
<a href="{GITHUB}/blob/main/tracker/features.json">{L('Edit the data', 'Gegevens bewerken')} ↗</a></div>
</aside>
<main class="main">
<div class="top"><label class="search">⌕<input id="q" placeholder="Search competitor, offer, change…"><span class="small">CTRL + F</span></label>
<div class="right"><div class="lang" role="group" aria-label="Language"><button class="b-en" onclick="setLang('en')">EN</button><button class="b-nl" onclick="setLang('nl')">NL</button></div>
<a class="pill" href="{GITHUB}">{L('How it works', 'Hoe het werkt')} ↗</a><div class="avatar">G</div>
<div class="who">{L('Prepared for', 'Gemaakt voor')}<b>GoDutch Growth</b></div></div></div>
<div class="head"><h1>{L('Feature comparison', 'Functievergelijking')}</h1></div>
<p class="langnote">{L(f'Business account features of GoDutch and 7 competitors, ordered from most to least important for sign-ups. The top {k} are shown; the other {n_more} are behind the button.',
                       f'Functies van zakelijke rekeningen van GoDutch en 7 concurrenten, van belangrijkst naar minst belangrijk voor aanmeldingen. De top {k} staat open; de andere {n_more} zitten achter de knop. De tabel is een samenvatting in het Engels, geen letterlijke brontekst.')}</p>
<div class="card"><div class="legend2"><span>{MARK['y']} {L('offered', 'aanwezig')}</span><span>{MARK['n']} {L('not offered', 'niet aanwezig')}</span><span>{MARK['p']} {L('paid extra', 'tegen betaling')}</span>
<span><span class='qm'>?</span> {L('not stated on the pages read (unknown, not "no")', 'niet vermeld op de gelezen pagina’s (onbekend, niet "nee")')}</span><span>{MARK['w']} {L('conflicting information', 'tegenstrijdige informatie')}</span>
<span>{L('"Pro+" = from that plan up. Prices per month, excl. VAT where stated.', '"Pro+" = vanaf dat abonnement. Prijzen per maand, excl. btw waar vermeld.')}</span></div>
<div class="fwrap"><table class="ft"><thead><tr><th class='f'>{L('Feature (why it matters)', 'Functie (waarom het telt)')}</th>{head}</tr></thead>
<tbody>{key_rows}</tbody><tbody class="more">{more_rows}</tbody></table></div>
<button class="btn more-btn" onclick="document.body.classList.toggle('showall')"><span class="closed">＋ {L(f'Show all features ({n_more} more)', f'Toon alle functies ({n_more} meer)')}</span><span class="open">－ {L(f'Show key features only (top {k})', f'Toon alleen de belangrijkste (top {k})')}</span></button>
<div class="note">{L('Sources: each company’s own pricing, plan and fee pages, read once by hand in a browser (robots.txt and terms respected); Rabobank fees from Bank.nl. Ranking and “why it matters” are our judgement, to be checked against GoDutch’s sign-up data in week 1.',
                     'Bronnen: de eigen prijs-, abonnements- en tarievenpagina’s van elk bedrijf, één keer met de hand gelezen in een browser (robots.txt en voorwaarden gerespecteerd); tarieven van Rabobank via Bank.nl. De volgorde en “waarom het telt” zijn onze inschatting, te toetsen aan de aanmelddata van GoDutch in week 1.')}</div>
</div>
</main></div><script>{JS}
document.getElementById('q').addEventListener('input',function(){{if(this.value)document.body.classList.add('showall')}});</script></body></html>"""


def build():
    data = json.loads(FEATURES.read_text())
    PAGE.write_text(render_features(data))
    return PAGE


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    print("wrote", build())
    # Also rebuild the main dashboard from the stored data, so a link or label change shows without a new run
    import translate
    import track
    from dashboard import render
    snapshot = json.loads(track.LATEST.read_text())
    history = json.loads(track.HISTORY.read_text())
    cfg = json.loads((ROOT / "tracker" / "config.json").read_text())
    track.DASHBOARD.write_text(render(snapshot, history, cfg, translate.load()))
    from dashboard import write_csv
    write_csv(snapshot, track.DATA / "data.csv")
    print("wrote", track.DASHBOARD)
