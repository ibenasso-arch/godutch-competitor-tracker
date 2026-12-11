"""Renders the Part 2 tabs of the dashboard, each with the dashboard's sidebar:
    docs/part2/index.html             overview, one card per idea (text in docs/part2/overview.json)
    docs/part2/website/index.html     the website plan (text in docs/part2/website/plan.md)
    docs/part2/email-flow/index.html  the email flow plan (text in docs/part2/email-flow/plan.md)
    docs/part2/ads-test/index.html    the switcher ads experiment (text in docs/part2/ads-test/plan.md)
    docs/part2/switcher-ads/index.html  the switcher ads (docs/part2/ads/, a page of its own) shown inside the dashboard

The text is drawn in the browser, like the ads page: edit overview.json or a plan.md (on GitHub or locally) and the
page changes after the next GitHub Pages deploy, with no tracker run. plan.md is plain Markdown: # title, ## section
(one card each), ### subheading, paragraphs, - and 1. lists, > quote, | tables |, **bold**, *italic*, `code`, [links](url),
a ```chart block (JSON) for a bar chart, and a dropdown: a line <details>, a line <summary>Title</summary>, a blank
line, any Markdown, then a line </details> (GitHub shows the same dropdown).
This script only draws the pages around that text (sidebar, top bar). Rebuild them with:
    python tracker/part2_page.py
The scheduled tracker run (track.py) also rebuilds them every time.
"""
import json
from pathlib import Path

from dashboard import CSS, GITHUB, JS, _ICON_PATHS, icon, part1_nav, part2_nav

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DOC_PAGES = ["part2/website/", "part2/email-flow/", "part2/ads-test/"]  # each folder holds plan.md

OVERVIEW_CSS = """
.p2lead{font-size:14px;line-height:1.5;color:var(--ink);max-width:860px;margin:0 0 18px}
.p2grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;align-items:stretch}
a.p2c{display:flex;flex-direction:column;gap:9px;color:var(--ink);padding:16px 18px;transition:border-color .15s,box-shadow .15s,transform .15s}
a.p2c:hover{text-decoration:none;border-color:#D6D3CC;box-shadow:0 8px 22px rgba(0,0,0,.06);transform:translateY(-2px)}
.p2c .ch1{display:flex;align-items:center;justify-content:space-between;gap:10px}
.p2c .chan{display:flex;align-items:center;gap:8px;font-size:12.5px;font-weight:600;color:var(--muted)}
.p2c .chan .ic{width:26px;height:26px;border-radius:8px;background:#F1F0ED;color:var(--muted);display:flex;align-items:center;justify-content:center}
.p2c h2{font-size:17px;line-height:1.25;letter-spacing:-.01em;margin:0;font-weight:700}
.p2c .idea{margin:0;font-size:13px;line-height:1.5}
.p2c ul{margin:0;padding-left:18px;font-size:12.5px;line-height:1.5}.p2c li{margin:2px 0}
.p2c .aud{font-size:12px;color:var(--muted);line-height:1.45}.p2c .aud b{color:var(--ink);font-weight:600}
.p2c .go{margin-top:auto;padding-top:10px;border-top:1px solid var(--line);font-size:13px;font-weight:600}
@media(max-width:1100px){.p2grid{grid-template-columns:1fr}}
"""

