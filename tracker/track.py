"""GoDutch competitor tracker.

Each run:
  1. visits every source in config.json (web pages in a headless browser, App Store via Apple's public API)
  2. extracts the signals that matter for sign-ups: prices, campaign/promo lines, headline, app rating, new reviews
  3. compares with the previous run and writes what changed
  4. health-checks every source and flags it BROKEN instead of silently returning nothing
  5. rebuilds the dashboard (docs/index.html)
  6. checks that every fact behind the switcher ads still holds (ad_facts.py); a broken source or a fact that
     newly needs a re-check goes to ALERT.txt, which fails the workflow so GitHub emails the repo owner

Run locally:  .venv/bin/python tracker/track.py
"""
import datetime as dt
import hashlib
import html
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "tracker" / "config.json"
DATA = ROOT / "docs" / "data"
SNAPS = DATA / "snapshots"
LATEST = DATA / "latest.json"
HISTORY = DATA / "history.json"
DASHBOARD = ROOT / "docs" / "index.html"

MIN_CHARS = 800  # a real pricing/home page has far more text; less means blocked or empty
PROMO_RE = re.compile(
    r"bonus|gratis|free|actie|korting|discount|cashback|rente|interest|maanden|months|"
    r"welkom|welcome|cadeau|nieuw|new|%|aanbieding|offer|promo|trial|proef",
    re.I,
)
PRICE_RE = re.compile(r"€\s?\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{1,2})?(?!\d)")
# Sign-up offers: the signal most likely to move a comparing entrepreneur
OFFER_RE = re.compile(
    r"bonus|welkomst|welcome (bonus|offer|gift)|cadeau|\bontvang je\b|\bkorting\b|\bdiscount\b|\bactie\b|startersactie|"
    r"\baanbieding\b|\boffers?\b|\bpromo\b|"
    r"(eerste|first)\s+\d+\s+(maanden|months)|\d+\s+(maanden|months)\s+(gratis|free)|gratis\s+voor|free\s+for|"
    r"cashback|\btrial\b|proefperiode",
    re.I,
)
# Onboarding promise: how fast / how easy opening an account is claimed to be
ONBOARD_RE = re.compile(
    r"[^.\n]{0,60}\b(binnen|in|within|under|onder)\s+(\d+|een|één|a|one)\s*"
    r"(minuten|minuut|minutes?|min\.?|uur|hours?|werkdagen|werkdag|dagen|dag|business days?|working days?|days?)\b[^.\n]{0,60}"
    r"|[^.\n]{0,60}\b(direct|instant|meteen|same day|dezelfde dag|vandaag nog)\b[^.\n]{0,40}(rekening|account|iban|open)[^.\n]{0,40}",
    re.I,
)
# Order of importance for sign-ups (see README)
KEY_TYPES = ["offer", "price", "onboarding", "ranking", "complaint", "headline", "ad", "ai"]


def now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


# ---------- fetching ----------

WATCH_TEXT = {}  # url -> all text on the page, including collapsed FAQ answers, for sources with 'watch'


def fetch_pages(sources):
    """Load all web pages in one headless Chromium session. Returns {url: (status, text, h1, error)}."""
    from playwright.sync_api import sync_playwright

    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(locale="nl-NL", viewport={"width": 1280, "height": 900})
        for s in sources:
            url = s["url"]
            page = ctx.new_page()
            try:
                resp = page.goto(url, wait_until="domcontentloaded", timeout=45000)
                try:  # let JS-rendered prices and rates finish loading
                    page.wait_for_load_state("networkidle", timeout=15000)
                except Exception:
                    pass
                page.wait_for_timeout(2000)
                text = page.inner_text("body")
                if s.get("watch"):  # facts often sit in collapsed FAQ answers, which inner_text skips
                    WATCH_TEXT[url] = text + "\n" + page.evaluate("document.body.textContent")
                h1 = page.eval_on_selector_all("h1", "els => els.map(e => e.innerText.trim()).filter(Boolean)")
                out[url] = (resp.status if resp else None, text, (h1 or [""])[0], None)
            except Exception as e:  # network error, timeout, protocol error
                out[url] = (None, "", "", str(e).splitlines()[0][:200])
            finally:
                page.close()
        browser.close()
    return out


UA = "godutch-case-tracker/1.0"
_robots = {}


