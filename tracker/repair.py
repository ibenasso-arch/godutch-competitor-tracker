"""Automatic repair of broken sources. Runs inside every tracker run (track.py), before results are saved.

For each broken web page or PDF it tries, in order:
  1. Temporary failure (timeout, HTTP 5xx/408/429): wait and try again, twice (about 1 and 3 minutes later).
  2. Same page, new wording: if the page still loads and looks like the same page (shares prices or promo lines with
     the last good data), keep the URL and update the expected words.
  3. Page moved: look for the new address in the site's sitemap and links (same site, robots.txt-allowed pages only),
     ranked by how similar the address is to the old one, and use the first that passes the health check.
  4. Fallback: if the source lists "fallbacks" (e.g. the company's page on Bank.nl), switch to the first one that works.
     The old address is kept as a fallback, so it can be switched back.

Never: disguising the tracker as a browser user, bypassing bot protection, or visiting pages robots.txt disallows.
A fix is written back to config.json (with an "auto_fixed" note) and shown on the dashboard as a "Source fixed" change.
A source that still can't be fixed stays BROKEN, and the run fails so GitHub emails the owner.
"""
import gzip
import re
import time
import urllib.request
from urllib.parse import urljoin, urlparse

from track import MIN_CHARS, PRICE_RE, UA, extract_page, fetch_pages, fetch_pdf, health, is_pdf, norm_price, robots_allows

TRANSIENT = re.compile(r"could not load page|HTTP (5\d\d|408|429)")
RETRY_WAITS = (60, 180)  # seconds before each retry
MAX_CANDIDATES = 8       # pages tried per moved source
PAGE_WORDS = {
    "pricing": ["pricing", "prijzen", "tarieven", "kosten", "plans", "plannen", "abonnement", "price", "fees", "zakelijke-rekening"],
    "homepage": ["business", "zakelijk", "bedrijven"],
    "support": ["contact", "klantenservice", "support"],
    "ranking": ["vergelijk", "zakelijke-rekening", "zzp", "rekening", "bankrekening"],
    "fee_document": ["tarieven", "fees", "kosten", "pdf"],
}


# ---------- fetching helpers ----------

def _get(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
    if url.endswith(".gz") or data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    return data.decode("utf-8", "ignore")


def fetch(sources):
    """{url: (status, text, h1, error)} for a list of source dicts, PDFs and web pages alike."""
    out = {}
    pages = [s for s in sources if not is_pdf(s)]
    if pages:
        out.update(fetch_pages(pages))
    for s in sources:
        if is_pdf(s):
            out[s["url"]] = fetch_pdf(s["url"])
    return out


def sitemap_urls(site, limit=4000):
    """Every page address in a site's sitemaps (robots.txt 'Sitemap:' lines, else /sitemap.xml)."""
    try:
        robots = _get(site + "/robots.txt")
        maps = [l.split(":", 1)[1].strip() for l in robots.splitlines() if l.lower().startswith("sitemap:")]
    except Exception:
        maps = []
    maps = maps or [site + "/sitemap.xml"]
    seen, urls = set(), []
    while maps and len(urls) < limit and len(seen) < 40:
        m = maps.pop(0)
        if m in seen or not robots_allows(m):
            continue
        seen.add(m)
        try:
            xml = _get(m)
        except Exception:
            continue
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)
        if "<sitemapindex" in xml:
            maps += locs
        else:
            urls += locs
    return urls


