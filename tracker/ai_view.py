"""Dashboard page 'AI answers': how often AI assistants name each bank when asked about business accounts.

render(...) returns the page's HTML. L(en, nl) gives a label in both languages; both(...) builds search text.
"""
import html
import re
from collections import Counter

E = html.escape
# sites that compare banks: being listed there is how a bank gets into AI answers
COMPARISON_SITES = ("bank.nl", "geld.nl", "onderneming.nl", "zzp-rekening", "independer", "consumentenbond", "moneyview",
                    "zakelijkerekening", "bankrekening", "vergelijk", "wijzer", "financieel", "ondernemersplein", "kvk.nl")


def share_rows(results):
    """{assistant: [answers]} for assistants that answered this run."""
    return {r["competitor"]: r["data"]["answers"] for r in results.values()
            if r["signal"] == "ai_answers" and r["status"] == "OK" and r.get("data")}


def otterly_card(snapshot, history, L, both, fmt):
    """Share of voice from Otterly.AI, if its API key is set. Empty string if it has never run."""
    r = snapshot["results"].get("Otterly.AI|ai_sov")
    if not r:
        return (f"<div class='card section'><div class='ch'><h2>{L('AI share of voice (Otterly.AI): not set up', 'AI share of voice (Otterly.AI): niet ingesteld')}</h2></div>"
                f"<p class='small' style='margin:0'>{L('Save an Otterly API key as the GitHub secret <code>OTTERLY_API_KEY</code>; the next run fills this in.', 'Sla een Otterly-API-sleutel op als GitHub-secret <code>OTTERLY_API_KEY</code>; de volgende run vult dit in.')}</p></div>")
    d = r.get("data")
    warn = (f"<p class='small' style='color:var(--red)'>{L('Broken', 'Kapot')}: {E(r.get('reason', ''))}"
            f"{L(' (showing the last numbers that worked)', ' (laatste werkende cijfers)') if d else ''}</p>") if r["status"] != "OK" else ""
    if not d:
        return f"<div class='card section'><div class='ch'><h2>AI share of voice (Otterly.AI)</h2></div>{warn}</div>"
    top = max([b["share_of_voice"] or 0 for b in d["brands"]] + [1])
    has_vis = any(b.get("visibility") for b in d["brands"])  # Otterly sends 0 for all when it has no score
    vis_th = f"""<th title="{L('Otterly’s combined score for how visible the bank is in AI answers', 'Otterly’s gecombineerde score voor hoe zichtbaar de bank is in AI-antwoorden')}">{L('Visibility score', 'Zichtbaarheidsscore')}</th>"""
    rows = "".join(
        f"<tr class='{'us' if b['main'] else ''}' data-s='{both(b['brand'])}'><td>{E(b['brand'])}</td>"
        f"<td style='min-width:160px'><div class='row'><span></span><b>{b['share_of_voice']}%</b></div>"
        f"<div class='bar' style='margin:2px 0 0'><i style='width:{max(2, round(100 * (b['share_of_voice'] or 0) / top))}%'></i></div></td>"
        f"<td>{b['coverage']}%</td><td>{b['mentions']}</td>"
        + (f"<td>{num(b.get('visibility'))}</td>" if has_vis else "") + f"<td>{sentiment(b)}</td></tr>"
        for b in d["brands"])
    pts = [(h["run_at"], h["ai_sov"]) for h in reversed(history[:30]) if h.get("ai_sov")]
    trend = ""
    if len(pts) > 1:
        main = [b["brand"] for b in d["brands"] if b["main"]]  # GoDutch always shown, highlighted, wherever it ranks
        names = [b["brand"] for b in d["brands"] if not b["main"]][:5] + main
        dates = "".join(f"<th>{L(fmt(t, short=True), fmt(t, nl=True))}</th>" for t, _ in pts)
        lines = "".join(f"<tr class='{'us' if n in main else ''}'><td>{E(n)}</td>" + "".join(f"<td>{s.get(n, '–')}{'%' if n in s else ''}</td>" for _, s in pts) + "</tr>" for n in names)
        trend = (f"<h3 style='margin:14px 0 6px'>{L('Trend per run', 'Trend per run')}</h3>"
                 f"<div style='overflow-x:auto'><table><tr><th>{L('Bank', 'Bank')}</th>{dates}</tr>{lines}</table></div>")
    sites = ", ".join(f"{E(s['domain'])} ({s['citations']})" for s in d.get("sites", [])) or "–"
    # How Otterly calculates the starred columns: help.otterly.ai/brand-report-kpi-definition (checked 11 Dec 2026)
    how = ("<p class='note' style='margin:8px 0 0;line-height:1.5'>"
           + L("* How Otterly counts: it asks each prompt once a day in each AI tool. A mention is one answer that names the bank; "
               "a bank named three times in one answer still counts once. Mentions is the total over the period shown. "
               "Share of voice is the bank's mentions divided by the mentions of all tracked banks, × 100, added up over every day "
               "and AI tool (not an average of daily percentages). In % of answers is the share of answers that name the bank at all.",
               "* Hoe Otterly telt: het stelt elke prompt één keer per dag in elke AI-tool. Een vermelding is één antwoord dat de bank "
               "noemt; een bank die drie keer in één antwoord staat, telt één keer. Vermeldingen is het totaal over de getoonde periode. "
               "Share of voice is het aantal vermeldingen van de bank gedeeld door de vermeldingen van alle gevolgde banken, × 100, "
               "opgeteld over alle dagen en AI-tools (geen gemiddelde van dagpercentages). In % van antwoorden is het aandeel "
               "antwoorden dat de bank überhaupt noemt.")
           + " <a href='https://help.otterly.ai/brand-report-kpi-definition' target='_blank' rel='noopener'>"
           + L("Otterly's definitions", "Definities van Otterly") + " ↗</a></p>")
    return f"""<div class='card section'><div class='ch'><h2>{L('AI share of voice (Otterly.AI)', 'AI share of voice (Otterly.AI)')}</h2>
<span class='muted small'>{E(d['report'] or '')} · {E(d['country'].upper())} · {E(d['from'])} – {E(d['to'])} · {d['prompts']} prompts</span></div>{warn}
<table><tr><th>{L('Bank', 'Bank')}</th><th>{L('Share of voice*', 'Share of voice*')}</th><th>{L('In % of answers', 'In % van antwoorden')}</th><th>{L('Mentions*', 'Vermeldingen*')}</th>{vis_th if has_vis else ''}<th title="{L('Otterly’s net sentiment score: higher is more positive. Hover a score for the positive/negative split.', 'Netto sentimentscore van Otterly: hoger is positiever. Ga over een score voor de verdeling positief/negatief.')}">{L('Sentiment', 'Sentiment')}</th></tr>{rows}</table>{how}{trend}
<p class='small'><b>{L('Most-cited sites', 'Meest geciteerde sites')}:</b> {sites}</p>
<div class='note'>{L('From Otterly.AI, a paid tool (free 7-day trial) that asks ChatGPT, Google AI Overviews, Perplexity and others the prompts set up in Otterly every day, through the consumer products.',
                     'Van Otterly.AI, een betaalde tool (7 dagen gratis proef) die ChatGPT, Google AI Overviews, Perplexity en anderen elke dag de in Otterly ingestelde prompts stelt, via de consumentenproducten.')}</div></div>"""