def robots_allows(url):
    """Respect each site's robots.txt. If robots.txt itself refuses us, treat the whole site as off-limits."""
    import urllib.robotparser
    from urllib.parse import urlparse

    p = urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _robots:
        rp = urllib.robotparser.RobotFileParser(base + "/robots.txt")
        try:
            rp.read()
        except Exception:
            rp.disallow_all = True
        _robots[base] = rp
    rp = _robots[base]
    return rp.can_fetch(UA, url) and rp.can_fetch("*", url)


def is_pdf(source):
    return source["signal"] == "fee_document" or source["url"].lower().endswith(".pdf")


def fetch_pdf(url):
    """Download an official fee PDF and return its text. Returns (status, text, title, error)."""
    import io
    from pypdf import PdfReader

    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=45) as r:
            data = r.read()
            status = r.status
        text = "\n".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(data)).pages)
        first = next((l.strip() for l in text.splitlines() if len(l.strip()) > 10), "")
        return status, text, first, None
    except urllib.error.HTTPError as e:
        return e.code, "", "", None
    except Exception as e:
        return None, "", "", str(e).splitlines()[0][:200]


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_app(app_id):
    look = get_json(f"https://itunes.apple.com/lookup?id={app_id}&country=nl")
    if not look.get("results"):
        raise ValueError("app not found in App Store lookup")
    a = look["results"][0]
    feed = get_json(f"https://itunes.apple.com/nl/rss/customerreviews/id={app_id}/sortby=mostrecent/json")
    entries = feed.get("feed", {}).get("entry", [])
    if isinstance(entries, dict):
        entries = [entries]
    reviews = [
        {
            "id": e["id"]["label"],
            "rating": int(e["im:rating"]["label"]),
            "date": e["updated"]["label"][:10],
            "title": e["title"]["label"],
            "text": e["content"]["label"],
        }
        for e in entries
        if "im:rating" in e
    ]
    return {
        "app_name": a.get("trackName"),
        "rating": round(a.get("averageUserRating") or 0, 2),
        "rating_count": a.get("userRatingCount"),
        "version": a.get("version"),
        "reviews": reviews[:50],
    }


# ---------- extracting ----------

def norm_price(p):
    return re.sub(r"\s", "", p).replace(",", ".")


def extract_watched(text, patterns):
    """Sentences that contain a fact an ad relies on (config 'watch'), word for word, so a change shows up."""
    out = []
    for raw in text.splitlines():
        for sent in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", raw).strip()):
            if 8 <= len(sent) <= 400 and any(re.search(w, sent, re.I) for w in patterns) and sent not in out:
                out.append(sent)
    return out[:20]


def extract_page(text, h1, watch=None, watch_text=None):
    lines = [re.sub(r"\s+", " ", l).strip() for l in text.splitlines()]
    lines = [l for l in lines if 12 <= len(l) <= 220]
    promos, seen = [], set()
    for l in lines:
        if PROMO_RE.search(l) and l.lower() not in seen:
            seen.add(l.lower())
            promos.append(l)
    # keep the whole line (word for word from the source), not just the matched fragment
    onboarding = []
    for l in lines:
        if ONBOARD_RE.search(l) and l.lower() not in {o.lower() for o in onboarding}:
            onboarding.append(l)
    data = {
        "headline": h1[:200],
        "prices": sorted({norm_price(p) for p in PRICE_RE.findall(text)}),
        "offers": [p for p in promos if OFFER_RE.search(p)][:20],
        "onboarding": onboarding[:10],
        "promo_lines": promos[:60],
        "text_hash": hashlib.sha1(re.sub(r"\s+", " ", text).encode()).hexdigest()[:12],
        "chars": len(text),
    }
    if watch:
        data["watched"] = extract_watched(watch_text or text, watch)
    return data


TRACKED = ["GoDutch", "bunq", "Knab", "Qonto", "Revolut", "Finom", "Rabobank", "ING", "ABN AMRO", "Triodos", "N26", "Wise"]


RATING_WORDS = {"uitstekend", "zeer goed", "goed", "voldoende", "redelijk"}


def _brand(line):
    return next((n for n in TRACKED if re.search(rf"\b{re.escape(n)}\b", line)), None)


