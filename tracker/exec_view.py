"""Dashboard page 'Executive summary': the key numbers from every other tab on one screen, for decisions.

Four blocks, top to bottom:
  1. Bottom line: one or two sentences, written from the scorecard (where GoDutch leads, where it lags).
  2. What to act on: actions triggered by the data (each says the finding, the channel and the metric to watch).
  3. Scorecard: every metric with a plain-language definition, GoDutch's value, the best competitor, rank and status.
  4. What changed since the last run.
Everything is computed from the latest run plus tracker/features.json (year-1 cost) and tracker/trustpilot.json.
"""
import html
import json
import re
from pathlib import Path

E = html.escape
HERE = Path(__file__).parent


def _load(name):
    f = HERE / name
    return json.loads(f.read_text()) if f.exists() else {}


def rank_of(value, values, higher_better=True):
    """1 = best. Ties share a rank."""
    return 1 + sum((v > value) if higher_better else (v < value) for v in values)


def status(rank, n):
    """Ahead (top 3), mid-pack, behind (bottom 3) for 8 companies; scaled for other counts."""
    if rank is None:
        return None
    if rank <= max(1, round(n * 3 / 8)):
        return "ahead"
    if rank > n - max(1, round(n * 3 / 8)):
        return "behind"
    return "mid"


def ads_number(total):
    """'~5K' -> 5000, '~500' -> 500, None if unknown."""
    m = re.search(r"([\d.,]+)\s*([KkMm]?)", str(total or ""))
    if not m:
        return None
    n = float(m.group(1).replace(",", ""))
    return int(n * {"k": 1000, "m": 1000000}.get(m.group(2).lower(), 1))