DOC_CSS = """
.dmeta{font-size:13px;margin:0 0 14px}
.dsec{margin-top:14px}.dsec:first-child{margin-top:0}
.dsec h2{font-size:18px;margin:0 0 10px;font-weight:700;letter-spacing:-.01em}
.dsec h3{font-size:15px;margin:20px 0 6px;font-weight:700}
.dsec p,.dsec li{font-size:14px;line-height:1.6}.dsec p{margin:0 0 10px;max-width:860px}
.dsec ul,.dsec ol{margin:4px 0 12px;padding-left:22px;max-width:860px}.dsec li{margin:4px 0}
.dsec blockquote{margin:10px 0 12px;padding:14px 18px;background:#F8F7F4;border:1px solid var(--line);border-radius:12px;max-width:860px}
.dsec blockquote p:last-child,.dsec blockquote ul:last-child{margin-bottom:0}
.dsec table{margin:8px 0 12px}.dsec td{font-size:13px;line-height:1.5}
.dsec code{background:#F1F0ED;padding:1px 5px;border-radius:5px;font-size:12.5px}
.derr{border-color:var(--red);color:var(--red)}
.dchart{margin:6px 0 14px;max-width:760px}
.dchart .ct{font-size:13px;font-weight:600;margin-bottom:8px}
.dchart .bars{position:relative}
.dchart .br{display:grid;grid-template-columns:130px 1fr;gap:10px;align-items:center;height:28px;font-size:13px;color:var(--muted)}
.dchart .br.hl{color:var(--ink);font-weight:700}
.dchart .bn{text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dchart .bv{color:var(--ink);margin-left:6px;padding:0 3px;white-space:nowrap;background:#fff;position:relative;z-index:1}
.dchart .bt{height:18px;border-left:1px solid #C9C6BE;display:flex;align-items:center}
.dchart .bt i{display:block;height:100%;flex-shrink:0;background:#BDBBB4;border-radius:0 4px 4px 0}
.dchart .br.hl .bt i{background:var(--blue)}
.dchart .br:hover .bt i{filter:brightness(.9)}
.dchart .avg{position:absolute;top:0;bottom:-6px;left:140px;right:0;pointer-events:none}
.dchart .avg i{position:absolute;top:0;bottom:0;border-left:1.5px dashed var(--muted)}
.dchart .avgl{margin:10px 0 0 140px;font-size:12px;color:var(--muted)}
.dchart .cap{margin:6px 0 0 140px;font-size:11.5px;color:var(--muted)}
.dsec details.dmore{margin:6px 0 12px;border:1px solid var(--line);border-radius:12px;background:#F8F7F4;max-width:860px}
.dsec details.dmore>summary{cursor:pointer;list-style:none;padding:11px 16px;font-size:14px;font-weight:600;color:var(--blue);display:flex;align-items:center;gap:10px}
.dsec details.dmore>summary::-webkit-details-marker{display:none}
.dsec details.dmore>summary::before{content:"";width:6px;height:6px;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(-45deg);transition:transform .15s;flex-shrink:0}
.dsec details.dmore[open]>summary::before{transform:rotate(45deg)}
.dsec details.dmore[open]>summary{border-bottom:1px solid var(--line)}
.dsec .dmb{padding:14px 16px 4px;background:#fff;border-radius:0 0 12px 12px}
.dsec .dmb h3:first-child{margin-top:0}
"""

COMMON_JS = """
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const both = (en, nl) => `<span class="en">${esc(en)}</span><span class="nl">${esc(nl || en)}</span>`;
const loadText = u => fetch(u, {cache: "no-store"}).then(r => { if (!r.ok) throw new Error(`${u}: HTTP ${r.status}`); return r.text(); });
"""

OVERVIEW_JS = """
const ICONS = %s;
const svg = (n, s) => ICONS[n] ? `<svg class='svgi' width='${s}' height='${s}' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'>${ICONS[n]}</svg>` : "";
function card(c) {
  const find = [c.channel, c.title, c.idea, c.audience, ...(c.points || [])].join(" ").toLowerCase();
  return `<a class="card p2c" href="${esc(c.link)}"${c.new_tab ? ' target="_blank" rel="noopener"' : ""} data-s="${esc(find)}">
<div class="ch1"><span class="chan"><span class="ic">${svg(c.icon, 15)}</span>${esc(c.channel)}</span><span class="chip ${esc(c.status_tone || "grey")}">${esc(c.status)}</span></div>
<h2>${esc(c.title)}</h2>
<p class="idea">${esc(c.idea)}</p>
${(c.points || []).length ? `<ul>${c.points.map(p => `<li>${esc(p)}</li>`).join("")}</ul>` : ""}
${c.audience ? `<div class="aud"><b>For:</b> ${esc(c.audience)}</div>` : ""}
<div class="go">${esc(c.link_label || "Open")} →</div></a>`;
}
loadText("overview.json").then(JSON.parse).then(d => {
    if (d.heading) { document.getElementById("ptitle").innerHTML = both(d.heading, d.heading_nl); document.title = d.heading + " · GoDutch competitor tracker"; }
    if (d.lead) document.getElementById("plead").innerHTML = both(d.lead, d.lead_nl);
    document.getElementById("cards").innerHTML = (d.cards || []).map(card).join("");
  })
  .catch(e => { document.getElementById("cards").innerHTML = `<div class="card derr"><b>The cards didn't load.</b> ${esc(e.message)}. Check that docs/part2/overview.json exists and is valid JSON.</div>`; });
"""

