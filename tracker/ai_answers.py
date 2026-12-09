"""Which banks do AI assistants recommend to someone looking for a business account?

Each run asks every configured assistant the same questions (config.json > ai_answers > questions), with web
search on, the way a person would ask ChatGPT, Gemini, Perplexity or Claude. For each answer it records which
banks are named, in what order, and which websites the assistant used as sources.

An assistant is only asked if its API key is set (GitHub secret). Missing key = "not set up", not "broken".
Keys: OPENAI_API_KEY (ChatGPT), GEMINI_API_KEY (Gemini), PERPLEXITY_API_KEY (Perplexity), ANTHROPIC_API_KEY (Claude).

Caveat: the API is not the consumer app (no memory, location or personalisation), and answers vary from run to
run. Read the numbers as a trend over days, not as an exact share.

Test on its own:  python tracker/ai_answers.py "Wat is de beste zakelijke rekening voor een zzp'er?"
"""
import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

TIMEOUT = 180


def _post(url, body, headers):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:  # keep the API's own error message, it says what's wrong
        raise RuntimeError(f"HTTP {e.code}: {e.read()[:300].decode(errors='ignore')}") from None


# ---------- one function per provider: question -> (answer text, [source urls]) ----------

def ask_openai(model, q, key):
    """OpenAI Responses API with the web_search tool (what ChatGPT uses to search)."""
    r = _post("https://api.openai.com/v1/responses",
              {"model": model, "input": q, "tools": [{"type": "web_search"}]},
              {"Authorization": f"Bearer {key}"})
    text, urls = [], []
    for item in r.get("output", []):
        if item.get("type") == "message":
            for c in item.get("content", []):
                text.append(c.get("text", ""))
                urls += [a["url"] for a in c.get("annotations", []) if a.get("url")]
    return "\n".join(text), urls


def ask_gemini(model, q, key):
    """Gemini API with Google Search grounding. Source links are Google redirects; the title holds the site."""
    r = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
              {"contents": [{"parts": [{"text": q}]}], "tools": [{"google_search": {}}]},
              {"x-goog-api-key": key})
    cand = (r.get("candidates") or [{}])[0]
    text = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts", []))
    chunks = (cand.get("groundingMetadata") or {}).get("groundingChunks", [])
    urls = ["https://" + c["web"]["title"] if "." in c.get("web", {}).get("title", "") and " " not in c["web"]["title"]
            else c.get("web", {}).get("uri", "") for c in chunks]
    return text, [u for u in urls if u]


def ask_perplexity(model, q, key):
    """Perplexity Agent API with web search."""
    r = _post("https://api.perplexity.ai/v1/agent",
              {"model": model, "input": q, "tools": [{"type": "web_search"}]},
              {"Authorization": f"Bearer {key}"})
    text, urls = [], []
    for item in r.get("output", []):
        if item.get("type") == "message":
            text += [c.get("text", "") for c in item.get("content", [])]
        elif item.get("type") == "search_results":
            urls += [x["url"] for x in item.get("results", []) if x.get("url")]
    return "\n".join(text), urls


def ask_claude(model, q, key):
    """Claude with the web search tool (official SDK)."""
    import anthropic

    client = anthropic.Anthropic(api_key=key)
    messages = [{"role": "user", "content": q}]
    tools = [{"type": "web_search_20260209", "name": "web_search"}]
    for _ in range(4):  # a long search can pause; send it back so the server continues
        resp = client.messages.create(model=model, max_tokens=4000, messages=messages, tools=tools)
        if resp.stop_reason != "pause_turn":
            break
        messages = [messages[0], {"role": "assistant", "content": resp.content}]
    text, urls = [], []
    for b in resp.content:
        d = b.model_dump() if hasattr(b, "model_dump") else dict(b)
        if d.get("type") == "text":
            text.append(d.get("text") or "")
            urls += [c.get("url") for c in d.get("citations") or [] if c.get("url")]
        elif d.get("type") == "web_search_tool_result" and isinstance(d.get("content"), list):
            urls += [x.get("url") for x in d["content"] if x.get("url")]
    return "".join(text), urls


PROVIDERS = {"openai": ask_openai, "gemini": ask_gemini, "perplexity": ask_perplexity, "anthropic": ask_claude}


# ---------- reading the answers ----------

def domain(url):
    d = urlparse(url).netloc.lower()
    return d[4:] if d.startswith("www.") else d


def brands_named(text, patterns):
    """Banks named in an answer, in the order they first appear."""
    found = []
    for name, rx in patterns.items():
        case = rx.startswith("(?-i)")  # (?-i) = case-sensitive, e.g. ING (not "ing" inside Dutch words)
        m = re.search(rx[5:] if case else rx, text, flags=0 if case else re.I)
        if m:
            found.append((m.start(), name))
    return [n for _, n in sorted(found)]


def configured(cfg):
    """Assistants whose API key is set: [(name, settings)], and the names not set up."""
    a = cfg.get("ai_answers", {}).get("assistants", {})
    on = [(n, s) for n, s in a.items() if os.environ.get(s["key"])]
    return on, [n for n, s in a.items() if not os.environ.get(s["key"])]


def collect(cfg):
    """{assistant: (data, error)} for every assistant with a key. data = {"model", "answers": [...]}."""
    ai = cfg["ai_answers"]
    patterns = ai["brands"]
    assistants, _ = configured(cfg)
    jobs = [(n, s, q) for n, s in assistants for q in ai["questions"]]

    def one(job):
        n, s, q = job
        try:
            text, urls = PROVIDERS[s["provider"]](s["model"], q["q"], os.environ[s["key"]])
            if len(text.strip()) < 80:
                raise RuntimeError(f"empty answer ({len(text.strip())} characters)")
            urls = list(dict.fromkeys(u.split("#")[0] for u in urls))
            return n, {"q": q["q"], "text": text.strip(), "brands": brands_named(text, patterns),
                       "sources": [{"url": u, "domain": domain(u)} for u in urls[:15]]}, None
        except Exception as e:
            return n, {"q": q["q"]}, str(e).splitlines()[0][:240]

    with ThreadPoolExecutor(max_workers=6) as pool:
        done = list(pool.map(one, jobs))
    out = {}
    for n, s in assistants:
        mine = [(a, err) for name, a, err in done if name == n]
        ok = [a for a, err in mine if not err]
        errors = [err for a, err in mine if err]
        if len(ok) < len(mine) / 2:  # most questions failed: the source is broken (bad key, model retired, ...)
            out[n] = (None, errors[0] if errors else "no answers")
        else:
            out[n] = ({"model": s["model"], "answers": ok, "failed": len(errors)}, None)
    return out


if __name__ == "__main__":
    from pathlib import Path
    cfg = json.loads((Path(__file__).parent / "config.json").read_text())
    q = sys.argv[1] if len(sys.argv) > 1 else cfg["ai_answers"]["questions"][0]["q"]
    cfg["ai_answers"]["questions"] = [{"q": q}]
    for name, (data, err) in collect(cfg).items():
        print("=====", name, err or "")
        for a in (data or {}).get("answers", []):
            print("Named:", a["brands"]); print("Sources:", [s["domain"] for s in a["sources"]]); print(a["text"][:600])
    print("Not set up:", configured(cfg)[1])
