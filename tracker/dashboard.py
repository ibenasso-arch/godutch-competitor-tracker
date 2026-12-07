"""Renders docs/index.html from the latest snapshot and run history. Plain HTML, no build step.

Layout follows what matters most for GoDutch sign-ups:
key changes (offers, prices, onboarding promises, comparison ranking, complaints) first, everything else folded away.
"""
import datetime as dt
import html
from collections import OrderedDict
from urllib.parse import quote

E = html.escape
TYPE_LABEL = {
    "offer": "Sign-up offer", "price": "Price", "onboarding": "Onboarding promise", "ranking": "Comparison ranking",
    "complaint": "1–2★ review", "headline": "Headline", "promo": "Copy", "promo_removed": "Removed copy",
    "rating": "App rating", "release": "App release", "review": "Review", "fixed": "Source fixed",
}
ORDER = ["offer", "price", "onboarding", "ranking", "complaint", "headline"]
CSS = """
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;margin:0;background:#f6f7f9;color:#1d2330}
main{max-width:1080px;margin:0 auto;padding:28px 20px 60px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:32px 0 6px}h2+p.muted{margin-top:0}
.muted{color:#6b7280;font-size:13px}.card{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:14px 16px;margin:8px 0}
.kpis{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}.kpi{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:10px 14px;min-width:120px}
.kpi b{font-size:22px;display:block}.bad{border-color:#f3b4b4;background:#fff5f5}.bad b{color:#b42318}.hi{border-color:#a7c4ff;background:#f3f7ff}
.tag{display:inline-block;font-size:11px;padding:2px 7px;border-radius:99px;background:#f3f4f6;color:#4b5563;margin-right:6px;white-space:nowrap}
.tag.offer{background:#fde68a;color:#78350f}.tag.price{background:#dcfce7;color:#166534}.tag.onboarding{background:#e0e7ff;color:#3730a3}
.tag.ranking{background:#fce7f3;color:#9d174d}.tag.complaint{background:#fee2e2;color:#991b1b}.tag.headline{background:#e0f2fe;color:#075985}
table{border-collapse:collapse;width:100%;font-size:13px;background:#fff}td,th{border-bottom:1px solid #eef0f3;padding:7px 8px;text-align:left;vertical-align:top}
th{font-weight:600;background:#fafafa}.ok{color:#067647;font-weight:600}.broken{color:#b42318;font-weight:600}
tr.us td{background:#f3f7ff;font-weight:600}
details summary{cursor:pointer;font-weight:600}ul{margin:6px 0;padding-left:18px}li{margin:3px 0;font-size:14px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:10px}.small{font-size:12px}
.lbl{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:#6b7280;margin-top:8px}
a{color:#1d4ed8}
"""


def fmt(ts):
    return dt.datetime.fromisoformat(ts).strftime("%a %d %b %Y, %H:%M UTC")


def li(c):
    return (f"<li><span class='tag {E(c['type'])}'>{E(TYPE_LABEL.get(c['type'], c['type']))}</span>"
            f"<b>{E(c['competitor'])}</b> · {E(c['text'])}</li>")


def key_changes(changes):
    key = sorted([c for c in changes if c.get("key")], key=lambda c: (ORDER.index(c["type"]), c["competitor"]))
    if not key:
        return "<p class='muted'>No changes to offers, prices, onboarding promises, rankings or complaints in this run.</p>"
    return f"<div class='card'><ul>{''.join(li(c) for c in key[:80])}</ul></div>"


def other_changes(changes):
    other = [c for c in changes if not c.get("key")]
    if not other:
        return ""
    by = OrderedDict()
    for c in other:
        by.setdefault(c["competitor"], []).append(c)
    inner = "".join(f"<p class='small'><b>{E(k)}</b></p><ul>{''.join(li(c) for c in v[:30])}</ul>" for k, v in by.items())
    return f"<details class='card'><summary>Other changes ({len(other)}): copy edits, app releases, other reviews</summary>{inner}</details>"