def metrics(snapshot, apps, rank_rows, competitors):
    """The scorecard rows. Each: name, define, gd (shown), best (shown), rank, n, tab, plus raw values for actions."""
    res = snapshot["results"]
    out = []

    # --- AI (Otterly) ---
    ot = (res.get("Otterly.AI|ai_sov") or {}).get("data") or {}
    brands = ot.get("brands", [])
    gd_b = next((b for b in brands if b.get("main")), None)
    if gd_b:
        window = f"{ot.get('prompts', '?')} questions, {ot.get('from', '')} to {ot.get('to', '')}"
        for key, field, name, define, unit in [
            ("ai_sov", "share_of_voice", ("AI share of voice", "AI share of voice"),
             (f"Of all bank mentions in AI answers (ChatGPT, Google AI Overviews, Perplexity…) to Dutch business-account questions, the share that is this bank. Source: Otterly.AI, {window}.",
              f"Van alle bankvermeldingen in AI-antwoorden (ChatGPT, Google AI Overviews, Perplexity…) op Nederlandse vragen over zakelijke rekeningen, het aandeel van deze bank. Bron: Otterly.AI, {window}."), "%"),
            ("ai_cov", "coverage", ("Named in AI answers", "Genoemd in AI-antwoorden"),
             ("% of AI answers that name the bank at all. Source: Otterly.AI, same questions.",
              "% van de AI-antwoorden dat de bank überhaupt noemt. Bron: Otterly.AI, dezelfde vragen."), "%"),
            ("ai_sent", "sentiment", ("AI sentiment", "AI-sentiment"),
             ("How positively AI answers talk about the bank when they mention it (Otterly net sentiment score, 0–100).",
              "Hoe positief AI-antwoorden over de bank praten als ze haar noemen (netto sentimentscore van Otterly, 0–100)."), ""),
        ]:
            vals = [b[field] for b in brands if b.get(field) is not None]
            if gd_b.get(field) is None or not vals:
                continue
            best = max((b for b in brands if b.get(field) is not None), key=lambda b: b[field])
            out.append({"key": key, "name": name, "define": define, "tab": "#ai",
                        "gd": f"{gd_b[field]:g}{unit}", "best": f"{best['brand']} {best[field]:g}{unit}",
                        "rank": rank_of(gd_b[field], vals), "n": len(vals), "raw": gd_b[field], "best_raw": best[field],
                        "leader": best["brand"]})

    # --- Trustpilot ---
    tp = _load("trustpilot.json")
    tpc = {c: v for c, v in (tp.get("companies") or {}).items() if v.get("score") is not None}
    if "GoDutch" in tpc:
        g = tpc["GoDutch"]
        best_c = max(tpc, key=lambda c: tpc[c]["score"])
        out.append({"key": "tp", "name": ("Trustpilot score", "Trustpilot-score"), "tab": "#complaints",
                    "define": (f"Average customer review on Trustpilot, out of 5 (GoDutch: {g['reviews']:,} reviews). Read by hand on {tp.get('checked_on', '?')}.",
                               f"Gemiddelde klantreview op Trustpilot, op 5 (GoDutch: {g['reviews']:,} reviews). Met de hand overgenomen op {tp.get('checked_on', '?')}."),
                    "gd": f"{g['score']}★", "best": f"{best_c} {tpc[best_c]['score']}★",
                    "rank": rank_of(g["score"], [v["score"] for v in tpc.values()]), "n": len(tpc), "raw": g["score"]})

    # --- App Store ---
    if apps.get("GoDutch", {}).get("rating"):
        g = apps["GoDutch"]
        rated = {c: a for c, a in apps.items() if a.get("rating")}
        best_c = max(rated, key=lambda c: rated[c]["rating"])
        counts = sorted(a["rating_count"] for c, a in rated.items() if c != "GoDutch")
        out.append({"key": "app", "name": ("App Store rating", "App Store-score"), "tab": "#complaints",
                    "define": (f"Average rating of the iPhone app, out of 5. GoDutch has {g['rating_count']:,} ratings; competitors {counts[0]:,} to {counts[-1]:,}.",
                               f"Gemiddelde score van de iPhone-app, op 5. GoDutch heeft {g['rating_count']:,} beoordelingen; concurrenten {counts[0]:,} tot {counts[-1]:,}."),
                    "gd": f"{g['rating']}★", "best": f"{best_c} {rated[best_c]['rating']}★",
                    "rank": rank_of(g["rating"], [a["rating"] for a in rated.values()]), "n": len(rated),
                    "raw": g["rating"], "count": g["rating_count"], "min_count": counts[0] if counts else 0})

    # --- Year-1 cost (feature comparison) ---
    feats = _load("features.json")
    try:
        import features_page
        y1 = features_page.year1(feats).get("eenmanszaak", {})
    except Exception:
        y1 = {}
    totals = {c: v["total"] for c, v in y1.items() if v and v.get("total") is not None}
    if "GoDutch" in totals:
        best_c = min(totals, key=totals.get)
        eur = lambda x: ("−€" if x < 0 else "€") + f"{abs(x):,.0f}"
        out.append({"key": "cost", "name": ("Year-1 cost, one-person business", "Kosten jaar 1, eenmanszaak"), "tab": "features.html",
                    "define": ("What a sole trader (eenmanszaak) pays in year 1 on the cheapest plan with a card: monthly fee × paid months − sign-up bonus. Lower is better; a minus means the bonus is bigger than the fees. Per-payment fees not included.",
                               "Wat een eenmanszaak in jaar 1 betaalt voor het goedkoopste pakket met pas: maandprijs × betaalde maanden − welkomstbonus. Lager is beter; een min betekent dat de bonus groter is dan de kosten. Kosten per betaling niet meegeteld."),
                    "gd": eur(totals["GoDutch"]), "best": f"{best_c} {eur(totals[best_c])}",
                    "rank": rank_of(totals["GoDutch"], list(totals.values()), higher_better=False), "n": len(totals), "raw": totals["GoDutch"]})

    # --- Comparison site ---
    if rank_rows:
        holders = list(dict.fromkeys(r["brand"] for r in rank_rows))
        gd_spot = next((r["rank"] for r in rank_rows if r["brand"] == "GoDutch"), None)
        out.append({"key": "bank_nl", "name": ("Featured on Bank.nl", "Uitgelicht op Bank.nl"), "tab": "#ranking",
                    "define": ("The highlighted spots at the top of Bank.nl's ZZP and business-account comparisons, the list many entrepreneurs read before choosing.",
                               "De uitgelichte plekken bovenaan de vergelijkingen van zzp- en zakelijke rekeningen op Bank.nl, de lijst die veel ondernemers lezen voor ze kiezen."),
                    "gd": f"#{gd_spot}" if gd_spot else ("Not featured", "Niet uitgelicht"),
                    "best": ", ".join(holders[:4]), "rank": gd_spot, "n": None, "raw": gd_spot, "holders": holders,
                    "status": "ahead" if gd_spot and gd_spot <= 2 else ("mid" if gd_spot else "behind")})

    # --- Google ads ---
    ads = {r["competitor"]: ads_number((r.get("data") or {}).get("total")) for r in res.values()
           if r["signal"] == "ads" and r["status"] == "OK"}
    ads = {c: n for c, n in ads.items() if n is not None}
    if "GoDutch" in ads and len(ads) > 1:
        best_c = max(ads, key=ads.get)
        out.append({"key": "ads", "name": ("Google ads running", "Lopende Google-advertenties"), "tab": "#ads",
                    "define": ("Number of different Google ads shown in the Netherlands in the last 30 days (Google Ads Transparency Center, rounded by Google). A measure of how hard each company is pushing paid search, not of results.",
                               "Aantal verschillende Google-advertenties getoond in Nederland in de laatste 30 dagen (Google Ads Transparency Center, door Google afgerond). Een maat voor hoe hard elk bedrijf inzet op betaald zoeken, niet voor resultaat."),
                    "gd": f"~{ads['GoDutch']:,}", "best": f"{best_c} ~{ads[best_c]:,}",
                    "rank": rank_of(ads["GoDutch"], list(ads.values())), "n": len(ads), "raw": ads["GoDutch"],
                    "status": "neutral"})
    return out


