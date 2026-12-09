"""AI share of voice from Otterly.AI (paid tool, 7-day free trial with API access).

Otterly asks ChatGPT, Google AI Overviews, Perplexity, Gemini and others a fixed set of prompts every day, through
the consumer products, and counts which brands come up. This script reads the results of one Otterly "brand report"
through Otterly's API (https://docs.otterly.ai) and stores them with the rest of the tracker's data.

Setup (once):
  1. In app.otterly.ai, create a brand report for GoDutch with the competitors as competitors and country NL.
  2. Create an API key (Settings > API Keys) and save it as the GitHub secret OTTERLY_API_KEY.
No key = "not set up" (not broken). Key set but no report, bad key or quota used up = broken, with the reason.

Optional settings in config.json > otterly: report_id (else the first report that mentions GoDutch), country, days.
Test on its own:  OTTERLY_API_KEY=... python tracker/otterly.py
"""
import json
import os
import urllib.parse
import urllib.request
from datetime import date, timedelta

BASE = "https://data.otterly.ai/v1"
KEY = "OTTERLY_API_KEY"


def _get(path, key, **params):
    url = f"{BASE}{path}" + ("?" + urllib.parse.urlencode(params, doseq=True) if params else "")
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        msg = {401: "API key missing or not valid", 403: "API key has no access to this report or workspace",
               429: "API quota used up for this billing period"}.get(e.code, "")
        raise RuntimeError(f"HTTP {e.code} {msg}: {e.read()[:200].decode(errors='ignore')}".strip()) from None


def pct(x):
    """Otterly's API returns shares as percentages already (15 = 15%; checked on a live run, 9 Dec)."""
    return None if x is None else round(x, 1)


def is_set_up():
    return bool(os.environ.get(KEY))


def pick_report(key, settings):
    if settings.get("report_id"):
        return _get(f"/reports/brand/{settings['report_id']}", key)
    reports = _get("/reports/brand", key).get("items", [])
    if not reports:
        raise RuntimeError("no brand report in Otterly yet: create one for GoDutch (country NL) in app.otterly.ai")
    return next((r for r in reports if "godutch" in (r.get("brand", "") + r.get("brandDomain", "")).lower()), reports[0])


def collect(cfg):
    """Returns (data, error). data = this report's share of voice per brand and most-cited sites over the last N days."""
    key = os.environ[KEY]
    settings = cfg.get("otterly", {})
    try:
        report = pick_report(key, settings)
        country = settings.get("country") or (report.get("countries") or ["nl"])[0]
        end = date.today()
        start = end - timedelta(days=settings.get("days", 7) - 1)
        window = {"startDate": start.isoformat(), "endDate": end.isoformat(), "country": country}
        stats = _get(f"/reports/brand/{report['id']}/stats", key, **window)
        try:  # sources are nice to have: don't mark the whole source broken if only this call fails
            cites = _get(f"/reports/brand/{report['id']}/citations/stats", key, domainLimit=15, **window)
        except RuntimeError:
            cites = {}
    except Exception as e:
        return None, str(e).splitlines()[0][:240]

    brands = (stats.get("competitorBrandsAnalysis") or {}).get("brandMentions") or \
             (stats.get("allBrandsAnalysis") or {}).get("brandMentions") or []
    if not brands:
        return None, ("Otterly has no answers for this period yet (a new report needs about a day to run its prompts)"
                      if not stats.get("totalPrompts") else "Otterly returned no brand numbers")
    rows = sorted(({"brand": b["brand"], "main": bool(b.get("isMainBrand")), "mentions": b.get("mentions", 0),
                    "share_of_voice": pct(b.get("shareOfVoice")), "coverage": pct(b.get("brandCoverage")),
                    "avg_position": b.get("averagePosition"), "visibility": b.get("visibilityScore"),
                    "sentiment": (b.get("sentiment") or {}).get("nss"),
                    "positive": (b.get("sentiment") or {}).get("positive"),
                    "negative": (b.get("sentiment") or {}).get("negative")} for b in brands),
                  key=lambda r: -(r["share_of_voice"] or 0))
    recs = recommendations(key, report["id"], country)
    sites = [{"domain": c["domain"], "citations": c.get("citations", 0), "share": pct(c.get("citationShare")), "main": c.get("main", False)}
             for c in ((cites.get("domainRank") or {}).get("citations") or [])[:15]]
    return {"report": report.get("reportTitle") or report.get("brand"), "report_id": report["id"], "country": country,
            "from": window["startDate"], "to": window["endDate"], "prompts": stats.get("totalPrompts", 0),
            "status": stats.get("status"), "brands": rows, "sites": sites, "recommendations": recs}, None