def num(x):
    return "–" if x is None else (f"{x:.0f}" if isinstance(x, (int, float)) else E(str(x)))


def sentiment(b):
    """Net sentiment score, coloured, with the positive/negative split on hover."""
    n = b.get("sentiment")
    if n is None:
        return "–"
    cls = "red" if n < 40 else ("amber" if n < 60 else "blue")
    tip = f"positive {num(b.get('positive'))} · negative {num(b.get('negative'))}" if b.get("positive") is not None else ""
    return f"<span class='chip {cls}' title='{E(tip)}'>{num(n)}</span>"


def md(text):
    """The little Markdown Otterly uses (links, bold, escaped dashes) as safe HTML."""
    t = E(text or "").replace("\\-", "-").replace("\\", "")
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r"<a href='\2' target='_blank' rel='noopener'>\1</a>", t)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)


ENGINE = {"chatgpt": "ChatGPT", "google": "Google AI Overviews", "google_ai_mode": "Google AI Mode", "perplexity": "Perplexity",
          "copilot": "Copilot", "gemini": "Gemini", "claude": "Claude", "grok": "Grok", "deepseek": "DeepSeek", "meta_ai": "Meta AI",
          "bing_ai_mode": "Bing AI Mode", "all": "All AI tools"}
GROUP = {"off_page": ("Get mentioned elsewhere", "Elders genoemd worden"), "on_page": ("GoDutch’s own website", "Eigen website van GoDutch"),
         "general": ("Tracking setup", "Instellingen tracking")}


