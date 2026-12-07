"""English translations for the Dutch text the tracker collects.

Translations are cached in tracker/translations.json (original text -> English), so each sentence is
translated once. New sentences are translated with the Claude API when ANTHROPIC_API_KEY is set (GitHub
secret); without a key they are shown in the original language and listed in the run log.
"""
import json
import os
from pathlib import Path

CACHE = Path(__file__).resolve().parent / "translations.json"
MODEL = "claude-opus-5-5"


def load():
    return json.loads(CACHE.read_text()) if CACHE.exists() else {}


def save(cache):
    CACHE.write_text(json.dumps(dict(sorted(cache.items())), ensure_ascii=False, indent=1))


def translate_missing(texts, cache):
    """Translate texts not yet in the cache. Returns the list still untranslated."""
    missing = sorted({t for t in texts if t and t not in cache})
    if not missing:
        return []
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return missing
    import anthropic

    client = anthropic.Anthropic()
    for i in range(0, len(missing), 40):
        batch = missing[i:i + 40]
        prompt = (
            "Translate each string below to natural English for a dashboard about Dutch business bank accounts. "
            "Keep amounts, percentages, brand and product names unchanged. If a string is already English, return it "
            "unchanged. Reply with only a JSON array of strings, same order and length as the input.\n\n"
            + json.dumps(batch, ensure_ascii=False)
        )
        try:
            resp = client.beta.messages.create(
                model=MODEL,
                max_tokens=16000,
                betas=["server-side-fallback-2026-07-01"],
                # sent as raw fields so they work on the pinned SDK version too
                extra_body={"output_config": {"effort": "low"}, "fallbacks": "default"},
                messages=[{"role": "user", "content": prompt}],
            )
            if resp.stop_reason == "refusal":
                continue
            text = next((b.text for b in resp.content if b.type == "text"), "")
            out = json.loads(text[text.find("["): text.rfind("]") + 1])
            if len(out) == len(batch):
                cache.update({src: dst for src, dst in zip(batch, out) if isinstance(dst, str)})
        except Exception as e:  # never let translation break a tracker run
            print(f"  translation skipped: {str(e)[:120]}")
    return [t for t in missing if t not in cache]
