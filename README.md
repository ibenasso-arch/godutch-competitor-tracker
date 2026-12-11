# GoDutch competitor tracker

A light tracker that checks what Dutch business-account competitors are doing, twice a day, and shows **what changed since the last run** and **which sources broke**.

**Dashboard:** `docs/index.html` (published with GitHub Pages)

## What it tracks and why

| Competitor | Why |
|---|---|
| bunq | Closest Dutch neobank: licensed, free plan, frequent campaigns |
| Knab | Long-time favourite among ZZP'ers; runs sign-up bonuses (e.g. €250 + 6 months free for a BV) |
| Qonto | Most similar product (teams, invoicing, bookkeeping); heavy comparison-page SEO |
| Revolut Business | Named in the case; changes plans and prices often |
| Finom | Most aggressive on promotions (interest + cash bonus, free plan) |
| Rabobank, ING | Incumbents that entrepreneurs default to; Rabo's €0 ZZP account is the price anchor |
| GoDutch | Own baseline, so the differences are visible |

Signals, ranked by how much they move sign-ups. The dashboard sorts changes in this order and folds everything else away.

| # | Signal | Why it matters for sign-ups | How it's tracked |
|---|---|---|---|
| 1 | **Sign-up offers** (bonus, free months, cashback) | They change most often and target the same person at the same moment | Offer lines pulled from pricing pages, homepages and comparison sites |
| 2 | **Entry price / free plan** | The first number people compare | € prices on pricing pages and fee documents |
| 3 | **Onboarding promise** ("open in 5 minutes") | GoDutch's biggest leak is the identity check; competitors' speed promises set the expectation | Phrases like "binnen 5 minuten" or "within 1 working day" |
| 4 | **Comparison-site ranking** | Entrepreneurs read these lists while choosing | Featured spots (and their offers) on Bank.nl's ZZP account comparison |
| 5 | **Complaints** (1–2★ reviews) | Reasons to switch, and material for GoDutch's messaging | Apple's App Store API; bad reviews grouped into themes (customer service, app bugs, login, payments, fees, blocked accounts, sign-up) per company and across the market |
| 6 | **Headline** | Shows the positioning a competitor leads with | First heading on each page |
| – | **Ads** | What competitors pay to say | Google Ads Transparency Center (NL, last 30 days): the newest 40 ads per company are screenshotted and read with OCR (Tesseract); the dashboard summarises what they push and shows the most used headlines. A headline never seen before counts as a change. Meta and LinkedIn are linked only: their robots.txt disallows automated visits |
| – | **AI answers** | Entrepreneurs now ask ChatGPT & co. which bank to pick | Every run asks ChatGPT, Gemini, Perplexity and Claude the same 10 questions (Dutch and English, in `tracker/config.json`) through their APIs with web search on. Records which banks each answer names, in what order, and which websites it cites. GoDutch newly named or dropped for a question counts as a key change. An assistant runs only if its API key is a GitHub secret (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `PERPLEXITY_API_KEY`, `ANTHROPIC_API_KEY`) |
| – | **AI share of voice (Otterly.AI)** | A paid tool's view of the same question, through the consumer AI products | Reads one Otterly.AI brand report through its API (`tracker/otterly.py`): share of voice, % of answers and mentions per bank over the last 7 days, plus the most-cited sites. A move of 2+ points counts as a change. Needs the GitHub secret `OTTERLY_API_KEY` and a GoDutch brand report (country NL) in Otterly; without the key it shows "not set up", with a bad key, no report or no quota it shows as broken |

**Assumption:** this ranking is my judgment. Week-one check: compare it with the "How did you discover GoDutch" answers and ask new sign-ups which accounts they compared and what decided it.

## How it works

1. `tracker/config.json` lists the sources. **To add a competitor, add one block and re-run.**
2. `tracker/track.py` loads each page in a headless browser (Playwright/Chromium) and pulls App Store data from Apple's public API.
3. It saves a snapshot (`docs/data/snapshots/`), compares it with the previous one, and writes the changes to `docs/data/history.json`.
4. **Health check:** a source is marked BROKEN on an HTTP error, an almost-empty page, missing expected words (page moved or redesigned), or a pricing page with no € prices. A source that breaks makes the scheduled run fail, so GitHub emails the owner. The dashboard lists every broken source and when it broke.
5. `tracker/dashboard.py` rebuilds `docs/index.html`, a dashboard in GoDutch's brand: key changes first, then offers, onboarding promises, comparison-site rankings, what competitors' ads say, reviews and source health. Each sidebar item opens as its own page (Dashboard, Recent changes, Offers & onboarding, Comparison sites, Ads, Feature comparison, Complaints, Sources, Data). Recent changes can be filtered by type of change. The **Data** page lists every value the latest run collected, one row per value, exactly as on the source, with a CSV download (`docs/data/data.csv`). A search box filters every table across all pages.
   - **English:** Dutch text is shown in English through a translation cache (`tracker/translations.json`). New sentences are translated with Claude (Anthropic API) when the repository has an `ANTHROPIC_API_KEY` secret; without one, new sentences show in Dutch until translated.
   - **Feature comparison tab** (`docs/features.html`, built by `tracker/features_page.py`): 45 business-account features for GoDutch and the 7 competitors, ordered from most to least important for sign-ups. The top 12 are shown and the rest open with a button. The data is in `tracker/features.json`: researched by hand from each company's public pages on 9 Dec 2026, so the scheduled runs don't update it. To change it, edit the JSON and run `python tracker/features_page.py`, which rebuilds both pages without fetching anything.
     - **Business-type switch** (Eenmanszaak · BV · VOF): prices, sign-up offers and who can sign up differ by legal form at bunq, Knab and Rabobank. Those cells hold one text per type in `features.json`, and a dot marks them on the page.
     - **Year-1 cost row:** for each business type, the cheapest plan with a debit card × 12, minus free months and the cash bonus, with GoDutch's gap to each competitor. The numbers are in the `year1` block of `features.json`. Per-payment fees are left out, and bonuses are counted at face value. These are assumptions to check in week 1.
     - **Summary card per type:** the cheapest competitor, GoDutch's rank, and where that type can't sign up at all.