def actions(ms, snapshot, competitors, with_offer, fast, gd_onb, gd_ads_headlines):
    """What to do, triggered by the numbers. Each: title, why, channel, watch (metric), tab."""
    m = {x["key"]: x for x in ms}
    acts = []
    ot = (snapshot["results"].get("Otterly.AI|ai_sov") or {}).get("data") or {}
    own = {"godutch.com", "abnamro.nl", "triodos.nl", "asnbank.nl", "snsbank.nl", "mollie.com"} | {
        re.sub(r"^www\.", "", c.lower().replace(" business", "")) for c in competitors}
    third = [s["domain"] for s in ot.get("sites", []) if not s.get("main")
             and not any(o.split(".")[0] in s["domain"] for o in own)][:4]

    if "ai_sov" in m and m["ai_sov"]["rank"] > 3:
        a, c = m["ai_sov"], m.get("ai_cov")
        cov = (f" GoDutch is named in {c['raw']:g}% of answers, {c['leader']} in {c['best_raw']:g}%.", f" GoDutch wordt genoemd in {c['raw']:g}% van de antwoorden, {c['leader']} in {c['best_raw']:g}%.") if c else ("", "")
        sites = ", ".join(third) or "comparison and review sites"
        acts.append({"title": ("Get GoDutch onto the sites AI assistants quote", "Zorg dat GoDutch op de sites staat die AI-assistenten citeren"),
                     "why": (f"GoDutch is #{a['rank']} of {a['n']} in AI share of voice ({a['gd']} vs {a['best']}).{cov[0]} The AI tools lean on {sites}.",
                             f"GoDutch staat #{a['rank']} van {a['n']} in AI share of voice ({a['gd']} vs {a['best']}).{cov[1]} De AI-tools leunen op {sites}."),
                     "channel": ("PR & content", "PR & content"), "watch": ("AI share of voice", "AI share of voice"), "tab": "#ai"})
    if "bank_nl" in m and not m["bank_nl"]["raw"]:
        h = m["bank_nl"]["holders"]
        acts.append({"title": ("Win a featured spot on Bank.nl", "Win een uitgelichte plek op Bank.nl"),
                     "why": (f"{', '.join(h)} hold the highlighted spots on Bank.nl's ZZP and business comparisons; GoDutch has none, and Bank.nl is also a site AI assistants cite.",
                             f"{', '.join(h)} hebben de uitgelichte plekken in de zzp- en zakelijke vergelijkingen van Bank.nl; GoDutch heeft er geen, en Bank.nl wordt ook door AI-assistenten geciteerd."),
                     "channel": ("Partnerships / paid listing", "Partnerships / betaalde plaatsing"), "watch": ("Sign-ups from comparison sites", "Aanmeldingen via vergelijkingssites"), "tab": "#ranking"})
    euro_ad = next((h for h in gd_ads_headlines if "€" in h), None)
    if euro_ad:
        acts.append({"title": ("Put the ad bonus on godutch.com", "Zet de advertentiebonus op godutch.com"),
                     "why": (f"GoDutch's Google ads promise “{euro_ad}”, but the website shows no sign-up bonus, while {len(with_offer)} of {len(competitors)} competitors show an offer on their own pages. Visitors from the ad can't find what they clicked for.",
                             f"De Google-advertenties van GoDutch beloven “{euro_ad}”, maar de website toont geen welkomstbonus, terwijl {len(with_offer)} van {len(competitors)} concurrenten een aanbod op hun eigen pagina’s tonen. Bezoekers vanuit de advertentie vinden niet waarop ze klikten."),
                     "channel": ("Website", "Website"), "watch": ("Sign-up rate from paid traffic", "Aanmeldratio vanuit betaald verkeer"), "tab": "#ads"})
    if "app" in m and (m["app"]["rank"] >= m["app"]["n"] - 2):
        a, t = m["app"], m.get("tp")
        tp_txt = (f", while Trustpilot customers give {t['gd']}", f", terwijl klanten op Trustpilot {t['gd']} geven") if t else ("", "")
        acts.append({"title": ("Ask happy customers for an App Store rating", "Vraag tevreden klanten om een App Store-beoordeling"),
                     "why": (f"The app is #{a['rank']} of {a['n']} at {a['gd']} from only {a['count']:,} ratings{tp_txt[0]}. Competitors have {a['min_count']:,}+ ratings, so a few unhappy users set GoDutch's score.",
                             f"De app staat #{a['rank']} van {a['n']} met {a['gd']} uit maar {a['count']:,} beoordelingen{tp_txt[1]}. Concurrenten hebben {a['min_count']:,}+ beoordelingen, dus een paar ontevreden gebruikers bepalen de score van GoDutch."),
                     "channel": ("Email & in-app", "E-mail & in-app"), "watch": ("App Store rating count", "Aantal App Store-beoordelingen"), "tab": "#complaints"})
    if len(fast) >= 3 and not any(re.search(r"\bmin", o, re.I) for o in gd_onb):
        promise = gd_onb[0] if gd_onb else "no clear promise"
        acts.append({"title": ("Set one clear, honest speed promise", "Kies één duidelijke, eerlijke snelheidsbelofte"),
                     "why": (f"{len(fast)} of {len(competitors)} competitors promise an account “in 5 minutes”; GoDutch's pricing page says “{promise}”. Promise what the identity check really takes, and say what to have ready.",
                             f"{len(fast)} van {len(competitors)} concurrenten beloven een rekening “in 5 minuten”; de prijspagina van GoDutch zegt “{promise}”. Beloof wat de identiteitscheck echt kost, en zeg wat je klaar moet hebben."),
                     "channel": ("Website & ads", "Website & advertenties"), "watch": ("Sign-ups that finish the ID check", "Aanmeldingen die de ID-check afronden"), "tab": "#offers"})
    return acts