DOC_JS = """
function inline(s) {
  const codes = [];
  s = s.replace(/`([^`]+)`/g, (_, c) => { codes.push(c); return "\\u0000" + (codes.length - 1) + "\\u0000"; });
  s = esc(s);
  s = s.replace(/\\[([^\\]]+)\\]\\(([^)\\s]+)\\)/g, (all, t, u) => /^(https?:\\/\\/|\\.\\.?\\/|#)/.test(u)
    ? `<a href="${u}"${/^https?:/.test(u) ? ' target="_blank" rel="noopener"' : ""}>${t}</a>` : all);
  s = s.replace(/\\*\\*(.+?)\\*\\*/g, "<b>$1</b>");
  s = s.replace(/(^|[^*\\w])\\*([^*\\s][^*]*?)\\*(?![*\\w])/g, "$1<i>$2</i>");
  return s.replace(/\\u0000(\\d+)\\u0000/g, (_, i) => `<code>${esc(codes[+i])}</code>`);
}
function table(rows) {
  const cells = r => r.trim().replace(/^\\||\\|$/g, "").split("|").map(c => c.trim());
  const sep = rows.length > 1 && /^[\\s|:-]+$/.test(rows[1]) ? cells(rows[1]) : [];
  const al = sep.map(c => /^:-+:$/.test(c) ? "center" : /^-+:$/.test(c) ? "right" : "");
  const st = j => al[j] ? ` style="text-align:${al[j]}"` : "";
  const body = rows.filter((r, i) => !(i === 1 && sep.length));
  const [head, ...rest] = body;
  return `<table><thead><tr>${cells(head).map((c, j) => `<th${st(j)}>${inline(c)}</th>`).join("")}</tr></thead><tbody>${
    rest.map(r => `<tr>${cells(r).map((c, j) => `<td${st(j)}>${inline(c)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
}
function chart(src) {
  const c = JSON.parse(src), rows = c.rows || [], max = c.max || 100;
  const others = rows.filter(r => r[0] !== c.highlight), avg = others.length ? others.reduce((s, r) => s + r[1], 0) / others.length : null;
  const unit = c.unit == null ? "%" : c.unit;
  return `<figure class="dchart" role="img" aria-label="${esc(c.title)}"><div class="ct">${esc(c.title)}</div><div class="bars">${
    rows.map(r => `<div class="br${r[0] === c.highlight ? " hl" : ""}" title="${esc(r[0])}: ${r[1]}${esc(unit)}"><span class="bn">${esc(r[0])}</span><span class="bt"><i style="width:${Math.max(0, Math.min(100, r[1] / max * 100))}%"></i><span class="bv">${r[1]}${esc(unit)}</span></span></div>`).join("")}${
    avg != null && c.average_label ? `<div class="avg"><i style="left:${avg / max * 100}%"></i></div>` : ""}</div>${
    avg != null && c.average_label ? `<div class="avgl">┆ ${esc(c.average_label)} ${Math.round(avg)}${esc(unit)}</div>` : ""}${
    c.caption ? `<div class="cap">${esc(c.caption)}</div>` : ""}</figure>`;
}
function blocks(lines) {
  let out = "", i = 0;
  const starts = /^(#|>|\\||[-*]\\s|\\d+\\.\\s|```|<\\/?details|<summary)/i;
  while (i < lines.length) {
    const l = lines[i];
    let m;
    if (!l.trim()) { i++; continue; }
    if (/^<details>/i.test(l.trim())) {
      // A dropdown: <details>, <summary>Title</summary>, Markdown, </details>. Nested dropdowns are allowed.
      const buf = [], rest = l.trim().slice(9).trim();
      let depth = 1, sum = "More";
      if (rest) buf.push(rest);
      i++;
      while (i < lines.length) {
        const t = lines[i].trim();
        if (/^<details>/i.test(t)) depth++;
        else if (/^<\\/details>/i.test(t) && --depth === 0) break;
        buf.push(lines[i++]);
      }
      i++;
      const si = buf.findIndex(x => /^<summary>/i.test(x.trim()));
      if (si > -1) { sum = buf[si].trim().replace(/^<summary>/i, "").replace(/<\\/summary>$/i, ""); buf.splice(si, 1); }
      out += `<details class="dmore"><summary>${inline(sum)}</summary><div class="dmb">${blocks(buf)}</div></details>`;
      continue;
    }
    if (l.startsWith("```")) {
      const lang = l.slice(3).trim(), buf = []; i++;
      while (i < lines.length && !lines[i].startsWith("```")) buf.push(lines[i++]);
      i++;
      try { out += lang === "chart" ? chart(buf.join("\\n")) : `<pre>${esc(buf.join("\\n"))}</pre>`; }
      catch (e) { out += `<p class="derr">This chart didn't draw: ${esc(e.message)}</p>`; }
      continue;
    }
    if ((m = l.match(/^#{3,6}\\s+(.*)/))) { out += `<h3>${inline(m[1])}</h3>`; i++; continue; }
    if (l.startsWith(">")) { const buf = []; while (i < lines.length && lines[i].startsWith(">")) buf.push(lines[i++].replace(/^>\\s?/, "")); out += `<blockquote>${blocks(buf)}</blockquote>`; continue; }
    if (l.startsWith("|")) { const buf = []; while (i < lines.length && lines[i].startsWith("|")) buf.push(lines[i++]); out += table(buf); continue; }
    if (/^[-*]\\s/.test(l)) { const buf = []; while (i < lines.length && /^[-*]\\s/.test(lines[i])) buf.push(lines[i++].replace(/^[-*]\\s+/, "")); out += `<ul>${buf.map(x => `<li>${inline(x)}</li>`).join("")}</ul>`; continue; }
    if (/^\\d+\\.\\s/.test(l)) { const buf = []; while (i < lines.length && /^\\d+\\.\\s/.test(lines[i])) buf.push(lines[i++].replace(/^\\d+\\.\\s+/, "")); out += `<ol>${buf.map(x => `<li>${inline(x)}</li>`).join("")}</ol>`; continue; }
    const buf = [l]; i++;
    while (i < lines.length && lines[i].trim() && !starts.test(lines[i])) buf.push(lines[i++]);
    out += `<p>${inline(buf.join(" "))}</p>`;
  }
  return out;
}
function section(title, lines) {
  const text = ((title || "") + " " + lines.join(" ")).toLowerCase();
  return `<section class="card dsec" data-s="${esc(text)}">${title ? `<h2>${inline(title)}</h2>` : ""}${blocks(lines)}</section>`;
}
loadText("plan.md").then(md => {
    const lines = md.replace(/\\r/g, "").split("\\n"), parts = [];
    let cur = {title: "", lines: []};
    for (const l of lines) {
      const h1 = l.match(/^#\\s+(.*)/), h2 = l.match(/^##\\s+(.*)/);
      if (h1) { document.getElementById("ptitle").textContent = h1[1]; document.title = h1[1] + " · GoDutch competitor tracker"; }
      else if (h2) { parts.push(cur); cur = {title: h2[1], lines: []}; }
      else cur.lines.push(l);
    }
    parts.push(cur);
    document.getElementById("doc").innerHTML = parts.filter(p => p.title || p.lines.some(l => l.trim())).map(p => section(p.title, p.lines)).join("");
  })
  .catch(e => { document.getElementById("doc").innerHTML = `<div class="card derr"><b>This page didn't load.</b> ${esc(e.message)}. Check that plan.md is in this page's folder.</div>`; });
"""


