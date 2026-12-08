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


def library_url(domain):
    return f"https://adstransparency.google.com/?region=NL&domain={domain}&preset-date=Last+30+days&format=TEXT"


def _ocr(img, blue_only=False):
    import pytesseract
    from PIL import Image

    im = Image.open(io.BytesIO(img)).convert("RGB")
    im = im.resize((im.width * 2, im.height * 2))
    if blue_only:  # keep only the blue headline text: blue clearly above red and green
        px = im.load()
        for x in range(im.width):
            for y in range(im.height):
                r, g, b = px[x, y]
                px[x, y] = (0, 0, 0) if b > 150 and b - r > 60 and b - g > 25 else (255, 255, 255)
    return pytesseract.image_to_string(im, lang="nld+eng", config="--psm 6").strip()


def _clean(text):
    lines = [re.sub(r"\s+", " ", l).strip(" |‘’'\"") for l in text.splitlines()]
    return [l for l in lines if len(l) > 2]


def read_card(img):
    """OCR one ad card. Returns headline and the ad's text (advertiser name and web address removed)."""
    headline = " ".join(_clean(_ocr(img, blue_only=True)))
    lines = _clean(_ocr(img))
    # drop the advertiser line(s) above the web address, and the address itself
    for i, l in enumerate(lines[:4]):
        if re.search(r"www\.|https?:|\.(nl|com|co|eu)\b", l):
            lines = lines[i + 1:]
            break
    return {"headline": headline, "text": " ".join(lines)}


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
                    ad = read_card(img)
                    link = c.evaluate("e => e.querySelector('a') ? e.querySelector('a').href : ''")
                    ad["id"] = (re.search(r"creative/(CR\d+)", link) or [None, ""])[1]
                    ad["url"] = link.split("?")[0] + "?region=NL" if link else s["url"]
                    if ad["headline"] or ad["text"]:
                        ads.append(ad)
                business = [a for a in ads if BUSINESS_RE.search(a["headline"] + " " + a["text"])]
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
