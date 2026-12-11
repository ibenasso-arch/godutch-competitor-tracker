"""Daily check of the switcher ads' facts (docs/part2/ads/ads.json).

The ads page checks every fact in the browser when someone opens it. This runs the same check in every tracker
run, so a fact that stops holding raises an alert without anyone opening the page: track.py writes it to
ALERT.txt, the workflow then fails, and GitHub emails the repo owner.

Same rules as check() and ev() in docs/part2/ads/index.html (keep the two in step):
  - a fact with a "check" names a tracker source ("in") and text that should be in it ("contains");
  - it needs a re-check when that source is broken, when the text is gone (unless the fact has an "ends" date,
    then gone is expected), or when the text is still there after its "ends" date (extended?);
  - a source the tracker doesn't have yet is not an alert (the page shows it amber).
Only facts that newly need a re-check alert, so an open problem emails once, like a broken source.
"""
import json
import re
from pathlib import Path

ADS = Path(__file__).resolve().parent.parent / "docs" / "part2" / "ads" / "ads.json"
PAGE = "https://ibenasso-arch.github.io/godutch-competitor-tracker/part2/ads/?lang=en"


def norm(s):
    return re.sub(r"\s+", " ", str(s).replace(" ", " ")).lower()


def facts():
    """(who, fact) for every fact with a check: GoDutch's shared claims, then each live ad group's evidence."""
    ads = json.loads(ADS.read_text())
    out = [("GoDutch", c) for c in ads["shared"]["claims"]]
    for g in ads["ad_groups"]:
        if not g.get("draft"):
            out += [(g.get("competitor") or g["id"], e) for e in g.get("evidence", [])]
    return [(who, f) for who, f in out if f.get("check")]


def problem(fact, results, day):
    """What's wrong with one fact on this day, or None if it still holds."""
    c = fact["check"]
    r = results.get(c["in"])
    if r is None:
        return None
    if r.get("status") != "OK":
        return "its tracker source is broken"
    seen = norm(c["contains"]) in norm(json.dumps(r.get("data"), ensure_ascii=False, separators=(",", ":")))
    ends = fact.get("ends")
    if seen:
        return f"still on the page after its end date ({ends}): extended?" if ends and day > ends else None
    return None if ends else "no longer on the page"


def problems(snapshot):
    """{(who, fact text, problem): fact} for every fact that needs a re-check in this run."""
    day = snapshot["run_at"][:10] if snapshot.get("run_at") else "0000-00-00"
    out = {}
    for who, f in facts():
        p = problem(f, snapshot.get("results") or {}, day)
        if p:
            out[(who, f["text"], p)] = f
    return out


def check(prev, snapshot):
    """Returns (alert lines for facts that newly need a re-check, one-line summary for the run log)."""
    try:
        n = len(facts())
        now, before = problems(snapshot), problems(prev)
    except (OSError, ValueError, KeyError, TypeError) as e:
        return [f"Switcher ads: couldn't check the facts in docs/part2/ads/ads.json ({e})."], "Switcher ad facts: not checked"
    new = [k for k in now if k not in before]
    lines = [f'Switcher ad fact needs a re-check ({who}): "{text}" Problem: {p}. '
             f'The tracker looked for "{now[(who, text, p)]["check"]["contains"]}" in {now[(who, text, p)]["check"]["in"]}. '
             f"Check the ad group on {PAGE}, then fix ads.json."
             for who, text, p in new]
    return lines, f"Switcher ad facts: {n} checked, {len(now)} need a re-check ({len(new)} new)"