def page_links(urls):
    """Links found on a few pages (loaded the same way as normal sources)."""
    from playwright.sync_api import sync_playwright
    links = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(locale="nl-NL")
        for u in urls:
            if not robots_allows(u):
                continue
            page = ctx.new_page()
            try:
                page.goto(u, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(1500)
                links += page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")
            except Exception:
                pass
            finally:
                page.close()
        browser.close()
    return links


# ---------- judging candidates ----------

def site_of(netloc):
    """'assets.ing.com' -> 'ing.com': pages on the same company's site."""
    return ".".join(netloc.lower().split(":")[0].split(".")[-2:])


def _tokens(url):
    path = urlparse(url).path.lower()
    return {t for t in re.split(r"[/\-_.]+", path) if len(t) > 1 and not t.isdigit() and t not in ("html", "www", "pdf")}


def similarity(old, text):
    """Share of the last good prices / promo lines that are still on the new page (0–1)."""
    if not old:
        return 0.0
    new = extract_page(text, "")
    scores = []
    if old.get("prices"):
        scores.append(len(set(old["prices"]) & set(new["prices"])) / len(set(old["prices"])))
    if old.get("promo_lines"):
        scores.append(len(set(old["promo_lines"]) & set(new["promo_lines"])) / len(set(old["promo_lines"])))
    return max(scores or [0.0])


def relaxed_ok(src, result, old):
    """Page loads and is recognisably the same page, but the expected words changed. Returns new expect list or None."""
    status, text, _, err = result
    if err or (status and status >= 400) or len(text) < MIN_CHARS:
        return None
    if src["signal"] in ("pricing", "fee_document") and not PRICE_RE.search(text):
        return None
    if similarity(old, text) < 0.4:
        return None
    still = [w for w in src.get("expect", []) if w.lower() in text.lower()]
    brand = src["competitor"].split()[0]
    if not still and brand.lower() in text.lower():
        still = [brand]
    return still or None


def candidates(src, old_text_links=()):
    """Likely new addresses for a moved page on the same site, best first."""
    old = src["url"]
    p = urlparse(old)
    site = f"{p.scheme}://{p.netloc}"
    pool = set(sitemap_urls(site)) | set(old_text_links)
    parent = old.rsplit("/", 2)[0] + "/" if old.rstrip("/").count("/") > 3 else site + "/"
    pool |= set(page_links([site + "/", parent] + ([src["found_on"]] if src.get("found_on") else [])))
    want_pdf = is_pdf(src)
    old_tok = _tokens(old)
    first = (urlparse(old).path.strip("/").split("/") or [""])[0].lower()
    lang = first if re.fullmatch(r"[a-z]{2}(-[a-z]{2})?", first) else None  # e.g. 'nl', 'en', 'nl-nl'
    scored = []
    for u in pool:
        u = u.split("#")[0]
        q = urlparse(u)
        if site_of(q.netloc) != site_of(p.netloc) or u.rstrip("/") == old.rstrip("/"):
            continue
        if want_pdf != u.lower().endswith(".pdf"):
            continue
        tok = _tokens(u)
        score = 3 * len(tok & old_tok) + sum(w in u.lower() for w in PAGE_WORDS.get(src["signal"], []))
        u_first = (q.path.strip("/").split("/") or [""])[0].lower()
        if lang and u_first != lang:
            continue  # stay in the same language section of the site
        if score > 0:
            scored.append((score, -len(u), u))
    scored.sort(reverse=True)
    return [u for _, _, u in scored if robots_allows(u)][:MAX_CANDIDATES]


# ---------- main entry ----------

def repair(broken, prev_results, today):
    """broken: list of (source dict, problem). Mutates fixed source dicts in place (so config.json can be saved).
    Returns {source key: (result tuple, how it was fixed, config_changed)}."""
    from track import key
    fixed = {}
    todo = list(broken)

    # 1. temporary failures: try again later
    for wait in RETRY_WAITS:
        retry = [(s, p) for s, p in todo if TRANSIENT.search(p)]
        if not retry:
            break
        print(f"  repair: retrying {len(retry)} source(s) in {wait}s")
        time.sleep(wait)
        got = fetch([s for s, _ in retry])
        for s, p in retry:
            r = got[s["url"]]
            new_problem = health(s, r[0], r[1], r[3])
            if not new_problem:
                fixed[key(s)] = (r, f"worked again on retry (was: {p})", False)
                todo.remove((s, p))
            else:
                todo[todo.index((s, p))] = (s, new_problem)

    for s, p in todo:
        k = key(s)
        old = (prev_results.get(k) or {}).get("data") or {}
        old_url = s["url"]
        note = None

        # 2. same page, reworded: relax the expected words
        if not TRANSIENT.search(p) and robots_allows(old_url):
            r = fetch([s])[old_url]
            exp = relaxed_ok(s, r, old)
            if exp is not None:
                note = f"page reworded: expected words {s.get('expect')} → {exp}"
                s["expect"] = exp
                fixed[k] = (r, note, True)

        # 3. page moved: find it again on the same site
        if not note and not TRANSIENT.search(p) and "blocks automated visits" not in p and robots_allows(old_url):
            for u in candidates(s):
                trial = {**s, "url": u}
                r = fetch([trial])[u]
                same_content = similarity(old, r[1]) >= 0.3
                if not health(trial, r[0], r[1], r[3]) and (s.get("expect") or same_content):
                    note = f"page moved: {old_url} → {u}"
                elif (exp := relaxed_ok(trial, r, old)) is not None:
                    note = f"page moved and reworded: {old_url} → {u}"
                    trial["expect"] = exp
                if note:
                    s.update(url=u, expect=trial.get("expect", s.get("expect")))
                    fixed[k] = (r, note, True)
                    break

        # 4. switch to a fallback source (e.g. Bank.nl)
        if not note:
            for i, fb in enumerate(s.get("fallbacks", [])):
                trial = {**s, **fb}
                if not robots_allows(trial["url"]):
                    continue
                r = fetch([trial])[trial["url"]]
                if not health(trial, r[0], r[1], r[3]):
                    current = {f: s[f] for f in ("url", "expect", "via") if f in s}
                    rest = [x for j, x in enumerate(s["fallbacks"]) if j != i] + [current]
                    s.update({**fb, "fallbacks": rest})
                    if "via" not in fb:
                        s.pop("via", None)
                    note = f"switched to fallback {trial['url']} (was {old_url}: {p})"
                    fixed[k] = (r, note, True)
                    break

        if note:
            s.setdefault("auto_fixed", []).append({"on": today, "how": note})
            s["auto_fixed"] = s["auto_fixed"][-5:]
            print(f"  repair: {k}: {note}")
        else:
            print(f"  repair: {k}: could not fix ({p})")
    return fixed