def render(snapshot, history, cfg):
    res = snapshot["results"]
    last = history[0]
    broken = [r for r in res.values() if r["status"] == "BROKEN"]
    n_key = 0 if last["first_run"] else sum(1 for c in last["changes"] if c.get("key"))

    broken_html = ""
    if broken:
        rows = "".join(
            f"<tr><td>{E(r['competitor'])}</td><td>{E(r['signal'])}</td><td>{E(r['reason'])}</td>"
            f"<td>{E(fmt(r['broken_since']))}</td><td><a href='{E(r['url'])}'>open</a></td></tr>" for r in broken)
        broken_html = (f"<h2>⚠️ Broken sources ({len(broken)})</h2><p class='muted'>Returned an error or an empty/changed page. "
                       f"Last good data is kept but not updated.</p>"
                       f"<table><tr><th>Competitor</th><th>Signal</th><th>What's wrong</th><th>Broken since</th><th></th></tr>{rows}</table>")

    if last["first_run"]:
        latest = "<p class='muted'>First run: this is the baseline. Changes appear from the next run on.</p>"
    else:
        latest = key_changes(last["changes"]) + other_changes(last["changes"])

    hist_html = "".join(
        f"<details class='card'><summary>{E(fmt(h['run_at']))}: {sum(1 for c in h['changes'] if c.get('key'))} key, "
        f"{sum(1 for c in h['changes'] if not c.get('key'))} other change(s), {h['broken']} broken</summary>"
        f"{'<p class=muted>Baseline run.</p>' if h['first_run'] else key_changes(h['changes']) + other_changes(h['changes'])}</details>"
        for h in history[1:30])

    # 1. Comparison-site ranking
    rank_src = next((r for r in res.values() if r["signal"] == "ranking"), None)
    rank_html = "<p class='muted'>No ranking source configured.</p>"
    if rank_src and rank_src.get("data"):
        d = rank_src["data"]
        rows = "".join(
            f"<tr class='{'us' if r['brand']=='GoDutch' else ''}'><td>#{r['rank']}</td><td>{E(r['product'])}</td><td>{E(r['badge'])}</td></tr>"
            for r in d["ranking"])
        gd = f"GoDutch is <b>#{d['godutch_rank']}</b>" if d["godutch_rank"] else "<b>GoDutch is not in the featured spots</b>"
        rank_html = (f"<p class='muted'>{gd} on <a href='{E(rank_src['url'])}'>{E(rank_src.get('via') or 'the comparison page')}</a>, "
                     f"a page entrepreneurs read while comparing.</p>"
                     f"<table><tr><th>Rank</th><th>Account</th><th>Highlighted offer</th></tr>{rows}</table>")

    # 2. Offers + onboarding promises per competitor (current state)
    by_comp = OrderedDict()
    for r in res.values():
        if r["signal"] in ("ranking",):
            continue
        by_comp.setdefault(r["competitor"], []).append(r)
    offer_rows = []
    for comp, rs in by_comp.items():
        offers, onboard, prices = [], [], []
        for r in rs:
            d = r.get("data") or {}
            offers += [o for o in d.get("offers", []) if o not in offers]
            onboard += [o for o in d.get("onboarding", []) if o not in onboard]
        offer_rows.append(
            f"<tr class='{'us' if comp=='GoDutch' else ''}'><td>{E(comp)}</td>"
            f"<td><ul class='small'>{''.join(f'<li>{E(o)}</li>' for o in offers[:5]) or '<li class=muted>none found</li>'}</ul></td>"
            f"<td><ul class='small'>{''.join(f'<li>{E(o)}</li>' for o in onboard[:3]) or '<li class=muted>none found</li>'}</ul></td></tr>")

    # 3. Ads: links to the public ad libraries (scraping them needs an API token: next step)
    ad_rows = []
    for comp, meta in cfg.get("competitors", {}).items():
        q = quote(meta.get("ad_search", comp))
        ad_rows.append(
            f"<tr class='{'us' if comp=='GoDutch' else ''}'><td>{E(comp)}</td>"
            f"<td><a href='https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=NL&q={q}&search_type=keyword_unordered'>Meta ads running in NL</a></td>"
            f"<td><a href='https://adstransparency.google.com/?region=NL&domain={E(meta['domain'])}'>Google ads in NL</a></td>"
            f"<td><a href='https://www.linkedin.com/ad-library/search?companyName={q}'>LinkedIn ads</a></td></tr>")

    # 4. App store
    apps = sorted([r for r in res.values() if r["signal"] == "app_store" and r.get("data")], key=lambda r: -(r["data"]["rating"] or 0))
    app_rows = "".join(
        f"<tr class='{'us' if r['competitor']=='GoDutch' else ''}'><td>{E(r['competitor'])}</td><td>{r['data']['rating']}</td>"
        f"<td>{r['data']['rating_count']:,}</td><td>{sum(1 for v in r['data']['reviews'][:50] if v['rating'] <= 2)} / {len(r['data']['reviews'][:50])}</td>"
        f"<td class='small'>{E(next((v['title'] for v in r['data']['reviews'] if v['rating'] <= 2), ''))}</td></tr>"
        for r in apps)

    # 5. Raw snapshot per source
    cards = []
    for comp, rs in by_comp.items():
        parts = []
        for r in rs:
            st = f"<span class='{'ok' if r['status']=='OK' else 'broken'}'>{r['status']}</span>"
            via = f" <span class='muted small'>via {E(r['via'])}</span>" if r.get("via") else ""
            d = r.get("data") or {}
            if r["signal"] == "app_store":
                body = f" <span class='small'>{d.get('rating','–')}★ from {d.get('rating_count',0):,} ratings</span>" if d else ""
            else:
                body = (f"<div class='small'><i>{E(d.get('headline',''))}</i></div>"
                        f"<div class='small'>Prices seen: {E(', '.join(d.get('prices', [])[:14]) or '–')}</div>") if d else ""
            parts.append(f"<div style='margin-top:6px'><b class='small'>{E(r['signal'].replace('_',' '))}</b> {st} "
                         f"<a class='small' href='{E(r['url'])}'>source</a>{via}{body}</div>")
        cards.append(f"<div class='card'><h3 style='margin:0 0 4px'>{E(comp)}</h3>{''.join(parts)}</div>")

    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>GoDutch competitor tracker</title><style>{CSS}</style></head>
