"""Renders docs/index.html: an admin-style dashboard in GoDutch's brand (blue #064EE3, warm off-white, Host Grotesk).

Order follows what matters most for GoDutch sign-ups: key changes (offers, prices, onboarding promises,
comparison ranking, complaints) first; everything else further down. All collected text is shown in English
via the translation cache (see translate.py).
"""
import datetime as dt
import html
import re
from collections import OrderedDict
from urllib.parse import quote

from track import OFFER_RE, ONBOARD_RE

E = html.escape
TYPE_LABEL = {
    "offer": "Sign-up offer", "price": "Price", "onboarding": "Onboarding", "ranking": "Ranking",
    "complaint": "Complaint", "headline": "Headline", "promo": "Copy", "promo_removed": "Copy removed",
    "rating": "App rating", "release": "App release", "review": "Review", "fixed": "Source fixed",
}
ORDER = ["offer", "price", "onboarding", "ranking", "complaint", "headline"]
GITHUB = "https://github.com/ibenasso-arch/godutch-competitor-tracker"

# Complaint themes for 1–2★ reviews (Dutch + English keywords). A review can match several themes.
THEMES = OrderedDict([
    ("Customer service", r"klantenservice|customer (service|support)|support|service|bereikbaar|reactie|geen antwoord|no answer|"
                         r"no response|chat|helpdesk|contact|bellen|gebeld|telefo"),
    ("App bugs & crashes", r"crash|bug|fout|error|storing|werkt niet|doesn.?t work|not working|loopt vast|traag|slow|glitch|kapot|broken"),
    ("Login & updates", r"inlog|log ?in|wachtwoord|password|update|verificat|face ?id|pincode|uitgelogd|logged out"),
    ("Payments & transfers", r"overboek|overschrijv|transfer|betaling|payment|ideal|tikkie|wero|storten|deposit|incasso|pinnen|withdraw"),
    ("Fees & costs", r"kosten|\bfees?\b|duur|expensive|prijs|price|tarief|abonnement|subscription|charge"),
    ("Account blocked or closed", r"geblokkeerd|blocked|frozen|bevroren|opgezegd|restrict|beperkt|locked|suspended|afgesloten"),
    ("Sign-up & verification", r"aanmeld|registr|sign ?up|onboarding|kyc|identiteit|identity|paspoort|passport|kvk|selfie|goedkeur|approval"),
])


def complaint_themes(reviews, limit=100):
    """Count complaint themes in the latest 1–2★ reviews. Returns (bad_reviews, [(theme, count), ...] sorted)."""
    bad = [v for v in reviews[:limit] if v["rating"] <= 2]
    counts = OrderedDict((t, 0) for t in THEMES)
    for v in bad:
        txt = (v["title"] + " " + v["text"]).lower()
        for t, rx in THEMES.items():
            if re.search(rx, txt):
                counts[t] += 1
    return bad, sorted([(t, n) for t, n in counts.items() if n], key=lambda x: -x[1])


def summary_sentence(bad, themes):
    if not bad:
        return "No 1–2★ reviews in the latest batch."
    if not themes:
        return f"{len(bad)} bad reviews, no clear pattern."
    top = themes[0]
    rest = ", ".join(f"{t.lower()} ({n})" for t, n in themes[1:3])
    return (f"Mostly {top[0].lower()} ({top[1]} of {len(bad)} bad reviews)" + (f", then {rest}." if rest else "."))