def recs_card(snapshot, L, both):
    r = snapshot["results"].get("Otterly.AI|ai_sov") or {}
    rec = (r.get("data") or {}).get("recommendations")
    if not rec:
        return ""
    if rec.get("error") and not rec["items"]:
        return (f"<div class='card section'><div class='ch'><h2>{L('Otterly recommendations', 'Aanbevelingen van Otterly')}</h2></div>"
                f"<p class='small' style='color:var(--red)'>{L('Could not load', 'Niet geladen')}: {E(rec['error'])}</p></div>")
    if not rec["items"]:
        raw = rec.get("raw") or {}
        why = (L(f"Otterly returned {raw['returned']}, none usable (states: {raw.get('states')}).", f"Otterly gaf er {raw['returned']}, geen bruikbaar (status: {raw.get('states')}).")
               if raw.get("returned") else L("Otterly has none for this report yet; it builds them from a few days of answers.", "Otterly heeft er nog geen voor dit rapport; die komen na een paar dagen antwoorden."))
        return (f"<div class='card section'><div class='ch'><h2>{L('Otterly recommendations', 'Aanbevelingen van Otterly')}</h2></div>"
                f"<p class='small muted' style='margin:0'>{why}</p></div>")
    out = ""
    for g in ("off_page", "on_page", "general"):
        items = [i for i in rec["items"] if i.get("group") == g] or []
        if not items:
            continue
        rows = ""
        for i in items:
            eng = " ".join(f"<span class='chip grey' style='margin:2px 3px 2px 0'>{E(ENGINE.get(e, e))}</span>" for e in i["engines"])
            where = (f"<a href='{E(i['url'])}' target='_blank' rel='noopener'>{E(i.get('domain') or i['url'])}</a>" if i.get("url") else "")
            comp = (f"<div class='small muted'>{L('Mentions', 'Noemt')}: {E(', '.join(i['competitors']))}</div>" if i.get("competitors") else "")
            prom = (f"<div class='small muted'>{L('For', 'Bij')}: {E(' · '.join(i['prompts'][:3]))}</div>" if i.get("prompts") else "")
            steps = "".join(f"<li>{md(x.lstrip('- ').strip())}</li>" for x in i.get("suggestions", []))
            rows += (f"<tr data-s='{both(i['headline'] or '', i.get('domain') or '', *i.get('competitors', []))}'>"
                     f"<td style='min-width:260px'><b>{md(i['headline'])}</b>{comp}{prom}"
                     f"<details class='small'><summary>{L('why and how', 'waarom en hoe')}</summary>"
                     f"<div style='margin-top:6px'>{md(i.get('reasoning'))}</div>{'<ul>' + steps + '</ul>' if steps else ''}</details></td>"
                     f"<td>{where}{(' · ' + str(i['citations']) + L(' citations', ' citaties')) if i.get('citations') else ''}</td>"
                     f"<td>{eng}</td></tr>")
        out += (f"<h3 style='margin:14px 0 6px'>{L(*GROUP.get(g, (g, g)))} <span class='muted small'>({len(items)})</span></h3>"
                f"<table><tr><th>{L('What to do', 'Wat te doen')}</th><th>{L('Page', 'Pagina')}</th><th>{L('AI tools', 'AI-tools')}</th></tr>{rows}</table>")
    return (f"<div class='card section'><div class='ch'><h2>{L('Otterly recommendations', 'Aanbevelingen van Otterly')}</h2>"
            f"<span class='muted small'>{L('highest-impact first, as ranked by Otterly', 'grootste impact eerst, volgens Otterly')}</span></div>{out}"
            f"<div class='note'>{L('Generated by Otterly.AI from the same AI answers: pages and threads the AI tools already cite that name competitors but not GoDutch, and GoDutch pages to improve. Shown as given; check each before acting.', 'Gemaakt door Otterly.AI op basis van dezelfde AI-antwoorden: pagina’s en threads die de AI-tools al citeren en die concurrenten noemen maar GoDutch niet, en GoDutch-pagina’s om te verbeteren. Zoals gegeven; controleer elk punt voor je iets doet.')}</div></div>")


def render(snapshot, history, cfg, L, both, fmt):
    sov = otterly_card(snapshot, history, L, both, fmt) + recs_card(snapshot, L, both)
    return sov + _render_answers(snapshot, history, cfg, L, both, fmt)


