"""Competitor ads from Google's Ads Transparency Center (public, robots.txt allows it).

For each company: one visit to its ad library page (ads shown in the Netherlands in the last 30 days, text format,
i.e. Google search ads). Google stores ads as pictures, so each ad card is screenshotted and read with OCR
(Tesseract, Dutch + English). The headline is read from the blue text only, so it can be told apart from the
description.

Meta's and LinkedIn's ad libraries disallow automated visits in robots.txt, so they are linked, not collected.

Test on its own:  .venv/bin/python tracker/ads.py bunq.com
"""
import io
import re
import sys

MAX_CARDS = 40   # ads read per company per run (newest first)
KEEP = 20        # business-related ads kept after filtering
BUSINESS_RE = re.compile(r"zakelijk|business|ondernem|zzp|freelanc|\bbv\b|b\.v\.|bedrijf|kvk|boekhoud|factur|btw|"
                         r"administratie|startup|starter|eenmanszaak|entrepreneur|company|invoice", re.I)

# Ads in other languages (the library also lists ads shown elsewhere in Europe): not aimed at Dutch entrepreneurs
OTHER_LANG_RE = re.compile(
    r"\b(konto|karta|biznesow\w*|przelew\w*|firmow\w*|pieni\w*|wystaw\w*|faktury|dla|"       # Polish
    r"conta|empresa\w*|cuenta|transferencias|env[ií]a|pagos|convertidor|divisas|tipos de cambio|tiempo real|"  # Spanish/Portuguese
    r"aziend\w*|fatture|gratuit[oa]|apri|"                                                         # Italian
    r"facturi|creeaz\w*|emite|pentru|firma|"                                                       # Romanian
    r"podnikatel\w*|banka|ote[vw]\w*|u[cč]et|"                                                     # Czech
    r"v[aá]llalati|banksz[aá]ml\w*|[uü]zleti|"                                                     # Hungarian
    r"er[oö]ffne|w[aä]hrung\w*|fremd\w+|gesch[aä]ft\w*|firmen\w*|"                                  # German
    r"compte|ouvrez|paiement|entreprise|carte|définition|montant|d[ée]passement|[ée]lectronique|"  # French
    r"auto-entrepreneur|plafond|checking account|z[lł]|r\$)",
    re.I)
# Letters Dutch and English never use: a sure sign of another language
OTHER_LETTERS_RE = re.compile(r"[ñãõçłńśźżőűășțčřžůěßåøœ]", re.I)


def is_foreign(text):
    """True if an ad is in a language other than Dutch or English (not aimed at Dutch entrepreneurs)."""
    return bool(OTHER_LANG_RE.search(text) or OTHER_LETTERS_RE.search(text))


def drop_foreign(snapshot, history):
    """Remove foreign-language ads from stored data, including "New ad" changes in the run history."""
    for r in snapshot.get("results", {}).values():
        d = r.get("data") or {}
        if r.get("signal") == "ads" and d.get("ads"):
            d["ads"] = [a for a in d["ads"] if not is_foreign(a.get("headline", "") + " " + a.get("text", ""))]
    for h in history:
        h["changes"][:] = [c for c in h["changes"] if not (c.get("type") == "ad" and is_foreign(c.get("text", "")))]


def library_url(domain):
    return f"https://adstransparency.google.com/?region=NL&domain={domain}&preset-date=Last+30+days&format=TEXT"


def _words(im):
    """OCR words with confidence and box: [(text, conf, x, y, w, h)]. Tesseract via pytesseract (tesserocr if installed)."""
    try:
        import tesserocr
        out = []
        with tesserocr.PyTessBaseAPI(lang="nld+eng", **({"path": TESSDATA} if TESSDATA else {})) as api:
            api.SetImage(im)
            api.Recognize()
            for r in tesserocr.iterate_level(api.GetIterator(), tesserocr.RIL.WORD):
                t, box = r.GetUTF8Text(tesserocr.RIL.WORD), r.BoundingBox(tesserocr.RIL.WORD)
                if t and box:
                    out.append((t, r.Confidence(tesserocr.RIL.WORD), box[0], box[1], box[2] - box[0], box[3] - box[1]))
        return out
    except ImportError:
        import pytesseract
        d = pytesseract.image_to_data(im, lang="nld+eng", output_type=pytesseract.Output.DICT)
        return [(d["text"][i], float(d["conf"][i]), d["left"][i], d["top"][i], d["width"][i], d["height"][i])
                for i in range(len(d["text"])) if d["text"][i].strip()]


BLUE_MIN = 0.2  # share of blue pixels in a line for it to count as headline text
TESSDATA = None  # local testing only: folder with nld/eng traineddata for tesserocr


def _colour(px, x, y, w, h):
    """Share of blue pixels and of light pixels in a box."""
    blue = light = n = 0
    for i in range(x, x + w):
        for j in range(y, y + h):
            r, g, b = px[i, j]
            n += 1
            if b > 140 and b - r > 50 and b - g > 20:
                blue += 1
            elif r > 200 and g > 200 and b > 200:
                light += 1
    return blue / max(n, 1), light / max(n, 1)