CSS = """
:root{--blue:#064EE3;--blue-soft:#DFE8F7;--blue-50:#F2F6FD;--ink:#2A2924;--muted:#72716C;--line:#ECEAE6;--bg:#F4F3F0;--card:#fff;
--green:#0F8A4F;--green-soft:#E3F5EA;--red:#C0362C;--red-soft:#FDE8E6;--amber:#8A5A00;--amber-soft:#FFF1D6}
*{box-sizing:border-box}body{margin:0;font-family:'Host Grotesk',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:var(--bg);color:var(--ink);font-size:14px}
a{color:var(--blue);text-decoration:none}a:hover{text-decoration:underline}
.app{display:flex;min-height:100vh}
.side{width:236px;flex-shrink:0;background:#fff;border-right:1px solid var(--line);padding:22px 16px;display:flex;flex-direction:column;position:sticky;top:0;height:100vh}
.brand{display:flex;align-items:center;gap:10px;padding:0 8px 18px;border-bottom:1px solid var(--line);margin-bottom:14px}
.logo{font-weight:800;color:var(--blue);font-size:22px;letter-spacing:-.04em;line-height:.8}
.logo small{display:block;font-size:22px}
.brand .sub{font-size:12px;color:var(--muted);line-height:1.2}
.nav a{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:9px 12px;border-radius:10px;color:var(--ink);margin:2px 0;font-weight:500}
.nav a:hover{background:var(--blue-50);text-decoration:none}.nav a.active{background:var(--blue-soft);color:var(--blue)}
.nav .ico{width:18px;text-align:center;opacity:.75}.nav .l{display:flex;gap:10px;align-items:center}
.chip{font-size:11px;font-weight:600;padding:2px 8px;border-radius:99px;background:var(--green-soft);color:var(--green);white-space:nowrap;display:inline-block}
.chip.blue{background:var(--blue-soft);color:var(--blue)}.chip.red{background:var(--red-soft);color:var(--red)}.chip.amber{background:var(--amber-soft);color:var(--amber)}.chip.grey{background:#F1F0ED;color:var(--muted)}
.side .foot{margin-top:auto;padding:12px;border-radius:12px;background:var(--blue-50);font-size:12px;color:var(--muted);line-height:1.5}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--green);margin-right:6px}.dot.red{background:var(--red)}
.main{flex:1;min-width:0;padding:18px 28px 60px}
.top{display:flex;align-items:center;gap:14px;padding-bottom:16px;border-bottom:1px solid var(--line)}
.search{flex:1;max-width:420px;display:flex;align-items:center;gap:8px;background:#fff;border:1px solid var(--line);border-radius:12px;padding:9px 12px;color:var(--muted)}
.search input{border:0;outline:0;flex:1;font:inherit;color:var(--ink);background:transparent}
.top .right{margin-left:auto;display:flex;align-items:center;gap:12px}
.avatar{width:34px;height:34px;border-radius:50%;background:var(--blue);color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700}
.who{font-size:12px;color:var(--muted);line-height:1.25}.who b{display:block;color:var(--ink);font-size:14px}
.head{display:flex;align-items:center;gap:10px;margin:22px 0 16px}.head h1{font-size:30px;margin:0;letter-spacing:-.02em}
.pill{display:inline-flex;align-items:center;gap:8px;background:#fff;border:1px solid var(--line);border-radius:12px;padding:8px 12px;font-size:13px;color:var(--ink);font-weight:500}
.head .pill:first-of-type{margin-left:auto}
.grid{display:grid;gap:16px}.g-main{grid-template-columns:2fr 1fr}.g-half{grid-template-columns:1.25fr 1fr}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px 20px;min-width:0}
.card h2{font-size:17px;margin:0;font-weight:600}.card .ch{display:flex;align-items:center;justify-content:space-between;margin-bottom:14px;gap:10px}
.muted{color:var(--muted)}.small{font-size:12px}
.kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}.kpi .chip{white-space:normal}.kpi{padding:4px 18px;border-left:1px solid var(--line)}.kpi:first-child{border-left:0;padding-left:0}
.kpi .lab{display:flex;align-items:center;gap:8px;color:var(--muted);font-size:13px}.kpi .ic{width:26px;height:26px;border-radius:8px;display:flex;align-items:center;justify-content:center;background:var(--blue-soft);color:var(--blue);font-size:14px;flex-shrink:0}
.kpi .val{font-size:30px;font-weight:600;margin:12px 0 8px;letter-spacing:-.02em}
.bar{height:8px;border-radius:99px;background:#EEF1F7;overflow:hidden;margin:6px 0 14px}.bar i{display:block;height:100%;background:var(--blue);border-radius:99px}
.row{display:flex;justify-content:space-between;font-size:13px;gap:8px}.row b{color:var(--blue);white-space:nowrap}
.chart{display:flex;align-items:flex-end;gap:10px;height:190px;padding:6px 0 0;border-bottom:1px solid var(--line)}
.chart .col{flex:1;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;height:100%}
.chart .col i{display:block;width:100%;max-width:34px}.chart .k{background:var(--blue)}.chart .o{background:#9DB8F2;border-radius:6px 6px 0 0}
.chart .col.empty i{background:#EEF1F7;height:3px}
.xl{display:flex;gap:10px}.xl span{flex:1;text-align:center;font-size:11px;color:var(--muted);padding-top:6px}
.legend{display:flex;gap:14px;font-size:12px;color:var(--muted)}.legend i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-left:6px;vertical-align:middle}
.offer{display:flex;gap:12px;align-items:flex-start;padding:12px 0;border-top:1px solid var(--line)}.offer:first-of-type{border-top:0}
.mono{width:36px;height:36px;border-radius:10px;background:var(--blue-50);color:var(--blue);display:flex;align-items:center;justify-content:center;font-weight:700;flex-shrink:0}
.offer .t{flex:1;min-width:0}.offer .t b{display:block}.offer .t span{font-size:12.5px;color:var(--muted)}
table{width:100%;border-collapse:collapse;font-size:13px}th{text-align:left;font-weight:600;color:var(--ink);background:#F8F7F4;padding:10px 12px}
th:first-child{border-radius:10px 0 0 10px}th:last-child{border-radius:0 10px 10px 0}td{padding:11px 12px;border-bottom:1px solid var(--line);vertical-align:top}
tr:last-child td{border-bottom:0}tr.us td{background:var(--blue-50)}tr.us td:first-child{font-weight:700;color:var(--blue)}
.section{margin-top:16px}.btn{display:inline-block;border:1px solid var(--line);border-radius:10px;padding:7px 12px;font-size:13px;color:var(--ink);background:#fff;font-weight:500}
ul.clean{margin:0;padding-left:16px}ul.clean li{margin:2px 0}
.note{font-size:12px;color:var(--muted);margin-top:10px}
.hidden{display:none}
@media(max-width:1000px){.side{display:none}.g-main,.g-half{grid-template-columns:1fr}.kpis{grid-template-columns:1fr}.kpi{border-left:0;padding-left:0}}
"""