<body><main>
<h1>GoDutch competitor tracker</h1>
<div class="muted">Last run: {E(fmt(last['run_at']))} · runs twice a day automatically · {len(history)} run(s) so far ·
<a href="data/history.json">raw change log</a> · <a href="data/latest.json">raw latest data</a> ·
<a href="https://github.com/ibenasso-arch/godutch-competitor-tracker">how it works</a></div>
<div class="kpis">
<div class="kpi hi"><b>{n_key}</b><span class="muted">key changes this run</span></div>
<div class="kpi"><b>{0 if last['first_run'] else len(last['changes']) - n_key}</b><span class="muted">other changes</span></div>
<div class="kpi"><b>{len(res)}</b><span class="muted">sources tracked</span></div>
<div class="kpi {'bad' if broken else ''}"><b>{len(broken)}</b><span class="muted">broken</span></div>
</div>
{broken_html}
<h2>What changed since the last run</h2>
<p class="muted">Sorted by what moves sign-ups: sign-up offers → prices → onboarding promises → comparison ranking → complaints → headlines.</p>
{latest}
<h2>Where entrepreneurs compare: comparison-site ranking</h2>{rank_html}
<h2>Sign-up offers and onboarding promises today</h2>
<p class="muted">Offer = bonus, free months, cashback, discount. Onboarding promise = how fast/easy opening an account is claimed to be.</p>
<table><tr><th>Company</th><th>Offers on their pages</th><th>Onboarding promise</th></tr>{''.join(offer_rows)}</table>
<h2>Ads competitors are running</h2>
<p class="muted">Live links to the public ad libraries (Netherlands). Automatic collection needs a Meta API token: planned next step.</p>
<table><tr><th>Company</th><th>Meta (Facebook/Instagram)</th><th>Google</th><th>LinkedIn</th></tr>{''.join(ad_rows)}</table>
<h2>Complaints and ratings (App Store)</h2>
<table><tr><th>Company</th><th>Rating</th><th>Ratings</th><th>1–2★ in latest 50 reviews</th><th>Latest complaint</th></tr>{app_rows}</table>
<h2>Earlier runs</h2>{hist_html or "<p class='muted'>No earlier runs yet.</p>"}
<h2>All sources</h2><div class="grid">{''.join(cards)}</div>
<p class="muted" style="margin-top:30px">Built for the GoDutch Growth Associate case. Sources: public pricing/home pages and comparison sites (headless browser, robots.txt respected), official fee PDFs, Apple's public App Store API.</p>
</main></body></html>"""