def recommendations(key, report_id, country, pages=4):
    """Otterly's suggested actions (get mentioned on a cited page, Reddit thread, improve own page, ...), best first.

    The same action often comes once per AI tool; those are merged into one item listing the tools.
    Nice to have: if this call fails, the rest of the data is kept and the error is shown instead."""
    items, cursor = [], None
    try:
        for _ in range(pages):
            r = _get(f"/reports/brand/{report_id}/recommendations", key, country=country, **({"cursor": cursor} if cursor else {}))
            items += r.get("items", [])
            cursor = (r.get("paging") or {}).get("nextCursor")
            if not cursor:
                break
    except RuntimeError as e:
        return {"error": str(e).splitlines()[0][:200], "items": []}
    from collections import Counter  # what Otterly sent, so an empty list can be explained
    raw = {"returned": len(items), "states": dict(Counter(str(it.get("state")) for it in items)),
           "without_text": sum(not it.get("copy") for it in items)}
    merged = {}
    for it in items:
        if it.get("state") in ("archived", "removed") or not it.get("copy"):
            continue
        d, c = it.get("data") or {}, it["copy"]
        k = (it.get("type"), d.get("url") or d.get("promptId") or c.get("headline"))
        m = merged.setdefault(k, {
            "type": it.get("type"), "group": it.get("group"), "score": 0, "engines": [],
            "headline": c.get("headline") or c.get("title"), "title": c.get("title"),
            "reasoning": c.get("reasoning", ""), "suggestions": c.get("suggestions", []),
            "url": d.get("url"), "domain": d.get("domain") or d.get("subreddit"), "citations": d.get("citations"),
            "competitors": d.get("mentionedCompetitors", []),
            "prompts": [p.get("prompt") for p in d.get("prompts", []) if p.get("prompt")] or ([d["prompt"]] if d.get("prompt") else []),
            "status": it.get("status")})
        m["score"] = max(m["score"], it.get("score") or 0)
        eng = it.get("engine") or d.get("service")
        if eng and eng not in m["engines"]:
            m["engines"].append(eng)
    return {"error": None, "raw": raw, "items": sorted(merged.values(), key=lambda m: -m["score"])[:30]}


def share(data):
    """{brand: share of voice %} for the trend line."""
    return {b["brand"]: b["share_of_voice"] for b in (data or {}).get("brands", []) if b["share_of_voice"] is not None}


if __name__ == "__main__":
    from pathlib import Path
    if not is_set_up():
        raise SystemExit(f"Set {KEY} first.")
    data, err = collect(json.loads((Path(__file__).parent / "config.json").read_text()))
    if err:
        raise SystemExit("Broken: " + err)
    print(f"{data['report']} · {data['country']} · {data['from']} to {data['to']} · {data['prompts']} prompts")
    for b in data["brands"]:
        print(f"  {b['brand']:<20} share of voice {b['share_of_voice']}%  coverage {b['coverage']}%  mentions {b['mentions']}")
    print("Top sources:", ", ".join(s["domain"] for s in data["sites"]))
    for r in data["recommendations"]["items"][:10]:
        print(f"  [{r['group']}] {r['headline']} ({', '.join(r['engines'])})")