SEARCH_JS = """
document.getElementById('q').addEventListener('input',function(){const v=this.value.toLowerCase();
document.querySelectorAll('[data-s]').forEach(r=>{r.classList.toggle('hidden',v&&!r.dataset.s.includes(v))})});
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key==='f'){e.preventDefault();document.getElementById('q').focus()}});
"""


def fmt(ts, short=False):
    t = dt.datetime.fromisoformat(ts)
    return t.strftime("%d %b, %H:%M") if short else t.strftime("%a %d %b %Y, %H:%M UTC")


def best_offer(offers):
    """The most concrete offer line: has an amount or a period, not too long."""
    strong = re.compile(r"gratis|free|bonus|cashback|ontvang|maanden|months|rente|interest|welkom", re.I)
    scored = sorted(offers, key=lambda o: (not (strong.search(o) and re.search(r"€|\d", o)),
                                           not re.search(r"€|\d", o), len(o) > 180, len(o) < 25, len(o)))
    return scored[0] if scored else ""


def displayed_texts(snapshot, history):
    """Every collected string the dashboard shows, so it can be translated before rendering."""
    out = set()
    for r in snapshot["results"].values():
        d = r.get("data") or {}
        out.add(d.get("headline", ""))
        out.update(d.get("offers", [])[:6])
        out.update(d.get("onboarding", [])[:3])
        for row in d.get("ranking", []):
            out.add(row["badge"])
            out.add(row.get("detail", ""))
        for v in d.get("reviews", [])[:50]:
            if v["rating"] <= 2:
                out.add(v["title"])
                break
    for h in history[:10]:
        for c in h["changes"]:
            out.add(c["text"])
    return {t for t in out if t}