def _render_answers(snapshot, history, cfg, L, both, fmt):
    ai = cfg.get("ai_answers")
    if not ai:
        return ""
    res = snapshot["results"]
    by_ai = share_rows(res)
    assistants = list(ai["assistants"])
    broken = {r["competitor"]: r.get("reason", "") for r in res.values() if r["signal"] == "ai_answers" and r["status"] != "OK"}
    not_set = [n for n in assistants if n not in by_ai and n not in broken]
    en_q = {q["q"]: q.get("en", q["q"]) for q in ai["questions"]}
    all_answers = [a for ans in by_ai.values() for a in ans]
    total = len(all_answers)

    # Assistants without a key are simply left out (how to add one: README). Nothing collected = show nothing.
    setup = ""
    if not total:
        return ""

    # ---- headline numbers ----
    named = Counter(b for a in all_answers for b in a["brands"])
    gd = named.get("GoDutch", 0)
    leader, lead_n = (named.most_common(1) or [("–", 0)])[0]
    firsts = Counter(a["brands"][0] for a in all_answers if a["brands"])
    per_ai = " · ".join(f"{E(n)} {sum('GoDutch' in a['brands'] for a in ans)}/{len(ans)}" for n, ans in by_ai.items())
    kpis = f"""<div class='card'><div class='ch'><h2>{L('AI answers today', 'AI-antwoorden vandaag')}</h2>
<span class='muted small'>{L(f'{total} answers from {len(by_ai)} assistant(s), {len(ai["questions"])} questions each', f'{total} antwoorden van {len(by_ai)} assistent(en), elk {len(ai["questions"])} vragen')}</span></div>
<div class='kpis'>
<div class='kpi'><div class='lab'>{L('GoDutch named', 'GoDutch genoemd')}</div><div class='val'>{gd}/{total}</div>
<span class='chip {"red" if gd == 0 else "blue"}'>{round(100 * gd / total)}%</span><div class='note'>{per_ai}</div></div>
<div class='kpi'><div class='lab'>{L('Named most often', 'Vaakst genoemd')}</div><div class='val'>{E(leader)}</div>
<span class='chip grey'>{lead_n}/{total} · {round(100 * lead_n / total)}%</span></div>
<div class='kpi'><div class='lab'>{L('Named first most often', 'Vaakst als eerste genoemd')}</div><div class='val'>{E(firsts.most_common(1)[0][0]) if firsts else '–'}</div>
<span class='chip grey'>{L(f"first in {firsts.most_common(1)[0][1] if firsts else 0} answers", f"eerst in {firsts.most_common(1)[0][1] if firsts else 0} antwoorden")}</span></div>
</div></div>"""

    # ---- share per bank, per assistant ----
    banks = [b for b, _ in named.most_common()]
    if "GoDutch" not in banks:
        banks.append("GoDutch")
    head = "".join(f"<th>{E(n)}</th>" for n in by_ai)
    rows = ""
    for b in banks:
        cells = "".join(f"<td>{sum(b in a['brands'] for a in ans)}/{len(ans)}</td>" for ans in by_ai.values())
        pct = round(100 * named.get(b, 0) / total)
        rows += (f"<tr class='{'us' if b == 'GoDutch' else ''}' data-s='{both(b)}'><td>{E(b)}</td>{cells}"
                 f"<td style='min-width:140px'><div class='row'><span></span><b>{pct}%</b></div><div class='bar' style='margin:2px 0 0'><i style='width:{max(2, pct)}%'></i></div></td></tr>")
    share = f"""<div class='card section'><div class='ch'><h2>{L('How often each bank is named', 'Hoe vaak elke bank wordt genoemd')}</h2>
<span class='muted small'>{L('answers naming the bank, per assistant', 'antwoorden die de bank noemen, per assistent')}</span></div>
<table><tr><th>{L('Bank', 'Bank')}</th>{head}<th>{L('All answers', 'Alle antwoorden')}</th></tr>{rows}</table></div>"""

    # ---- trend from history ----
    pts = [(h["run_at"], h["ai_share"]) for h in reversed(history[:30]) if h.get("ai_share")]
    trend = ""
    if pts:
        top = [b for b in banks[:4]] + ([] if "GoDutch" in banks[:4] else ["GoDutch"])
        lines = "".join(
            f"<tr class='{'us' if b == 'GoDutch' else ''}'><td>{E(b)}</td>"
            + "".join(f"<td>{round(100 * s.get(b, [0, 1])[0] / max(1, next(iter(s.values()))[1]))}%</td>" for _, s in pts) + "</tr>"
            for b in top)
        dates = "".join(f"<th>{L(fmt(t, short=True), fmt(t, nl=True))}</th>" for t, _ in pts)
        trend = f"""<div class='card section'><div class='ch'><h2>{L('Trend', 'Trend')}</h2>
<span class='muted small'>{L('share of AI answers naming the bank, per run', 'aandeel AI-antwoorden dat de bank noemt, per run')}</span></div>
<div style='overflow-x:auto'><table><tr><th>{L('Bank', 'Bank')}</th>{dates}</tr>{lines}</table></div>
<div class='note'>{L('Answers vary from day to day; look at the direction over several runs, not one number.', 'Antwoorden verschillen per dag; kijk naar de richting over meerdere runs, niet naar één getal.')}</div></div>"""

    # ---- sources the assistants cite ----
    cited = Counter(s["domain"] for a in all_answers for s in {x["domain"]: x for x in a.get("sources", [])}.values())
    src_rows = "".join(
        f"<tr data-s='{both(d)}'><td><a href='https://{E(d)}'>{E(d)}</a>"
        f"{' <span class=' + chr(39) + 'chip amber' + chr(39) + '>' + L('comparison site', 'vergelijkingssite') + '</span>' if any(c in d for c in COMPARISON_SITES) else ''}</td>"
        f"<td>{n}</td></tr>" for d, n in cited.most_common(15))
    sources = f"""<div class='card section'><div class='ch'><h2>{L('Websites the AI assistants use', 'Websites die de AI-assistenten gebruiken')}</h2>
<span class='muted small'>{L('answers citing each site', 'antwoorden die de site als bron noemen')}</span></div>
<table><tr><th>{L('Website', 'Website')}</th><th>{L('Answers', 'Antwoorden')}</th></tr>{src_rows or ''}</table>
<div class='note'>{L('Why it matters: AI assistants repeat what these sites say. Getting GoDutch listed and reviewed on them is the most direct way into AI answers.',
                     'Waarom dit telt: AI-assistenten herhalen wat deze sites zeggen. GoDutch daar laten opnemen en beoordelen is de meest directe weg naar AI-antwoorden.')}</div></div>"""

    # ---- answers per question ----
    qrows = ""
    for q in ai["questions"]:
        cells = ""
        for n, ans in by_ai.items():
            a = next((x for x in ans if x["q"] == q["q"]), None)
            if not a:
                cells += "<td class='muted'>–</td>"
                continue
            chips = "".join(f"<span class='chip {'blue' if b == 'GoDutch' else 'grey'}' style='margin:2px 3px 2px 0'>{i + 1}. {E(b)}</span>"
                            for i, b in enumerate(a["brands"])) or f"<span class='muted small'>{L('no bank named', 'geen bank genoemd')}</span>"
            cells += (f"<td>{chips}<details class='small'><summary>{L('answer', 'antwoord')}</summary>"
                      f"<div style='white-space:pre-wrap;max-height:320px;overflow:auto;margin-top:6px'>{E(a['text'])}</div>"
                      f"<div class='muted' style='margin-top:6px'>{L('Sources', 'Bronnen')}: {', '.join(E(s['domain']) for s in a.get('sources', [])) or '–'}</div></details></td>")
        qrows += (f"<tr data-s='{both(q['q'], q.get('en', ''))}'><td style='min-width:200px'>{L(en_q[q['q']], q['q'])}</td>{cells}</tr>")
    per_q = f"""<div class='card section'><div class='ch'><h2>{L('Answers per question', 'Antwoorden per vraag')}</h2>
<span class='muted small'>{L('banks in the order the assistant named them; open “answer” for the full text, as given', 'banken in de volgorde waarin de assistent ze noemde; open “antwoord” voor de volledige tekst, zoals gegeven')}</span></div>
<table><tr><th>{L('Question', 'Vraag')}</th>{head}</tr>{qrows}</table>
<div class='note'>{L('Asked through each assistant’s API with web search on, the same questions every run. The API is not the consumer app (no memory, location or personalisation), so treat this as a trend. Questions are in tracker/config.json.',
                     'Gesteld via de API van elke assistent met zoeken op internet aan, elke run dezelfde vragen. De API is niet de app voor consumenten (geen geheugen, locatie of personalisatie), dus zie dit als trend. De vragen staan in tracker/config.json.')}</div></div>"""

    broken_html = "".join(f"<p class='small' style='color:var(--red)'>{E(n)}: {E(r)}</p>" for n, r in broken.items())
    return kpis + broken_html + share + trend + sources + per_q + setup