ADS_CSS = """
.adframe{display:block;width:100%;border:0;min-height:480px;background:transparent}
"""

# Shows docs/part2/ads/ (its own page, with its own code) inside the dashboard: same origin, so the frame is sized to
# its content, its back link is hidden and its colours match the dashboard. ?lang=en is passed on to it.
ADS_JS = """
const fr = document.getElementById("adframe");
if (new URLSearchParams(location.search).get("lang") === "en")
  document.querySelectorAll(".ngrp[data-k='p2'] .nsub a").forEach(a => a.classList.toggle("active", a.getAttribute("href").endsWith("switcher-ads/?lang=en")));
const FRAME_CSS = `:root{--blue:#064EE3;--ink:#2A2924;--muted:#72716C;--line:#ECEAE6;--bg:#F4F3F0}
body{background:transparent}.wrap{max-width:none;padding:22px 0 40px}.crumb{display:none}`;
fr.addEventListener("load", () => {
  let d; try { d = fr.contentDocument; } catch (e) { return; }
  if (!d || !d.body) return;
  const st = d.createElement("style"); st.textContent = FRAME_CSS; d.head.appendChild(st);
  const fit = () => { fr.style.height = Math.ceil(d.body.getBoundingClientRect().height) + "px"; };
  new ResizeObserver(fit).observe(d.body); fit();
  d.addEventListener("click", e => {   // in-page links (#knab ...) scroll the dashboard, since the frame itself doesn't scroll
    const a = e.target.closest && e.target.closest('a[href^="#"]'); if (!a) return;
    const t = d.getElementById(decodeURIComponent(a.getAttribute("href").slice(1))); if (!t) return;
    e.preventDefault();
    window.scrollTo({top: fr.getBoundingClientRect().top + scrollY + t.getBoundingClientRect().top - 12, behavior: "smooth"});
  });
});
fr.src = "../ads/" + location.search;
"""


