"""Renders docs/index.html from the latest snapshot and run history. Plain HTML, no build step."""
import datetime as dt
import html
from collections import OrderedDict

E = html.escape
TYPE_LABEL = {
    "price": "Price", "promo": "Campaign / copy", "promo_removed": "Removed copy", "headline": "Headline",
    "rating": "App rating", "release": "App release", "review": "Review", "fixed": "Source fixed",
}
CSS = """
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;margin:0;background:#f6f7f9;color:#1d2330}
main{max-width:1080px;margin:0 auto;padding:28px 20px 60px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:32px 0 10px}
.muted{color:#6b7280;font-size:13px}.card{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:14px 16px;margin:8px 0}
.kpis{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}.kpi{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:10px 14px;min-width:120px}
.kpi b{font-size:22px;display:block}.bad{border-color:#f3b4b4;background:#fff5f5}.bad b{color:#b42318}
.tag{display:inline-block;font-size:11px;padding:2px 7px;border-radius:99px;background:#eef2ff;color:#3730a3;margin-right:6px}
.tag.review{background:#fef3c7;color:#92400e}.tag.price{background:#dcfce7;color:#166534}.tag.promo_removed{background:#f3f4f6;color:#4b5563}
table{border-collapse:collapse;width:100%;font-size:13px;background:#fff}td,th{border-bottom:1px solid #eef0f3;padding:7px 8px;text-align:left;vertical-align:top}
th{font-weight:600;background:#fafafa}.ok{color:#067647;font-weight:600}.broken{color:#b42318;font-weight:600}
details summary{cursor:pointer;font-weight:600}ul{margin:6px 0;padding-left:18px}li{margin:3px 0;font-size:14px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:10px}.small{font-size:12px}
a{color:#1d4ed8}
"""


def fmt(ts):
    t = dt.datetime.fromisoformat(ts)
    return t.strftime("%a %d %b %Y, %H:%M UTC")


def change_list(changes):
    if not changes:
        return "<p class='muted'>No changes detected in this run.</p>"
    by = OrderedDict()
    for c in changes:
        by.setdefault(c["competitor"], []).append(c)
    out = []
    for comp, cs in by.items():
        items = "".join(
            f"<li><span class='tag {E(c['type'])}'>{E(TYPE_LABEL.get(c['type'], c['type']))}</span>{E(c['text'])}</li>"
            for c in cs[:40])
        more = f"<li class='muted'>+{len(cs) - 40} more</li>" if len(cs) > 40 else ""
        out.append(f"<div class='card'><b>{E(comp)}</b> <span class='muted'>{len(cs)} change(s)</span><ul>{items}{more}</ul></div>")
    return "".join(out)


def render(snapshot, history):
    res = snapshot["results"]
    last = history[0]
    broken = [r for r in res.values() if r["status"] == "BROKEN"]
    runs_total = len(history)

    broken_html = ""
    if broken:
        rows = "".join(
            f"<tr><td>{E(r['competitor'])}</td><td>{E(r['signal'])}</td><td>{E(r['reason'])}</td>"
            f"<td>{E(fmt(r['broken_since']))}</td><td><a href='{E(r['url'])}'>open</a></td></tr>" for r in broken)
        broken_html = (f"<h2>⚠️ Broken sources ({len(broken)})</h2><p class='muted'>These sources returned an error or an "
                       f"empty/changed page. Their last good data is kept but not updated.</p>"
                       f"<table><tr><th>Competitor</th><th>Signal</th><th>What's wrong</th><th>Broken since</th><th></th></tr>{rows}</table>")

    latest_changes = ("<p class='muted'>First run: this is the baseline. Changes appear from the next run on.</p>"
                      if last["first_run"] else change_list(last["changes"]))

    hist_html = "".join(
        f"<details class='card'><summary>{E(fmt(h['run_at']))} — {len(h['changes'])} change(s), "
        f"{h['broken']} broken</summary>{'<p class=muted>Baseline run.</p>' if h['first_run'] else change_list(h['changes'])}</details>"
        for h in history[1:30])

    # App store comparison
    apps = sorted([r for r in res.values() if r["signal"] == "app_store" and r.get("data")],
                  key=lambda r: -(r["data"]["rating"] or 0))
    app_rows = "".join(
        f"<tr><td>{'<b>' if r['competitor']=='GoDutch' else ''}{E(r['competitor'])}</td><td>{E(r['data']['app_name'] or '')}</td>"
        f"<td>{r['data']['rating']}</td><td>{r['data']['rating_count']:,}</td>"
        f"<td>{sum(1 for v in r['data']['reviews'] if v['rating'] <= 2)} / {len(r['data']['reviews'])}</td></tr>"
        for r in apps)

    # Snapshot cards
    by_comp = OrderedDict()
    for r in res.values():
        by_comp.setdefault(r["competitor"], []).append(r)
    cards = []
    for comp, rs in by_comp.items():
        parts = []
        for r in rs:
            st = f"<span class='{'ok' if r['status']=='OK' else 'broken'}'>{r['status']}</span>"
            d = r.get("data") or {}
            if r["signal"] == "app_store":
                body = f"{d.get('rating','–')}★ from {d.get('rating_count',0):,} ratings" if d else ""
            else:
                prices = ", ".join(d.get("prices", [])[:14]) or "–"
                promos = "".join(f"<li>{E(p)}</li>" for p in d.get("promo_lines", [])[:6])
                body = (f"<div class='small'><i>{E(d.get('headline',''))}</i></div><div class='small'>Prices seen: {E(prices)}</div>"
                        f"<ul class='small'>{promos}</ul>") if d else ""
            via = f" <span class='muted small'>via {E(r['via'])}</span>" if r.get("via") else ""
            parts.append(f"<div><b class='small'>{E(r['signal'].replace('_', ' '))}</b> {st} <a class='small' href='{E(r['url'])}'>source</a>{via}{body}</div>")
        cards.append(f"<div class='card'><h3 style='margin:0 0 6px'>{E(comp)}</h3>{''.join(parts)}</div>")

    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>GoDutch competitor tracker</title><style>{CSS}</style></head>
<body><main>
<h1>GoDutch competitor tracker</h1>
<div class="muted">Last run: {E(fmt(last['run_at']))} · runs twice a day automatically · {runs_total} run(s) so far ·
<a href="data/history.json">raw change log</a> · <a href="data/latest.json">raw latest data</a></div>
<div class="kpis">
<div class="kpi"><b>{len(res)}</b><span class="muted">sources tracked</span></div>
<div class="kpi"><b>{last['ok']}</b><span class="muted">working</span></div>
<div class="kpi {'bad' if broken else ''}"><b>{len(broken)}</b><span class="muted">broken</span></div>
<div class="kpi"><b>{0 if last['first_run'] else len(last['changes'])}</b><span class="muted">changes this run</span></div>
</div>
{broken_html}
<h2>What changed since the last run</h2>{latest_changes}
<h2>App Store: how GoDutch compares</h2>
<table><tr><th>Competitor</th><th>App</th><th>Rating</th><th>Ratings</th><th>1–2★ in latest reviews</th></tr>{app_rows}</table>
<h2>Earlier runs</h2>{hist_html or "<p class='muted'>No earlier runs yet.</p>"}
<h2>Current snapshot</h2><div class="grid">{''.join(cards)}</div>
<p class="muted" style="margin-top:30px">Built for the GoDutch Growth Associate case. Sources: public pricing/home pages (headless Chromium) and Apple's public App Store API.</p>
</main></body></html>"""