6. **Automatic repair** (`tracker/repair.py`): before saving, every broken web page or PDF gets repaired where possible, in this order:
   - **Temporary failure** (timeout, server error): tried again twice, about 1 and 3 minutes later.
   - **Reworded page:** still loads and shares prices or promo lines with the last good data, so the expected words are updated.
   - **Moved page:** the new address is found through the site's sitemap and links, staying on the same site and in the same language section, and only on pages robots.txt allows.
   - **Otherwise:** the source switches to a fallback listed in `config.json` (each company's own pages fall back to its Bank.nl page).

   Fixes are written back to `tracker/config.json` (with an `auto_fixed` note) and shown on the dashboard as "Source fixed" changes. It never disguises the tracker or works around bot protection. A source that can't be fixed stays BROKEN and the run fails, so GitHub emails the owner.
7. **Switcher ad facts** (`tracker/ad_facts.py`): every fact behind the switcher ads (`docs/part2/ads/ads.json`) names a tracker source and the text that should be on it. Each run checks them all, with the same rules as the ads page. When a fact newly needs a re-check (the text is gone, its source is broken, or a bonus is still shown after its end date), the run fails, so GitHub emails the owner. Each problem emails once, not every day.
8. `.github/workflows/track.yml` runs all of this every morning at 05:03 San Francisco time (13:03 UTC, 14:03 Amsterdam) and commits the results, including any repaired `config.json`. **Run now** on the dashboard opens GitHub Actions, where "Run workflow" starts a run straight away (you need to be signed in to GitHub with access to the repo). GitHub sometimes starts scheduled runs late.

## Staying within each site's rules
- The tracker identifies itself as a bot and **checks robots.txt before every visit**. If a site refuses automated visits, the tracker doesn't get around it.
- Revolut, Finom, Rabobank and ING block bots on their websites, so they are tracked through sources that allow it (marked "via" on the dashboard):
  - **Revolut:** its official fee PDF (Grow plan, NL branch) on Revolut's own CDN, plus its page on Bank.nl
  - **ING:** its official business fee brochure (PDF) on assets.ing.com, plus its page on Bank.nl
  - **Finom, Rabobank:** their pages on Bank.nl, an independent Dutch comparison site
  - **All four:** their App Store data

## Known limitations (and what I'd do in week one)
- Onderneming.nl started showing a bot check to GitHub's servers after a burst of test runs, so the comparison sources moved to Bank.nl. Runs twice a day keep the load light. If Bank.nl ever shows a bot check, the tracker flags it; it never tries to get past one.
- Comparison-site data can be a few days behind the bank's own site. In week one, check it against the live sites and ask Finom and Rabobank whether they offer a pricing feed or partner access.
- Revolut puts a version number in its fee PDF's file name, so a new version gets a new link. Week one: also track the Bank.nl page (done) and check the PDF link monthly.
- Ads are read from images with OCR, so a character can be off, and banner or video ads without a clear headline are used for the summary only. Meta's Ad Library API (needs a verified Meta developer account) would add Facebook/Instagram ads. Ad headlines rotate often, so without an `ANTHROPIC_API_KEY` secret new ones show untranslated in the English view.
- Change detection is text-based, so a reworded sentence counts as a change. It is good enough for a weekly review, not for automatic decisions.

- AI answers come from the APIs, not the consumer apps (no memory, location or personalisation) and vary between runs: read them as a trend. Paid tools (Peec AI, Profound, Otterly.AI) sample more and could validate the numbers; Otterly.AI is wired in (trial, 7 days, 1,000 API calls).

## Run locally
```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python -m playwright install chromium
.venv/bin/python tracker/track.py
```

Built with Claude Code (Anthropic) as a coding assistant.