def _lines(words):
    """Group words into lines by vertical position, top to bottom."""
    lines = []
    for wd in sorted(words, key=lambda w: (w[3], w[2])):
        mid = wd[3] + wd[5] / 2
        for ln in lines:
            if abs(ln["mid"] - mid) < max(ln["h"], wd[5]) * 0.6:
                ln["words"].append(wd)
                break
        else:
            lines.append({"mid": mid, "h": wd[5], "words": [wd]})
    for ln in lines:
        ln["words"].sort(key=lambda w: w[2])
        ln["text"] = " ".join(w[0] for w in ln["words"])
        hs = sorted(w[5] for w in ln["words"] if re.search(r"[A-Za-zÀ-ÿ0-9]", w[0]))
        ln["h"] = hs[len(hs) // 2] if hs else 0
        x0, y0 = min(w[2] for w in ln["words"]), min(w[3] for w in ln["words"])
        x1, y1 = max(w[2] + w[4] for w in ln["words"]), max(w[3] + w[5] for w in ln["words"])
        ln["box"] = (x0, y0, x1 - x0, y1 - y0)
    return lines


def read_card(img):
    """OCR one ad card. Returns the headline (large blue text) and the ad's text (sure words only, no web address)."""
    from PIL import Image

    im = Image.open(io.BytesIO(img)).convert("RGB")
    im = im.resize((im.width * 2, im.height * 2))
    px = im.load()
    words = [w for w in _words(im) if (w[1] >= 70 and re.search(r"[A-Za-zÀ-ÿ0-9€%]", w[0])) or w[0] in ("-", "|", "–")]
    lines = _lines(words)
    for ln in lines:  # blue text on a light background = search-ad headline (white text on a blue button is not)
        blue, light = _colour(px, *ln["box"])
        ln["blue"] = blue > BLUE_MIN and light > 0.4
    blue = [ln for ln in lines if ln["blue"]]
    head = []
    if blue:
        big = max(ln["h"] for ln in blue)
        for ln in lines:  # first run of large blue lines = headline (sitelinks are smaller)
            if ln["blue"] and ln["h"] >= big * 0.75:
                head.append(ln["text"])
            elif head:
                break
    lines = [ln for ln in lines if sum(c.isalpha() for c in ln["text"]) >= len(ln["text"]) * 0.5]
    for i, ln in enumerate(lines[:4]):  # drop advertiser name and web address above the ad
        if re.search(r"www\.|https?:|\.(nl|com|co|eu)\b", ln["text"]):
            lines = lines[i + 1:]
            break
    text = _tidy(re.sub(r"^.{0,4}\bSponsored\b", "", " ".join(ln["text"] for ln in lines)))
    headline = _tidy(" ".join(head))
    if not headline:  # banner/video ad: use its first full sentence, if there is a clean one
        m = re.match(r"([^.!?]{12,80}[.!?])\s", text + " ")
        headline = _tidy(m.group(1).rstrip(".")) if m else ""
    return {"headline": headline, "text": text, "search": bool(head)}


# Logos and brand names OCR tends to misread
FIXES = {r"\bbung\b": "bunq", r"\bKrab\b": "Knab", r"\bGobutcn\b": "GoDutch", r"\bGeverifieerd\b": ""}


def _tidy(t):
    for a, b in FIXES.items():
        t = re.sub(a, b, t)
    return re.sub(r"\s+", " ", t).strip(" -|‘’'\"…")


def fetch_ads(sources):
    """{url: (data, error)} for each ads source. data = {"total", "ads": [{"id","url","headline","text"}], "read"}."""
    from playwright.sync_api import sync_playwright

    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(locale="nl-NL", viewport={"width": 1280, "height": 2400})
        for s in sources:
            page = ctx.new_page()
            try:
                page.goto(s["url"], wait_until="domcontentloaded", timeout=45000)
                page.wait_for_timeout(7000)
                body = page.inner_text("body")
                m = re.search(r"(~?[\d.,]+\s?K?)\s+advertentie", body)
                total = m.group(1).strip() if m else ("0" if re.search(r"Geen advertenties|No ads", body) else "?")
                more = page.get_by_text(re.compile(r"See all ads|Alle advertenties bekijken", re.I))
                if more.count():
                    more.first.click()
                    page.wait_for_timeout(5000)
                cards = page.query_selector_all("creative-preview")[:MAX_CARDS]
                ads = []
                for c in cards:
                    shot = c.query_selector("html-renderer") or c
                    try:
                        c.scroll_into_view_if_needed(timeout=3000)
                        page.wait_for_timeout(150)
                        img = shot.screenshot(timeout=5000)
                    except Exception:
                        continue
                    try:
                        ad = read_card(img)
                    except Exception:  # one unreadable card shouldn't lose the company's other ads
                        continue
                    link = c.evaluate("e => e.querySelector('a') ? e.querySelector('a').href : ''")
                    ad["id"] = (re.search(r"creative/(CR\d+)", link) or [None, ""])[1]
                    ad["url"] = link.split("?")[0] + "?region=NL" if link else s["url"]
                    if ad["headline"] or ad["text"]:
                        ads.append(ad)
                business = [a for a in ads if BUSINESS_RE.search(a["headline"] + " " + a["text"])
                            and not is_foreign(a["headline"] + " " + a["text"])]
                out[s["url"]] = ({"total": total, "read": len(ads), "business": len(business), "ads": business[:KEEP]}, None)
            except Exception as e:
                out[s["url"]] = (None, str(e).splitlines()[0][:200])
            finally:
                page.close()
        browser.close()
    return out


def health(data):
    if data is None:
        return "could not load the ad library"
    if data["total"] == "?":
        return "ad count not found (Ads Transparency page changed)"
    if data["total"] != "0" and data["read"] == 0:
        return "ads listed but none could be read (OCR or page layout changed)"
    return None


if __name__ == "__main__":
    import json
    dom = sys.argv[1] if len(sys.argv) > 1 else "knab.nl"
    url = library_url(dom)
    print(json.dumps(fetch_ads([{"url": url}])[url], ensure_ascii=False, indent=1))