def L(en, nl):
    return f"<span class='en'>{en}</span><span class='nl'>{nl}</span>"


def page(path, title, foot, body, css, js):
    """One Part 2 page at docs/<path>index.html, with the dashboard's sidebar and top bar."""
    up = "../" * path.count("/")
    nav_html = part1_nav(up, path) + part2_nav(up, path)
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · GoDutch competitor tracker</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Host+Grotesk:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>{CSS}{css}</style></head><body class="l-en"><div class="app" id="top">
<aside class="side">
<div class="brand"><div class="logo">go<small>dutch</small></div><div class="sub">{L('Competitor', 'Concurrentie')}<br>tracker</div></div>
<nav class="nav">{nav_html}</nav>
<div class="foot">{foot}</div>
</aside>
<main class="main">
<div class="top"><label class="search">⌕<input id="q" placeholder="Search competitor, offer, change…"><span class="small">CTRL + F</span></label>
<div class="right"><div class="lang" role="group" aria-label="Language"><button class="b-en" onclick="setLang('en')">EN</button><button class="b-nl" onclick="setLang('nl')">NL</button></div>
<a class="pill" href="{GITHUB}">{L('How it works', 'Hoe het werkt')} ↗</a><div class="avatar">G</div>
<div class="who">{L('Prepared for', 'Gemaakt voor')}<b>GoDutch Growth</b></div></div></div>
{body}
</main></div><script>{JS}{COMMON_JS}{js}</script></body></html>"""


def edit_foot(file, en, nl):
    return (L(f"{en} Edit it and the page updates after the next deploy, about a minute; no tracker run needed.",
              f"{nl} Pas die aan en de pagina is na de volgende deploy bijgewerkt, ongeveer een minuut; er hoeft geen tracker-run te draaien.")
            + f"<br><a href=\"{GITHUB}/edit/main/docs/{file}\">{L('Edit the text', 'Tekst bewerken')} ↗</a>")


def render_overview():
    body = f"""<div class="head"><h1 id="ptitle">{L('Part 2: overview', 'Deel 2: overzicht')}</h1></div>
<p class="p2lead" id="plead"></p>
<div class="p2grid" id="cards"></div>"""
    foot = edit_foot("part2/overview.json", "The card text is in docs/part2/overview.json.", "De tekst van de kaarten staat in docs/part2/overview.json.")
    return page("part2/", "Part 2", foot, body, OVERVIEW_CSS, OVERVIEW_JS % json.dumps(_ICON_PATHS))


def render_doc(path):
    body = f"""<div class="head"><h1 id="ptitle">Part 2</h1></div>
<p class="dmeta"><a href="../">← {L('Part 2 overview', 'Deel 2 overzicht')}</a> · <span class="muted">{L('The plan text is in English.', 'De tekst van het plan is in het Engels.')}</span></p>
<div id="doc"></div>"""
    foot = edit_foot(f"{path}plan.md", f"This page's text is in docs/{path}plan.md.", f"De tekst van deze pagina staat in docs/{path}plan.md.")
    return page(path, "Part 2", foot, body, DOC_CSS, DOC_JS)


def render_ads():
    body = '<iframe id="adframe" class="adframe" title="Competitor switching ads"></iframe>'
    foot = edit_foot("part2/ads/ads.json", "The ads are in docs/part2/ads/ads.json.", "De advertenties staan in docs/part2/ads/ads.json.")
    return page("part2/switcher-ads/", "Switcher ads", foot, body, ADS_CSS, ADS_JS)


def build():
    out = DOCS / "part2" / "index.html"
    out.write_text(render_overview())
    written = [out]
    for path in DOC_PAGES:
        out = DOCS / path / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_doc(path))
        written.append(out)
    out = DOCS / "part2" / "switcher-ads" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_ads())
    written.append(out)
    return written


if __name__ == "__main__":
    for p in build():
        print("wrote", p)