def extract_ranking(text):
    """Parse a numbered 'best accounts' list. After each rank number come, in some order: an optional label or
    offer badge (e.g. 'ACTIE: 6 maanden gratis', 'Meest gekozen'), the product name, and a description."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    rows = []
    for i, l in enumerate(lines[:-1]):
        if not (re.fullmatch(r"\d{1,2}", l) and int(l) == len(rows) + 1):
            continue
        window = [c for c in lines[i + 1:i + 5] if c.lower() not in RATING_WORDS]
        # product = first short line naming a known brand, else the first short line
        p_idx = next((j for j, c in enumerate(window) if len(c) < 80 and _brand(c)), None)
        if p_idx is None:
            p_idx = next((j for j, c in enumerate(window) if len(c) < 80), None)
        if p_idx is None:
            continue
        product = window[p_idx]
        labels = [c for c in window[:p_idx] if len(c) < 80]
        after = window[p_idx + 1:]
        badge = next((c for c in labels + [c for c in after[:2] if len(c) < 80] if OFFER_RE.search(c) or c.upper().startswith("ACTIE")),
                     labels[0] if labels else "")
        detail = next((c for c in after if len(c) >= 40), "")
        brand = _brand(product) or product.split()[0]
        rows.append({"rank": int(l), "product": product, "brand": brand, "badge": badge, "detail": detail})
    gd = next((r["rank"] for r in rows if r["brand"] == "GoDutch"), None)
    return {"ranking": rows, "godutch_rank": gd}


def health(source, status, text, error):
    """Return None if healthy, else a human-readable reason."""
    if error:
        return f"could not load page ({error})"
    if status and status >= 400:
        hint = " (site blocks automated visits)" if status in (401, 403, 429) else ""
        return f"HTTP {status}{hint}"
    if len(text) < MIN_CHARS:
        snippet = re.sub(r"\s+", " ", text).strip()[:80]
        return f"page almost empty ({len(text)} characters: “{snippet}”), likely blocked or moved"
    missing = [w for w in source.get("expect", []) if w.lower() not in text.lower()]
    if not missing and source.get("watch") and not any(re.search(w, WATCH_TEXT.get(source.get("url"), text), re.I) for w in source["watch"]):
        missing = ["any of the watched facts"]
    if missing:
        return f"expected text missing: {', '.join(missing)} (page changed or moved)"
    if source["signal"] in ("pricing", "fee_document") and not PRICE_RE.search(text):
        return "pricing source shows no € prices"
    if source["signal"] == "ranking" and len(extract_ranking(text)["ranking"]) < 3:
        return "ranking list not found (page layout changed)"
    return None


# ---------- comparing ----------

def key(s):
    return f"{s['competitor']}|{s['signal']}"


def ad_key(headline):
    """Headlines compared loosely (OCR can differ by a character or a space between runs)."""
    return re.sub(r"[^a-z0-9€%]", "", headline.lower())


def diff(src, old, new):
    """List of human-readable changes for one source, each tagged with a type (see KEY_TYPES)."""
    if not old or old.get("status") != "OK" or new.get("status") != "OK":
        return []
    o, n, ch = old["data"], new["data"], []
    if src["signal"] == "app_store":
        if o["rating"] != n["rating"]:
            ch.append({"type": "rating", "text": f"App rating {o['rating']} → {n['rating']}"})
        if o["version"] != n["version"]:
            ch.append({"type": "release", "text": f"New app version {o['version']} → {n['version']}"})
        # Apple's feed sometimes returns a different batch of older reviews, so "new" = unseen AND
        # dated after the newest review we already had (not just an unseen id).
        old_ids = {r["id"] for r in o["reviews"]}
        if not o["reviews"]:
            return ch  # nothing to compare against yet: don't report the whole feed as new
        newest_seen = max(r["date"] for r in o["reviews"])
        for r in n["reviews"]:
            if r["id"] not in old_ids and r["date"] > newest_seen:
                t = "complaint" if r["rating"] <= 2 else "review"
                ch.append({"type": t, "text": f"New {r['rating']}★ review: “{r['title']}” — {r['text']}"})
        return ch
    if src["signal"] == "ai_answers":  # GoDutch named (or no longer named) for a question
        was = {a["q"]: "GoDutch" in a["brands"] for a in o.get("answers", [])}
        for a in n["answers"]:
            if a["q"] in was and was[a["q"]] != ("GoDutch" in a["brands"]):
                ch.append({"type": "ai", "text": f"GoDutch {'now named' if not was[a['q']] else 'no longer named'} for: “{a['q']}”"})
        return ch
    if src["signal"] == "ai_sov":  # Otterly share of voice moved by 2+ points for a bank
        was = {b["brand"]: b["share_of_voice"] for b in o.get("brands", [])}
        for b in n["brands"]:
            before, now_ = was.get(b["brand"]), b["share_of_voice"]
            if before is not None and now_ is not None and abs(now_ - before) >= 2:
                ch.append({"type": "ai", "text": f"AI share of voice {b['brand']}: {before}% → {now_}%"})
        return ch
    if src["signal"] == "ads":
        if not o.get("seen"):
            return ch  # first run with ads: nothing to compare against yet
        for a in n["ads"]:
            if a["headline"] and ad_key(a["headline"]) not in o["seen"]:
                ch.append({"type": "ad", "text": f"New ad: “{a['headline']}”"})
        return ch
    if src["signal"] == "ranking":
        def fmt(rows):
            return {r["brand"]: r["rank"] for r in rows}
        a, b = fmt(o["ranking"]), fmt(n["ranking"])
        for brand in sorted(set(a) | set(b)):
            if a.get(brand) != b.get(brand):
                was = f"#{a[brand]}" if brand in a else "not listed"
                now_ = f"#{b[brand]}" if brand in b else "not listed"
                ch.append({"type": "ranking", "text": f"{brand}: {was} → {now_}"})
        ob = {r["brand"]: r for r in o["ranking"]}
        for r in n["ranking"]:
            prev = ob.get(r["brand"], {})
            if r["badge"] and r["badge"] != prev.get("badge"):
                ch.append({"type": "offer", "text": f"{r['brand']} now highlighted with: “{r['badge']}”"})
            if r.get("detail") and r["detail"] != prev.get("detail") and OFFER_RE.search(r["detail"]):
                ch.append({"type": "offer", "text": f"{r['brand']} offer text: “{r['detail']}”"})
        return ch
    if "watched" in o and "watched" in n:  # facts an ad relies on (config 'watch')
        for l in n["watched"]:
            if l not in o["watched"]:
                ch.append({"type": "offer" if OFFER_RE.search(l) else "fact", "text": f"Watched fact, new wording: “{l}”"})
        for l in o["watched"]:
            if l not in n["watched"]:
                ch.append({"type": "offer" if OFFER_RE.search(l) else "fact", "text": f"Watched fact gone: “{l}”"})
    if o["headline"] != n["headline"]:
        ch.append({"type": "headline", "text": f"Headline changed: “{o['headline']}” → “{n['headline']}”"})
    for p in sorted(set(n["prices"]) - set(o["prices"])):
        ch.append({"type": "price", "text": f"New price on page: {p}"})
    for p in sorted(set(o["prices"]) - set(n["prices"])):
        ch.append({"type": "price", "text": f"Price removed from page: {p}"})
    for l in n.get("onboarding", []):
        if l not in o.get("onboarding", []):
            ch.append({"type": "onboarding", "text": f"New onboarding promise: “{l}”"})
    for l in o.get("onboarding", []):
        if l not in n.get("onboarding", []):
            ch.append({"type": "onboarding", "text": f"Onboarding promise removed: “{l}”"})
    for l in n["promo_lines"]:
        if l not in o["promo_lines"]:
            t = "offer" if OFFER_RE.search(l) else "promo"
            ch.append({"type": t, "text": f"{'New offer' if t == 'offer' else 'New text'}: “{l}”"})
    for l in o["promo_lines"]:
        if l not in n["promo_lines"]:
            t = "offer" if OFFER_RE.search(l) else "promo_removed"
            ch.append({"type": t, "text": f"{'Offer removed' if t == 'offer' else 'Removed text'}: “{l}”"})
    return ch


def ai_share(results):
    """How many AI answers named each bank this run: {bank: [named, total answers]}."""
    answers = [a for r in results.values() if r["signal"] == "ai_answers" and r["status"] == "OK"
               for a in r["data"]["answers"]]
    share = {}
    for a in answers:
        for b in a["brands"]:
            share[b] = share.get(b, 0) + 1
    return {b: [n, len(answers)] for b, n in share.items()} if answers else {}


# ---------- main ----------

def run():
    cfg = json.loads(CONFIG.read_text())
    import ads
    sources = cfg["sources"] + [  # one Google ads source per company, so a new competitor gets its ads too
        {"competitor": c, "signal": "ads", "url": ads.library_url(m["domain"]), "via": "Google Ads Transparency Center"}
        for c, m in cfg["competitors"].items() if m.get("domain") and m.get("track_ads", True)]
    import ai_answers  # one source per AI assistant whose API key is set
    sources += [{"competitor": n, "signal": "ai_answers", "link": a.get("link", ""), "via": f"{n} API ({a['model']}, web search on)"}
                for n, a in ai_answers.configured(cfg)[0]] if cfg.get("ai_answers") else []
    import otterly  # paid AI share-of-voice tool: only when its API key is set
    if otterly.is_set_up():
        sources.append({"competitor": "Otterly.AI", "signal": "ai_sov", "link": "https://app.otterly.ai",
                        "via": "Otterly.AI API (AI share of voice)"})
    prev =json.loads(LATEST.read_text()) if LATEST.exists() else {"results": {}}
    history = json.loads(HISTORY.read_text()) if HISTORY.exists() else []
    run_at = now()

    allowed = {s["url"]: robots_allows(s["url"]) for s in sources if "url" in s}
    pages = fetch_pages([s for s in sources if "url" in s and allowed[s["url"]] and not is_pdf(s) and s["signal"] != "ads"])
    ad_pages = ads.fetch_ads([s for s in sources if s["signal"] == "ads" and allowed[s["url"]]])
    ai_pages = ai_answers.collect(cfg) if any(s["signal"] == "ai_answers" for s in sources) else {}
    sov = otterly.collect(cfg) if otterly.is_set_up() else (None, None)
    for s in sources:
        if "url" in s and allowed[s["url"]] and is_pdf(s):
            pages[s["url"]] = fetch_pdf(s["url"])
    # Automatic repair (repair.py): retry, find moved pages, update reworded pages, or switch to a fallback.
    broken = []
    for s in sources:
        if "url" not in s or s["signal"] == "ads":
            continue
        if not allowed[s["url"]]:
            broken.append((s, "robots.txt does not allow automated visits to this page"))
        else:
            st, text, h1, err = pages[s["url"]]
            problem = health(s, st, text, err)
            if problem:
                broken.append((s, problem))
    fixes = {}
    if broken:
        import repair
        fixes = repair.repair(broken, prev["results"], run_at.date().isoformat())
        for s, _ in broken:
            if key(s) in fixes:
                pages[s["url"]] = fixes[key(s)][0]
                allowed[s["url"]] = True
        if any(changed for _, _, changed in fixes.values()):
            CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n")

    results, changes, newly_broken = {}, [], []
    for s in sources:
        k = key(s)
        try:
            if s["signal"] == "app_store":
                data, problem = fetch_app(s["app_id"]), None
                # Apple's review feed is flaky (sometimes empty or a different batch): keep reviews already seen
                old_data = (prev["results"].get(k) or {}).get("data") or {}
                merged = {r["id"]: r for r in old_data.get("reviews", [])}
                merged.update({r["id"]: r for r in data["reviews"]})
                data["reviews"] = sorted(merged.values(), key=lambda r: r["date"], reverse=True)[:100]
            elif s["signal"] == "ai_answers":
                data, err = ai_pages[s["competitor"]]
                problem = f"AI assistant did not answer ({err})" if err else None
            elif s["signal"] == "ai_sov":
                data, err = sov
                problem = f"Otterly.AI: {err}" if err else None
            elif not allowed[s["url"]]:
                data, problem = None, "robots.txt does not allow automated visits to this page; replace the source"
            elif s["signal"] == "ads":
                data, err = ad_pages[s["url"]]
                problem = f"could not load the ad library ({err})" if err else ads.health(data)
                if not problem:  # remember every headline seen, so only truly new ads count as changes
                    old_data = (prev["results"].get(k) or {}).get("data") or {}
                    seen = list(dict.fromkeys(old_data.get("seen", []) + [ad_key(a["headline"]) for a in data["ads"] if a["headline"]]))
                    data["seen"] = seen[-1000:]
            else:
                status, text, h1, err = pages[s["url"]]
                problem = health(s, status, text, err)
                data = None if problem else (extract_ranking(text) if s["signal"] == "ranking" else extract_page(text, h1, s.get("watch"), WATCH_TEXT.get(s["url"])))
        except Exception as e:
            data, problem = None, f"error: {str(e)[:200]}"

        old = prev["results"].get(k)
        if problem:
            since = old["broken_since"] if old and old.get("status") == "BROKEN" else run_at.isoformat()
            res = {"status": "BROKEN", "reason": problem, "broken_since": since, "data": (old or {}).get("data")}
            if not old or old.get("status") != "BROKEN":
                newly_broken.append(f"{k}: {problem}")
        else:
            res = {"status": "OK", "data": data}
            if k in fixes:
                res["fixed_note"] = fixes[k][1]
                changes.append({"competitor": s["competitor"], "signal": s["signal"], "type": "fixed",
                                "text": f"Fixed automatically: {fixes[k][1]}"})
            elif old and old.get("status") == "BROKEN":
                changes.append({"competitor": s["competitor"], "signal": s["signal"], "type": "fixed",
                                "text": "Source is working again"})
        res.update({"competitor": s["competitor"], "signal": s["signal"], "via": s.get("via"), "url": s.get("url") or s.get("link") or
                    f"https://apps.apple.com/nl/app/id{s['app_id']}"})
        results[k] = res
        for c in diff(s, old, res):
            changes.append({"competitor": s["competitor"], "signal": s["signal"],
                            "key": c["type"] in KEY_TYPES, **c})

    snapshot = {"run_at": run_at.isoformat(), "results": results}
    ads.drop_foreign(snapshot, [{"changes": changes}])  # ads in other languages aren't aimed at Dutch entrepreneurs
    SNAPS.mkdir(parents=True, exist_ok=True)
    (SNAPS / f"{run_at.strftime('%Y-%m-%dT%H%M')}.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=1))
    LATEST.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1))

    first_run = not prev["results"]
    history.insert(0, {
        "run_at": run_at.isoformat(),
        "first_run": first_run,
        "ok": sum(r["status"] == "OK" for r in results.values()),
        "broken": sum(r["status"] == "BROKEN" for r in results.values()),
        "newly_broken": newly_broken,
        "changes": changes,
        "ai_share": ai_share(results),  # per bank: [answers naming it, answers], for the trend chart
        "ai_sov": otterly.share(sov[0]) if sov[0] and "Otterly.AI|ai_sov" in results
                  and results["Otterly.AI|ai_sov"]["status"] == "OK" else {},  # Otterly: {bank: share of voice %}
    })
    ads.drop_foreign({}, history)  # also clears foreign ads that older runs stored
    HISTORY.write_text(json.dumps(history[:200], ensure_ascii=False, indent=1))

    from dashboard import displayed_texts, render
    import translate
    tr = translate.load()
    untranslated = translate.translate_missing(displayed_texts(snapshot, history), tr)
    translate.save(tr)
    if untranslated:
        print(f"  {len(untranslated)} text(s) shown untranslated (set ANTHROPIC_API_KEY to translate)")
    DASHBOARD.write_text(render(snapshot, history, cfg, tr))
    import features_page
    features_page.build()
    import part2_page
    part2_page.build()
    from dashboard import write_csv
    write_csv(snapshot, DATA / "data.csv")

    print(f"Run {run_at.isoformat()}: {len(results)} sources, {len(changes)} changes, "
          f"{history[0]['broken']} broken ({len(newly_broken)} new)")
    for c in changes:
        print(f"  CHANGE {c['competitor']} [{c['signal']}] {c['text'][:150]}")
    for b in newly_broken:
        print(f"  NEWLY BROKEN {b}")
    # Switcher ads: does every fact behind them still hold? (same check as the ads page)
    try:
        import ad_facts
        fact_alerts, fact_summary = ad_facts.check(prev, snapshot)
    except Exception as e:  # never let this stop the run: the data above must still be saved
        fact_alerts, fact_summary = [f"Switcher ads: the fact check crashed ({e!r})."], "Switcher ad facts: check crashed"
    print(fact_summary)
    for a in fact_alerts:
        print(f"  {a}")
    # Signal newly broken sources and ad facts that newly need a re-check to the scheduler (GitHub Actions emails on failure)
    alerts = [f"Source broken: {b}" for b in newly_broken] + fact_alerts
    if alerts:
        Path(ROOT / "ALERT.txt").write_text("\n".join(alerts))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    sys.exit(run())