def render(snapshot, history, cfg, tr=None):
    tr = tr or {}
    T = lambda s: tr.get(s, s)  # noqa: E731
    res = snapshot["results"]
    last = history[0]
    broken = [r for r in res.values() if r["status"] == "BROKEN"]
    competitors = [c for c in cfg.get("competitors", {}) if c != "GoDutch"]
    n_key = 0 if last["first_run"] else sum(1 for c in last["changes"] if c.get("key"))
    prev_key = sum(1 for c in history[1]["changes"] if c.get("key")) if len(history) > 1 and not history[1]["first_run"] else 0

    by_comp = OrderedDict()
    for r in res.values():
        if r["signal"] != "ranking":
            by_comp.setdefault(r["competitor"], []).append(r)

    rank_srcs = [r for r in res.values() if r["signal"] == "ranking"]
    rank_rows = [row for r in rank_srcs for row in ((r.get("data") or {}).get("ranking", []))]

    def collect(comp, field):
        """Offers / onboarding promises for a company: from its own pages and from comparison-site spots."""
        out = []
        for r in by_comp.get(comp, []):
            if field == "offers" and r["signal"] == "fee_document":
                continue  # fee brochures list fees, not sign-up offers
            for o in (r.get("data") or {}).get(field, []):
                if o not in out:
                    out.append(o)
        for row in rank_rows:
            if not comp.startswith(row["brand"]):
                continue
            for t in (row.get("badge", ""), row.get("detail", "")):
                hit = OFFER_RE.search(t) if field == "offers" else ONBOARD_RE.search(t)
                if t and hit and t not in out:
                    out.append(t if field == "offers" else hit.group(0).strip())
        return out

    with_offer = [c for c in competitors if any(re.search(r"€|\d", o) for o in collect(c, "offers"))]
    fast = [c for c in competitors if any(re.search(r"\b\d+\s*(min|minuten|minutes)\b", o, re.I) for o in collect(c, "onboarding"))]
    apps = {r["competitor"]: r["data"] for r in res.values() if r["signal"] == "app_store" and r.get("data")}
    gd_app = apps.get("GoDutch", {})
    others = [a["rating"] for c, a in apps.items() if c != "GoDutch" and a.get("rating")]
    avg_rating = round(sum(others) / len(others), 2) if others else 0
    gd_spot = next((r["rank"] for r in rank_rows if r["brand"] == "GoDutch"), None)
    featured = len(rank_rows)

    gd_onb_list = collect("GoDutch", "onboarding")
    gd_onb = f"“{T(gd_onb_list[0])[:40]}”" if gd_onb_list else "no speed promise found"
    gd_offer = (T(best_offer(collect("GoDutch", "offers")))[:40] or "no offer found")

    # ---- summary ----
    delta = n_key - prev_key
    delta_chip = (f"<span class='chip {'blue' if delta >= 0 else 'grey'}'>{'↑' if delta >= 0 else '↓'} {abs(delta)} vs previous run</span>"
                  if not last["first_run"] else "<span class='chip grey'>baseline run</span>")
    summary = f"""
<div class='card'><div class='ch'><h2>Summary</h2><span class='muted small'>latest run</span></div>
<div class='kpis'>
<div class='kpi'><div class='lab'><span class='ic'>⚡</span>Key changes</div><div class='val'>{n_key}</div>{delta_chip}<div class='note'>offers, prices, onboarding, ranking, complaints</div></div>
<div class='kpi'><div class='lab'><span class='ic'>🎁</span>Competitors with a starter offer</div><div class='val'>{len(with_offer)}/{len(competitors)}</div>
<span class='chip amber'>GoDutch: {E(gd_offer)}</span><div class='note'>bonus, free months or cashback on their pages</div></div>
<div class='kpi'><div class='lab'><span class='ic'>⏱</span>Promise “open in minutes”</div><div class='val'>{len(fast)}/{len(competitors)}</div>
<span class='chip red'>GoDutch: {E(gd_onb)}</span><div class='note'>onboarding speed claimed on their pages</div></div>
</div></div>"""

    # ---- GoDutch position (like 'Target') ----
    def bar(label, value, pct, note=""):
        return (f"<div class='row'><span>{E(label)}</span><b>{E(value)}</b></div>"
                f"<div class='bar'><i style='width:{max(2, min(100, pct))}%'></i></div>"
                + (f"<div class='note' style='margin:-8px 0 12px'>{E(note)}</div>" if note else ""))
    counts = [a["rating_count"] for c, a in apps.items() if c != "GoDutch"]
    position = f"""
<div class='card'><div class='ch'><h2>GoDutch position</h2><a class='small' href='#reviews'>details</a></div>
{bar('App Store rating', f"{gd_app.get('rating', '–')} vs {avg_rating} avg", (gd_app.get('rating', 0) / 5) * 100)}
{bar('Number of App Store ratings', f"{gd_app.get('rating_count', 0):,}", min(100, gd_app.get('rating_count', 0) / 2),
     f"Competitors: {min(counts):,} to {max(counts):,}" if counts else "")}
{bar('Featured on comparison sites', f"#{gd_spot}" if gd_spot else f"0 of {featured} spots", 100 if gd_spot else 0, "Bank.nl featured spots (ZZP and business pages)")}
</div>"""

    # ---- changes per run chart (like 'Balance') ----
    runs = list(reversed(history[:12]))
    mx = max([len(h["changes"]) for h in runs if not h["first_run"]] + [1])
    cols, labels = [], []
    for h in runs:
        k = sum(1 for c in h["changes"] if c.get("key"))
        o = len(h["changes"]) - k
        if h["first_run"] or not h["changes"]:
            cols.append("<div class='col empty' title='no changes'><i></i></div>")
        else:
            cols.append(f"<div class='col' title='{k} key, {o} other'><i class='o' style='height:{o / mx * 100}%'></i>"
                        f"<i class='k' style='height:{k / mx * 100}%;border-radius:{'0' if o else '6px 6px 0 0'}'></i></div>")
        d, t = fmt(h["run_at"], short=True).split(", ")
        labels.append(f"<span>{E(d)}<br>{E(t)}</span>")
    chart = f"""
<div class='card'><div class='ch'><h2>Changes per run</h2><div class='legend'><span>Key<i style='background:var(--blue)'></i></span><span>Other<i style='background:#9DB8F2'></i></span></div></div>
<div class='chart'>{''.join(cols)}</div><div class='xl'>{''.join(labels)}</div>
<div class='note'>Runs automatically at 06:00 and 18:00 UTC. A flat bar means nothing changed that run.</div></div>"""

    # ---- top competitor offers (like 'Top Sales Product') ----
    offer_items = []
    for comp in competitors:
        o = best_offer(collect(comp, "offers"))
        if not o:
            continue
        src = next((r for r in by_comp[comp] if o in (r.get("data") or {}).get("offers", [])),
                   next(({"url": r["url"], "signal": "comparison site"} for r in rank_srcs
                         if any(o in (row.get("badge"), row.get("detail")) for row in (r.get("data") or {}).get("ranking", []))), {}))
        offer_items.append(
            f"<div class='offer' data-s='{E((comp + ' ' + T(o)).lower())}'><div class='mono'>{E(comp[0])}</div>"
            f"<div class='t'><b>{E(comp)}</b><span>{E(T(o)[:160])}</span></div>"
            f"<a class='chip blue' href='{E(src.get('url', '#'))}'>{E(src.get('signal', '').replace('_', ' '))}</a></div>")
    offers_card = f"""
<div class='card'><div class='ch'><h2>Top competitor offers</h2><a class='btn' href='#offers'>Show all</a></div>
{''.join(offer_items[:5]) or "<p class='muted'>No offers found.</p>"}</div>"""

    # ---- recent changes table (like 'Recent Transactions') ----
    recent = [(h["run_at"], c) for h in history[:10] if not h["first_run"] for c in h["changes"]]
    recent.sort(key=lambda x: x[0], reverse=True)
    recent.sort(key=lambda x: (not x[1].get("key"), ORDER.index(x[1]["type"]) if x[1]["type"] in ORDER else 9))
    chip_cls = {"offer": "amber", "price": "", "onboarding": "blue", "ranking": "blue", "complaint": "red", "headline": "blue"}
    rows = "".join(
        f"<tr data-s='{E((c['competitor'] + ' ' + T(c['text']) + ' ' + c['type']).lower())}'><td><b>{E(c['competitor'])}</b></td>"
        f"<td>{E(T(c['text'])[:220])}</td><td>{E(c['signal'].replace('_', ' '))}</td><td class='muted'>{E(fmt(ts, short=True))}</td>"
        f"<td><span class='chip {chip_cls.get(c['type'], 'grey')}'>{E(TYPE_LABEL.get(c['type'], c['type']))}</span></td></tr>"
        for ts, c in recent[:25])
    if not rows:
        rows = ("<tr><td colspan='5' class='muted'>No competitor changes yet. The first run is the baseline; changes "
                "appear here from the next scheduled run.</td></tr>")
    changes_card = f"""
<div class='card section' id='changes'><div class='ch'><h2>Recent changes</h2><span class='muted small'>key changes first · last 10 runs</span></div>
<table><tr><th>Competitor</th><th>What changed</th><th>Source</th><th>Date (UTC)</th><th>Type</th></tr>{rows}</table></div>"""

    # ---- offers & onboarding table ----
    oo_rows = []
    for comp in ["GoDutch"] + competitors:
        offs = collect(comp, "offers")[:4]
        onb = collect(comp, "onboarding")[:2]
        oo_rows.append(
            f"<tr class='{'us' if comp == 'GoDutch' else ''}' data-s='{E((comp + ' ' + ' '.join(T(x) for x in offs + onb)).lower())}'><td>{E(comp)}</td>"
            f"<td><ul class='clean'>{''.join(f'<li>{E(T(o)[:180])}</li>' for o in offs) or '<li class=muted>none found</li>'}</ul></td>"
            f"<td><ul class='clean'>{''.join(f'<li>{E(T(o))}</li>' for o in onb) or '<li class=muted>none found</li>'}</ul></td></tr>")
    oo_card = f"""
<div class='card section' id='offers'><div class='ch'><h2>Sign-up offers and onboarding promises</h2><span class='muted small'>what each company says today</span></div>
<table><tr><th>Company</th><th>Offers (bonus, free months, cashback)</th><th>Onboarding promise</th></tr>{''.join(oo_rows)}</table></div>"""

    # ---- comparison ranking ----
    rank_parts = []
    for rs in rank_srcs:
        d = rs.get("data") or {}
        if not d.get("ranking"):
            continue
        rrows = "".join(
            f"<tr class='{'us' if r['brand'] == 'GoDutch' else ''}'><td>#{r['rank']}</td><td>{E(r['product'])}</td>"
            f"<td>{E(T(r['badge'])) or '<span class=muted>–</span>'}</td></tr>" for r in d["ranking"])
        gd = f"GoDutch is <b>#{d['godutch_rank']}</b>" if d.get("godutch_rank") else "<b>GoDutch is not featured</b>"
        rank_parts.append(f"<p class='small muted' style='margin:0 0 8px'><a href='{E(rs['url'])}'>{E(rs.get('via') or rs['competitor'])}</a> · {gd}</p>"
                          f"<table style='margin-bottom:14px'><tr><th>Spot</th><th>Account</th><th>Label / offer</th></tr>{rrows}</table>")
    rank_card = (f"<div class='card' id='ranking'><div class='ch'><h2>Comparison sites</h2><span class='muted small'>featured spots entrepreneurs see first</span></div>"
                 f"{''.join(rank_parts) or '<p class=muted>Ranking not available.</p>'}</div>")

    # ---- ads ----
    ad_rows = "".join(
        f"<tr class='{'us' if comp == 'GoDutch' else ''}'><td>{E(comp)}</td>"
        f"<td><a href='https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=NL&q={quote(m.get('ad_search', comp))}&search_type=keyword_unordered'>Meta ↗</a></td>"
        f"<td><a href='https://adstransparency.google.com/?region=NL&domain={E(m['domain'])}'>Google ↗</a></td>"
        f"<td><a href='https://www.linkedin.com/ad-library/search?companyName={quote(m.get('ad_search', comp))}'>LinkedIn ↗</a></td></tr>"
        for comp, m in cfg.get("competitors", {}).items())
    ads_card = f"""<div class='card' id='ads'><div class='ch'><h2>Ads running now</h2><span class='chip grey'>links</span></div>
<table><tr><th>Company</th><th>Meta</th><th>Google</th><th>LinkedIn</th></tr>{ad_rows}</table>
<div class='note'>Opens each public ad library for the Netherlands. Collecting ads automatically needs a Meta API token (next step).</div></div>"""

    # ---- reviews: complaint themes ----
    market = OrderedDict((t, 0) for t in THEMES)
    market_bad = 0
    rv_rows = []
    for c, a in sorted(apps.items(), key=lambda x: -x[1]["rating"]):
        bad, themes = complaint_themes(a["reviews"])
        if c != "GoDutch":
            market_bad += len(bad)
            for t, n in themes:
                market[t] += n
        chips = "".join(f"<span class='chip {'red' if i == 0 else 'grey'}' style='margin:2px 4px 2px 0'>{E(t)} · {n}</span>"
                        for i, (t, n) in enumerate(themes[:3])) or "<span class='muted'>–</span>"
        rv_rows.append(
            f"<tr class='{'us' if c == 'GoDutch' else ''}' data-s='{E((c + ' ' + ' '.join(t for t, _ in themes)).lower())}'>"
            f"<td>{E(c)}</td><td>{a['rating']}★<div class='small muted'>{a['rating_count']:,} ratings</div></td>"
            f"<td>{len(bad)} of {len(a['reviews'][:100])}</td><td>{chips}</td><td class='small'>{E(summary_sentence(bad, themes))}</td></tr>")
    mk = sorted([(t, n) for t, n in market.items() if n], key=lambda x: -x[1])
    mx_t = max([n for _, n in mk] + [1])
    market_bars = "".join(
        f"<div class='row'><span>{E(t)}</span><b>{n}</b></div><div class='bar'><i style='width:{n / mx_t * 100}%'></i></div>" for t, n in mk)
    complaints_card = f"""<div class='card' id='complaints'><div class='ch'><h2>What competitors' customers complain about</h2></div>
<p class='small muted' style='margin-top:0'>Themes in {market_bad} recent 1–2★ App Store reviews of the 7 competitors. A review can count for more than one theme.</p>
{market_bars or "<p class='muted'>No bad reviews collected yet.</p>"}
<div class='note'>Use: these are the frustrations GoDutch can promise to solve (e.g. real human support, care) in ads and emails.
Note: ING and Rabobank reviews cover their whole app, not just business accounts.</div></div>"""
    reviews_card = f"""<div class='card' id='reviews'><div class='ch'><h2>Bad reviews by company</h2><span class='muted small'>latest App Store reviews, summarised by theme</span></div>
<table><tr><th>Company</th><th>Rating</th><th>1–2★ reviews</th><th>Main complaints</th><th>Summary</th></tr>{''.join(rv_rows)}</table></div>"""

    # ---- sources ----
    def data_from(r):
        if r["signal"] == "app_store":
            return "Apple App Store API"
        return r.get("via") or "company website"
    src_rows = "".join(
        f"<tr data-s='{E((r['competitor'] + ' ' + r['signal']).lower())}'><td>{E(r['competitor'])}</td><td>{E(r['signal'].replace('_', ' '))}</td>"
        f"<td class='small muted'>{E(data_from(r))}</td>"
        f"<td><span class='chip {'' if r['status'] == 'OK' else 'red'}'>{'Working' if r['status'] == 'OK' else 'Broken'}</span>"
        f"{'<div class=small>' + E(r.get('reason', '')) + '</div>' if r['status'] != 'OK' else ''}</td>"
        f"<td><a href='{E(r['url'])}'>open ↗</a></td></tr>" for r in res.values())
    sources_card = f"""<div class='card section' id='sources'><div class='ch'><h2>Sources</h2>
<span class='muted small'>robots.txt checked before every visit · <a href='{GITHUB}/blob/main/tracker/config.json'>edit list</a></span></div>
<table><tr><th>Company</th><th>Signal</th><th>Data from</th><th>Status</th><th></th></tr>{src_rows}</table></div>"""

    status = (f"<span class='dot'></span>All {len(res)} sources working" if not broken
              else f"<span class='dot red'></span>{len(broken)} of {len(res)} sources broken")
    first = history[-1]["run_at"]
    nav = [("▦", "Dashboard", "#top", f"<span class='chip blue'>{n_key}</span>" if n_key else ""),
           ("↻", "Recent changes", "#changes", ""), ("🎁", "Offers & onboarding", "#offers", ""),
           ("⇅", "Comparison sites", "#ranking", ""), ("📣", "Ads", "#ads", ""), ("★", "Complaints", "#complaints", ""),
           ("⚙", "Sources", "#sources", "" if not broken else f"<span class='chip red'>{len(broken)}</span>")]
    nav_html = "".join(f"<a href='{h}' class='{'active' if i == 0 else ''}'><span class='l'><span class='ico'>{ic}</span>{E(t)}</span>{x}</a>"
                       for i, (ic, t, h, x) in enumerate(nav))

    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GoDutch competitor tracker</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Host+Grotesk:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body><div class="app" id="top">