def render(snapshot, history, cfg, L, H, C, fmt, *, apps, rank_rows, competitors, with_offer, fast, gd_onb, type_label):
    res = snapshot["results"]
    ms = metrics(snapshot, apps, rank_rows, competitors)
    gd_ads = [a.get("headline") or "" for a in ((res.get("GoDutch|ads") or {}).get("data") or {}).get("ads", [])]
    acts = actions(ms, snapshot, competitors, with_offer, fast, gd_onb, gd_ads)

    def two(x):
        return x if isinstance(x, tuple) else (x, x)

    for x in ms:
        x["st"] = x.get("status") or status(x["rank"], x["n"])
    ST = {"ahead": ("blue", ("Ahead", "Voorop")), "mid": ("amber", ("Mid-pack", "Middenmoot")),
          "behind": ("red", ("Behind", "Achter")), "neutral": ("grey", ("Context", "Context"))}

    # ---- 1. bottom line ----
    def rows(st):
        """One plain row per measure: its name on the left, GoDutch's rank on the right. Links to the detail tab."""
        items = [x for x in ms if x["st"] == st]

        def rank(x):
            if x["rank"] and x["n"]:
                return f"#{x['rank']} {L('of', 'van')} {x['n']}"
            if x["rank"]:
                return f"#{x['rank']}"
            return L(*two(x.get("gd", "–"))) if isinstance(x.get("gd"), tuple) else "–"
        return "".join(f"<a class='bl-i' href='{x['tab']}'><span>{L(*x['name'])}</span><b>{rank(x)}</b></a>" for x in items)
    lead, trail = rows("ahead"), rows("behind")
    so = (L("The product competes on price and how people feel about it. The gap is being found and chosen: AI answers, comparison sites and app ratings. The actions below target that.",
            "Het product kan mee op prijs en op hoe mensen erover denken. Het gat zit in gevonden en gekozen worden: AI-antwoorden, vergelijkingssites en app-beoordelingen. De acties hieronder richten zich daarop.")
          if trail else "")
    none = f"<p class='bl-none'>{L('None in the latest run', 'Geen in de laatste run')}</p>"
    bottom = (f"<div class='card exec-bl'><div class='ch'><h2>{L('Bottom line', 'Kern')}</h2>"
              f"<span class='muted small'>{L(f'GoDutch against {len(competitors)} competitors', f'GoDutch tegenover {len(competitors)} concurrenten')}</span></div>"
              + (f"<p class='bl-so'>{so}</p>" if so else "")
              + f"<div class='bl-cols'><div><div class='bl-h'>{L('Where GoDutch leads', 'Waar GoDutch voorop ligt')}</div>{lead or none}</div>"
              f"<div><div class='bl-h'>{L('Where GoDutch trails', 'Waar GoDutch achterloopt')}</div>{trail or none}</div></div></div>")

    # ---- 2. actions ----
    cards = "".join(
        f"<div class='act'><div class='num'>{i + 1}</div><div class='body'><h3>{L(*a['title'])}</h3>"
        f"<p class='small'>{L(*a['why'])}</p>"
        f"<div class='meta'><span class='chip blue'>{L('Channel', 'Kanaal')}: {L(*a['channel'])}</span>"
        f"<span class='chip grey'>{L('Watch', 'Volg')}: {L(*a['watch'])}</span>"
        f"<a class='small' href='{a['tab']}'>{L('see data', 'bekijk data')} →</a></div></div></div>"
        for i, a in enumerate(acts))
    acts_card = (f"<div class='card section'><div class='ch'><h2>{L('What to act on', 'Waar actie op nodig is')}</h2>"
                 f"<span class='muted small'>{L('triggered by this run’s numbers; most impact on sign-ups first', 'volgt uit de cijfers van deze run; meeste impact op aanmeldingen eerst')}</span></div>"
                 f"{cards or L('Nothing needs action this run.', 'Niets vraagt om actie deze run.')}</div>")

    # ---- 3. scorecard ----
    rows = ""
    for x in ms:
        cls, lab = ST.get(x["st"], ST["neutral"])
        gd = L(*two(x["gd"]))
        rank = (f"#{x['rank']} {L('of', 'van')} {x['n']}" if x["n"] and x["rank"] else "–")
        rows += (f"<tr><td style='min-width:170px'><b>{L(*x['name'])}</b><div class='small muted'>{L(*x['define'])}</div></td>"
                 f"<td class='gdv'>{gd}</td><td class='small'>{E(x['best'])}</td><td style='white-space:nowrap'>{rank}</td>"
                 f"<td><span class='chip {cls}'>{L(*lab)}</span></td><td><a class='small' href='{x['tab']}'>→</a></td></tr>")
    score_card = (f"<div class='card section'><div class='ch'><h2>{L('Scorecard: GoDutch vs competitors', 'Scorekaart: GoDutch vs concurrenten')}</h2>"
                  f"<span class='muted small'>{L('rank 1 = best · Ahead = top 3 · Behind = bottom 3', 'rang 1 = best · Voorop = top 3 · Achter = laatste 3')}</span></div>"
                  f"<table class='score'><tr><th>{L('Metric and what it measures', 'Maatstaf en wat die meet')}</th><th>GoDutch</th>"
                  f"<th>{L('Best competitor', 'Beste concurrent')}</th><th>{L('Rank', 'Rang')}</th><th>{L('Status', 'Status')}</th><th></th></tr>{rows}</table></div>")

    # ---- 4. what changed ----
    last = history[0] if history else {"changes": [], "first_run": True}
    key = [c for c in last.get("changes", []) if c.get("key")]
    order = ["offer", "price", "onboarding", "ranking", "complaint", "ai", "headline"]
    singles = sorted([c for c in key if c["type"] != "ad"], key=lambda c: (c["competitor"] == "GoDutch",
                     order.index(c["type"]) if c["type"] in order else 9))
    ads_by = {}
    for c in key:
        if c["type"] == "ad":
            ads_by.setdefault(c["competitor"], []).append(c["text"])
    chip = lambda t: f"<span class='chip grey'>{L(*type_label.get(t, (t, t)))}</span>"
    ch_rows = "".join(f"<tr data-type='{E(c['type'])}'><td><b>{E(c['competitor'])}</b></td><td>{C(c['text'])}</td><td>{chip(c['type'])}</td></tr>" for c in singles)
    ch_rows += "".join(
        f"<tr data-type='ad'><td><b>{E(comp)}</b></td><td>{L(f'{len(t)} new Google ad(s), e.g. ', f'{len(t)} nieuwe Google-advertentie(s), bijv. ')}"
        f"<span class='muted'>{E(next((x for x in t if re.search(r'€|gratis|free|bonus|cashback', x, re.I)), t[0]).replace('New ad: ', ''))}</span></td><td>{chip('ad')}</td></tr>"
        for comp, t in sorted(ads_by.items(), key=lambda x: (x[0] == "GoDutch", -len(x[1]))))
    ch_types = [t for t in order + ["ad"] + sorted({c["type"] for c in key} - set(order) - {"ad"})
                if any(c["type"] == t for c in key)]
    n_rows = lambda t: len(ads_by) if t == "ad" else sum(c["type"] == t for c in singles)
    ch_filters = (f"<div class='filters'><span class='small muted'>{L('Filter by type:', 'Filter op soort:')}</span> "
                  f"<button class='fbtn on' data-f=''>{L('All', 'Alles')} · {len(singles) + len(ads_by)}</button>"
                  + "".join(f"<button class='fbtn' data-f='{E(t)}'>{L(*type_label.get(t, (t, t)))} · {n_rows(t)}</button>" for t in ch_types)
                  + "</div>") if len(ch_types) > 1 else ""
    changed = (f"<div class='card section'><div class='ch'><h2>{L('What changed since the last run', 'Wat is er veranderd sinds de vorige run')}</h2>"
               f"<a class='btn' href='#changes'>{L('All changes', 'Alle wijzigingen')}</a></div>"
               + (f"{ch_filters}<table>{ch_rows}</table>" if ch_rows else f"<p class='muted small'>{L('No key changes in the latest run.', 'Geen belangrijke wijzigingen in de laatste run.')}</p>")
               + f"<div class='note'>{L('Offers, prices, onboarding promises and rankings first; new ads grouped per company.', 'Aanbod, prijzen, beloftes over openen en rankings eerst; nieuwe advertenties per bedrijf gegroepeerd.')}</div></div>")

    asof = L(f"Data from the run of {fmt(snapshot['run_at'], short=True)} UTC", f"Gegevens uit de run van {fmt(snapshot['run_at'], nl=True)} UTC")
    return (f"<p class='small muted' style='margin:0 0 12px'>{asof} · {L('click any → to see the detail tab', 'klik op een → voor het detailtabblad')}</p>"
            + bottom + acts_card + score_card + changed)


