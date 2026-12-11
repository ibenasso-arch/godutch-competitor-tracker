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
.tswitch{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:0 0 14px}
.tswitch .lab{font-weight:600;font-size:13px}
.tswitch .seg{display:inline-flex;background:#F1F0EC;border-radius:10px;padding:3px}
.tswitch button{border:0;background:none;font:inherit;font-size:13px;font-weight:600;padding:6px 14px;border-radius:8px;cursor:pointer;color:var(--muted)}
.tswitch button.on{background:#fff;color:var(--blue);box-shadow:0 1px 2px rgba(0,0,0,.08)}
.tv{display:none}body.t-eenmanszaak .tv-eenmanszaak,body.t-bv .tv-bv,body.t-vof .tv-vof{display:inline}
td.vt{position:relative}td.vt::after{content:"";position:absolute;top:7px;right:7px;width:6px;height:6px;border-radius:50%;background:var(--blue)}
.dot{display:inline-block;width:6px;height:6px;border-radius:50%;background:var(--blue);vertical-align:1px;margin-right:4px}
tr.y1 td{background:#FBFAF7;border-bottom:2px solid var(--blue-soft)}tr.y1 td.us{background:var(--blue-50)}
.y1v{font-size:18px;font-weight:700;letter-spacing:-.01em}.y1p{font-size:11.5px;color:var(--muted);margin:2px 0 6px}
.gap{display:inline-block;font-size:11px;font-weight:600;padding:2px 7px;border-radius:999px}
.gap.g{background:#E3F4EA;color:#1E7A45}.gap.r{background:#FBE5E2;color:#B5342A}.gap.s{background:#EEF1F6;color:var(--muted)}
.y1h{position:relative;display:inline-block;margin-top:6px}
.y1n{font-size:11px;color:var(--blue);cursor:pointer;border:0;background:none;padding:0;font:inherit;font-size:11px;border-bottom:1px dotted var(--blue)}
.y1tip{display:none;position:absolute;left:0;top:calc(100% + 6px);z-index:20;width:240px;background:#1F2430;color:#fff;font-size:12px;line-height:1.45;
padding:10px 12px;border-radius:10px;box-shadow:0 6px 20px rgba(0,0,0,.18);white-space:normal;font-weight:400}
.y1tip b{display:block;margin-bottom:4px;font-size:12.5px}
.y1h:hover .y1tip,.y1h:focus-within .y1tip,.y1h.open .y1tip{display:block}
td.c:last-child .y1tip,td.c:nth-last-child(2) .y1tip{left:auto;right:0}
.fwrap{padding-bottom:140px;margin-bottom:-140px}
.sumtypes{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-bottom:16px}
.sumtypes .st{border:1px solid var(--line);border-radius:12px;padding:12px 14px;cursor:pointer;background:#fff}
.sumtypes .st.on{border-color:var(--blue);box-shadow:0 0 0 1px var(--blue)}
.sumtypes h3{margin:0 0 6px;font-size:14px}.sumtypes .ln{font-size:12.5px;margin:3px 0}
@media (max-width:900px){.sumtypes{grid-template-columns:1fr}}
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




def eur(x):
    s = f"{abs(x):,.0f}" if abs(x - round(x)) < 0.005 else f"{abs(x):,.2f}"
    return ("−" if x < 0 else "") + "€" + s


def year1(data):
    """{type: {company: dict with total or None}} from the 'year1' block of features.json."""
    out = {}
    for t in data.get("business_types", {}):
        out[t] = {}
        for c in data["companies"]:
            v = (data.get("year1", {}).get("costs", {}).get(c) or {}).get(t)
            if not v:
                out[t][c] = {"available": None, "note": "no data"}
            elif v.get("available") is False:
                out[t][c] = {"available": False, "note": v.get("note", "")}
            else:
                total = v["monthly"] * (12 - v.get("free_months", 0)) - v.get("bonus", 0)
                calc = (f"{eur(v['monthly'])} × {12 - v.get('free_months', 0)} months"
                        + (f" ({v['free_months']} free)" if v.get("free_months") else "")
                        + (f" − {eur(v['bonus'])} bonus" if v.get("bonus") else "") + f" = {eur(total)}")
                out[t][c] = {**v, "available": True, "total": round(total, 2), "calc": calc}
    return out


def render_features(data):
    def L(en, nl):
        return f"<span class='en'>{en}</span><span class='nl'>{nl}</span>"

    companies = data["companies"]
    feats = data["features"]
    k = data["key_count"]
    types = data.get("business_types", {})
    first_type = next(iter(types), "")
    y1 = year1(data)

    def per_type(v, fn):
        """A cell that differs by business type: one span per type, shown by the switch."""
        return "".join(f"<span class='tv tv-{t}'>{fn(v.get(t, ''))}</span>" for t in types)

    def y1_cell(t, c):
        r, gd = y1[t][c], y1[t].get("GoDutch", {})
        if r["available"] is False:
            return f"{MARK['n']}<b>{L('Not available', 'Niet mogelijk')}</b><div class='y1p'>{E(r['note'])}</div>"
        if r["available"] is None:
            return "<span class='qm'>?</span>"
        gap = ""
        if c != "GoDutch" and gd.get("available"):
            d = r["total"] - gd["total"]
            if abs(d) < 1:
                gap = f"<span class='gap s'>{L('same as GoDutch', 'gelijk aan GoDutch')}</span>"
            elif d < 0:
                gap = f"<span class='gap r'>{L(eur(-d) + ' cheaper than GoDutch', eur(-d) + ' goedkoper dan GoDutch')}</span>"
            else:
                gap = f"<span class='gap g'>{L('GoDutch ' + eur(d) + ' cheaper', 'GoDutch ' + eur(d) + ' goedkoper')}</span>"
        tip = f"<b>{E(r['calc'])}</b>{E(r.get('note', ''))}"
        return (f"<div class='y1v'>{eur(r['total'])}</div><div class='y1p'>{E(r['plan'])}</div>{gap}"
                f"<div><span class='y1h'><button class='y1n' type='button'>{L('how', 'berekening')}</button>"
                f"<span class='y1tip' role='tooltip'>{tip}</span></span></div>")

    def y1_row():
        if not types:
            return ""
        tds = "".join(f"<td class='c {'us' if c == 'GoDutch' else ''}'>"
                      + "".join(f"<span class='tv tv-{t}'>{y1_cell(t, c)}</span>" for t in types) + "</td>" for c in companies)
        label = "".join(f"<span class='tv tv-{t}'>{E(n)}</span>" for t, n in types.items())
        return (f"<tr class='y1' data-s='year 1 cost jaar 1 kosten'><td class='f'><b>{L('Year-1 cost for a ', 'Kosten jaar 1 voor een ')}{label}</b>"
                f"<div class='why'>{L('Cheapest plan with a debit card × 12, minus free months and cash bonus. Per-payment fees not included. Hover or click “how” for the sum.', 'Goedkoopste abonnement met betaalpas × 12, min gratis maanden en bonus. Kosten per betaling niet meegeteld. Hover of klik op “berekening” voor de som.')}</div></td>{tds}</tr>")

    def summary():
        if not types:
            return ""
        cards = []
        for t, name in types.items():
            rows = {c: r for c, r in y1[t].items() if r["available"]}
            comp = {c: r for c, r in rows.items() if c != "GoDutch"}
            gd = rows.get("GoDutch")
            cheap = min(comp, key=lambda c: comp[c]["total"]) if comp else None
            rank = sorted(rows, key=lambda c: rows[c]["total"]).index("GoDutch") + 1 if gd else None
            cheaper = sum(1 for r in comp.values() if gd and r["total"] < gd["total"] - 0.5)
            na = [c for c, r in y1[t].items() if r["available"] is False]
            lines = []
            if cheap:
                lines.append(L(f"Cheapest: <b>{E(cheap)}</b> {eur(comp[cheap]['total'])}", f"Goedkoopst: <b>{E(cheap)}</b> {eur(comp[cheap]['total'])}"))
            if gd:
                lines.append(L(f"GoDutch: <b>{eur(gd['total'])}</b>, #{rank} of {len(rows)} ({cheaper} cheaper)",
                               f"GoDutch: <b>{eur(gd['total'])}</b>, #{rank} van {len(rows)} ({cheaper} goedkoper)"))
            if na:
                lines.append(f"{MARK['n']}" + L(f"Can't sign up at {E(', '.join(na))}; GoDutch can", f"Kan niet terecht bij {E(', '.join(na))}; bij GoDutch wel"))
            cards.append(f"<div class='st' data-t='{t}'><h3>{E(name)}</h3>" + "".join(f"<div class='ln'>{x}</div>" for x in lines) + "</div>")
        return "<div class='sumtypes'>" + "".join(cards) + "</div>"

    switch = ("<div class='tswitch'><span class='lab'>" + L('Business type', 'Rechtsvorm') + "</span><span class='seg'>"
              + "".join(f"<button data-t='{t}'>{E(n)}</button>" for t, n in types.items()) + "</span>"
              + f"<span class='small muted'><span class='dot'></span>{L('cells with a dot change with the business type', 'cellen met een stip veranderen per rechtsvorm')}</span></div>") if types else ""

    head = "".join(f"<th class='{'us' if c == 'GoDutch' else ''}'>{E(c)}</th>" for c in companies)

    def row(i, f, last_key=False):
        tds = "".join(
            (f"<td class='c vt {'us' if companies[j] == 'GoDutch' else ''}'>{per_type(v, cell_html)}</td>" if isinstance(v, dict) else
             f"<td class='c {cell_class(v)} {'us' if companies[j] == 'GoDutch' else ''}'>{cell_html(v)}</td>")
            for j, v in enumerate(f["cells"]))
        texts = [x for v in f["cells"] for x in (v.values() if isinstance(v, dict) else [v])]
        search = E(" ".join([f["feature"], f["why"], *texts]).lower(), quote=True)
        return (f"<tr data-s='{search}' class='{'keyline' if last_key else ''}'><td class='f'><b><span class='rank'>{i}</span>{E(f['feature'])}</b>"
                f"<div class='why'>{E(f['why'])}</div></td>{tds}</tr>")

    key_rows = "".join(row(i + 1, f) for i, f in enumerate(feats[:k]))
    more_rows = "".join(row(i + k + 1, f) for i, f in enumerate(feats[k:]))
    n_more = len(feats) - k

    side_nav = [(icon("home"), ("Dashboard", "Dashboard"), "index.html#top"), (icon("changes"), ("Recent changes", "Recente wijzigingen"), "index.html#changes"),
                (icon("offer"), ("Offers & onboarding", "Aanbod en openen"), "index.html#offers"), (icon("ranking"), ("Comparison sites", "Vergelijkingssites"), "index.html#ranking"),
                (icon("ads"), ("Ads", "Advertenties"), "index.html#ads"), (icon("features"), ("Feature comparison", "Functievergelijking"), "features.html"),
                (icon("complaints"), ("Reviews and ratings", "Reviews en beoordelingen"), "index.html#complaints"), (icon("sources"), ("Sources", "Bronnen"), "index.html#sources"),
                (icon("data"), ("Data", "Gegevens"), "index.html#data"), (icon("cards"), ("Part 2: overview", "Deel 2: overzicht"), "part2/"),
                (icon("bolt"), ("Part 2: switcher ads", "Deel 2: overstapadvertenties"), "part2/ads/"),
                (icon("bolt"), ("Part 2: switcher ads (English)", "Deel 2: overstapadvertenties (Engels)"), "part2/ads/?lang=en")]
    nav_html = "".join(f"<a href='{h}' class='{'active' if h == 'features.html' else ''}'><span class='l'><span class='ico'>{ic}</span>{L(*t)}</span></a>"
                       for ic, t, h in side_nav)

    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Feature comparison · GoDutch competitor tracker</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Host+Grotesk:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>{CSS}{EXTRA_CSS}</style></head><body class="l-en t-{first_type}"><div class="app" id="top">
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
<div class="card">{switch}{summary()}<div class="legend2"><span>{MARK['y']} {L('offered', 'aanwezig')}</span><span>{MARK['n']} {L('not offered', 'niet aanwezig')}</span><span>{MARK['p']} {L('paid extra', 'tegen betaling')}</span>
<span><span class='qm'>?</span> {L('not stated on the pages read (unknown, not "no")', 'niet vermeld op de gelezen pagina’s (onbekend, niet "nee")')}</span><span>{MARK['w']} {L('conflicting information', 'tegenstrijdige informatie')}</span>
<span>{L('"Pro+" = from that plan up. Prices per month, excl. VAT where stated.', '"Pro+" = vanaf dat abonnement. Prijzen per maand, excl. btw waar vermeld.')}</span></div>
<div class="fwrap"><table class="ft"><thead><tr><th class='f'>{L('Feature (why it matters)', 'Functie (waarom het telt)')}</th>{head}</tr></thead>
<tbody>{y1_row()}{key_rows}</tbody><tbody class="more">{more_rows}</tbody></table></div>
<button class="btn more-btn" onclick="document.body.classList.toggle('showall')"><span class="closed">＋ {L(f'Show all features ({n_more} more)', f'Toon alle functies ({n_more} meer)')}</span><span class="open">－ {L(f'Show key features only (top {k})', f'Toon alleen de belangrijkste (top {k})')}</span></button>
<div class="note">{L('Sources: each company’s own pricing, plan and fee pages, read once by hand in a browser (robots.txt and terms respected); Rabobank fees from Bank.nl. Ranking and “why it matters” are our judgement, to be checked against GoDutch’s sign-up data in week 1.',
                     'Bronnen: de eigen prijs-, abonnements- en tarievenpagina’s van elk bedrijf, één keer met de hand gelezen in een browser (robots.txt en voorwaarden gerespecteerd); tarieven van Rabobank via Bank.nl. De volgorde en “waarom het telt” zijn onze inschatting, te toetsen aan de aanmelddata van GoDutch in week 1.')}</div>
</div>
</main></div><script>{JS}
document.getElementById('q').addEventListener('input',function(){{if(this.value)document.body.classList.add('showall')}});
function setType(t){{const b=document.body;[...b.classList].filter(c=>c.startsWith('t-')).forEach(c=>b.classList.remove(c));b.classList.add('t-'+t);
document.querySelectorAll('[data-t]').forEach(e=>e.classList.toggle('on',e.dataset.t===t));history.replaceState(null,'','#'+t)}}
document.querySelectorAll('[data-t]').forEach(e=>e.addEventListener('click',()=>setType(e.dataset.t)));
document.querySelectorAll('.y1n').forEach(b=>b.addEventListener('click',e=>{{const w=b.parentElement,o=w.classList.contains('open');
document.querySelectorAll('.y1h.open').forEach(x=>x.classList.remove('open'));if(!o)w.classList.add('open');e.stopPropagation()}}));
document.addEventListener('click',()=>document.querySelectorAll('.y1h.open').forEach(x=>x.classList.remove('open')));
const h=location.hash.slice(1);setType(document.querySelector('.tswitch [data-t="'+h+'"]')?h:'{first_type}');</script></body></html>"""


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