<aside class="side">
<div class="brand"><div class="logo">go<small>dutch</small></div><div class="sub">Competitor<br>tracker</div></div>
<nav class="nav">{nav_html}</nav>
<div class="foot">{status}<br>Runs at 06:00 and 18:00 UTC<br>{len(history)} run(s) since {E(fmt(first, short=True))}<br>
<a href="{GITHUB}/actions">Run history ↗</a></div>
</aside>
<main class="main">
<div class="top"><label class="search">⌕<input id="q" placeholder="Search competitor, offer, change…"><span class="small">CTRL + F</span></label>
<div class="right"><a class="pill" href="{GITHUB}">How it works ↗</a><div class="avatar">G</div><div class="who">Prepared for<b>GoDutch Growth</b></div></div></div>
<div class="head"><h1>Dashboard</h1>
<span class="pill">📅 {E(fmt(first, short=True))} – {E(fmt(last['run_at'], short=True))} UTC</span>
<a class="pill" href="{GITHUB}/actions/workflows/track.yml">↻ Run now</a></div>
<div class="grid g-main">{summary}{position}</div>
<div class="grid g-half section">{chart}{offers_card}</div>
{changes_card}
{oo_card}
<div class="grid g-half section">{rank_card}{ads_card}</div>
<div class='grid section' style='grid-template-columns:1fr 2fr'>{complaints_card}{reviews_card}</div>
{sources_card}
<p class="note" style="margin-top:24px">Built for the GoDutch Growth Associate case. Data: public pricing and home pages, comparison sites and official fee PDFs (robots.txt respected), Apple's App Store API. Dutch text translated to English with Claude and cached.</p>
</main></div><script>{SEARCH_JS}</script></body></html>"""