CSS = """
.exec-bl .ch{margin-bottom:6px}
.exec-bl .bl-so{font-size:14.5px;line-height:1.55;margin:0 0 16px;max-width:820px}
.bl-cols{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:28px}
.bl-h{font-size:13px;font-weight:600;color:var(--muted);padding-bottom:6px;border-bottom:1px solid var(--line)}
a.bl-i{display:flex;justify-content:space-between;gap:12px;padding:8px 0;border-bottom:1px solid var(--line);color:var(--ink);font-size:14px}
a.bl-i:hover{text-decoration:none;background:#FAF9F7}a.bl-i:hover span{text-decoration:underline}
a.bl-i b{font-weight:600;white-space:nowrap;font-variant-numeric:tabular-nums}
.bl-none{font-size:13px;color:var(--muted);margin:8px 0 0}
@media(max-width:1000px){.bl-cols{grid-template-columns:1fr;gap:16px}}
.act{display:flex;gap:14px;padding:14px 0;border-top:1px solid var(--line)}.act:first-of-type{border-top:0;padding-top:4px}
.act .num{width:28px;height:28px;border-radius:50%;background:var(--blue);color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700;flex-shrink:0}
.act h3{font-size:15px;margin:3px 0 4px}.act p{margin:0 0 8px;line-height:1.45}.act .meta{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
table.score td{vertical-align:top}table.score .gdv{font-size:18px;font-weight:700;color:var(--blue);white-space:nowrap}
"""
