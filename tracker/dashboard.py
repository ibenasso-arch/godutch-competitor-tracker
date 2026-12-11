"""Renders docs/index.html: an admin-style dashboard in GoDutch's brand (blue #064EE3, warm off-white, Host Grotesk).

Two views on one page, switched with the EN | NL toggle:
- NL: every piece of collected text is shown exactly as it appears on the source (word for word, untranslated,
  untrimmed); the dashboard's own labels are in Dutch.
- EN: labels in English; collected text from the translation cache (translate.py). Text not yet translated is
  shown in the original and marked.

Order follows what matters most for GoDutch sign-ups: key changes (offers, prices, onboarding promises,
comparison ranking, complaints) first; everything else further down.
"""
import datetime as dt
import html
import re
from collections import OrderedDict
from urllib.parse import quote

import ai_view
import exec_view
import json as _json
from pathlib import Path as _Path
from track import OFFER_RE, ONBOARD_RE

E = html.escape
def trustpilot():
    """Trustpilot scores read by hand (Trustpilot's robots.txt blocks automated visits): tracker/trustpilot.json."""
    f = _Path(__file__).parent / "trustpilot.json"
    return _json.loads(f.read_text()) if f.exists() else {"companies": {}}


GITHUB = "https://github.com/ibenasso-arch/godutch-competitor-tracker"
ORDER = ["offer", "price", "onboarding", "ranking", "ai", "ad", "complaint", "headline"]

TYPE_LABEL = {  # type: (English, Dutch)
    "offer": ("Sign-up offer", "Aanbod"), "price": ("Price", "Prijs"), "onboarding": ("Onboarding", "Openen"),
    "ranking": ("Ranking", "Ranking"), "complaint": ("Complaint", "Klacht"), "headline": ("Headline", "Kop"),
    "promo": ("Copy", "Tekst"), "fact": ("Watched fact", "Gevolgd feit"), "promo_removed": ("Copy removed", "Tekst weg"), "rating": ("App rating", "App-score"),
    "release": ("App release", "App-update"), "review": ("Review", "Review"), "fixed": ("Source fixed", "Bron hersteld"), "ad": ("New ad", "Nieuwe advertentie"), "ai": ("AI share of voice", "AI share of voice"),
}
SIGNAL_LABEL = {
    "pricing": ("pricing", "prijzen"), "support": ("support", "klantenservice"), "homepage": ("homepage", "homepage"), "app_store": ("app store", "app store"),
    "fee_document": ("fee document", "tarievenoverzicht"), "ranking": ("ranking", "ranking"),
    "comparison site": ("comparison site", "vergelijkingssite"), "ads": ("Google ads", "Google-advertenties"), "ai_answers": ("AI answers", "AI-antwoorden"),
    "ai_sov": ("AI share of voice", "AI share of voice"),
}
OFFER_SOURCE = {  # where an offer was found, shown next to it under "Top competitor offers"
    "pricing": ("Source: pricing page", "Bron: prijspagina"), "support": ("Source: contact page", "Bron: contactpagina"), "homepage": ("Source: homepage", "Bron: homepage"),
    "comparison site": ("Source: Bank.nl", "Bron: Bank.nl"),
}
MONTHS_NL =["jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec"]

# Complaint themes for 1–2★ reviews (Dutch + English keywords). A review can match several themes.
THEMES = OrderedDict([
    ("Customer service", r"klantenservice|customer (service|support)|support|service|bereikbaar|reactie|geen antwoord|no answer|"
                         r"no response|chat|helpdesk|contact|bellen|gebeld|telefo"),
    ("App bugs & crashes", r"crash|bug|fout|error|storing|werkt niet|doesn.?t work|not working|loopt vast|traag|slow|glitch|kapot|broken"),
    ("Login & updates", r"inlog|log ?in|wachtwoord|password|update|verificat|face ?id|pincode|uitgelogd|logged out"),
    ("Payments & transfers", r"overboek|overschrijv|transfer|betaling|payment|ideal|tikkie|wero|storten|deposit|incasso|pinnen|withdraw"),
    ("Fees & costs", r"kosten|\bfees?\b|duur|expensive|prijs|price|tarief|abonnement|subscription|charge"),
    ("Account blocked or closed", r"geblokkeerd|blocked|frozen|bevroren|opgezegd|restrict|beperkt|locked|suspended|afgesloten"),
    ("Sign-up & verification", r"aanmeld|registr|sign ?up|onboarding|kyc|identiteit|identity|paspoort|passport|kvk|selfie|goedkeur|approval"),
])
THEMES_NL = {
    "Customer service": "Klantenservice", "App bugs & crashes": "App-fouten en storingen", "Login & updates": "Inloggen en updates",
    "Payments & transfers": "Betalingen en overboekingen", "Fees & costs": "Kosten", "Account blocked or closed": "Rekening geblokkeerd of opgezegd",
    "Sign-up & verification": "Aanmelden en verificatie",
}

# What people actually say within each theme: (pattern, English, Dutch). Used to summarise the main complaint.
# Edit freely: a review counts for every point whose pattern it matches.
SAYING = {
    "Customer service": [
        (r"geen reactie|nergens reactie|no (reaction|response|answer|news)|stopped answering|never provided|ignores|hard to reach|"
         r"niemand te pakken|get in touch|won.?t react|niet .{0,20}gereageerd|geen antwoord|slow|traag|lot of time|\d+ dagen|\d+ days",
         "support doesn't reply, or only after days", "support reageert niet, of pas na dagen"),
        (r"geld|money|saldo|frozen|blocked|geblokkeerd|restricted|vast|kept|holding",
         "their money or account is frozen and nobody explains why", "hun geld of rekening staat vast en niemand legt uit waarom"),
        (r"useless|nutteloos|incompetent|geen raad|sorry for the inconvenience|didn.?t address|forwarding|doorverwezen|schuift|niet ons probleem",
         "support is unhelpful: stock answers, passed between teams", "support helpt niet: standaardantwoorden, doorverwezen tussen teams"),
        (r"chat|whatsapp|bellen|phone|telefo", "the chat closes or goes unanswered and there's no one to call",
         "de chat sluit of blijft onbeantwoord en er is niemand om te bellen"),
    ],
    "App bugs & crashes": [
        (r"storing|outage|kom niet bij|can.?t access|niet inzien|verdwenen|geen betalingen|disappeared",
         "outages lock them out of their account, sometimes for days", "storingen houden ze uit hun rekening, soms dagenlang"),
        (r"niet op de hoogte|wasn.?t informed|zonder aankondiging|kunnen niet aangeven|no news|nergens via",
         "the bank doesn't say what's wrong or how long it will last", "de bank zegt niet wat er mis is of hoe lang het duurt"),
        (r"overboek|overmaken|overgemaakt|betaling|payment|transfer", "transfers fail or are delayed", "overboekingen mislukken of zijn vertraagd"),
        (r"crash|bug|foutmelding|error|loopt vast|sluit .{0,10}af", "the app crashes or has bugs", "de app crasht of zit vol bugs"),
    ],
    "Login & updates": [
        (r"interface|\bui\b|\bux\b|leesba|kleuren|overzicht|lelijk|knoppen|buttons|tekengrootte",
         "the latest update made the app harder to read and use", "de laatste update maakte de app onoverzichtelijker"),
        (r"verplicht|forced|so (damn )?much|alweer|wederom|upon updates|every fortnight",
         "updates are forced and too frequent", "updates zijn verplicht en te vaak"),
        (r"inlog|log ?in|selfie|verificat|face ?id|bevestigen|pincode|laadt niet|nieuwe (tablet|telefoon|iphone)",
         "logging in or verifying fails", "inloggen of verifiëren lukt niet"),
    ],
    "Payments & transfers": [
        (r"ideal|iban kopi|handmatig|incasso|knop", "basic payment features are missing (e.g. iDEAL, copying the IBAN)",
         "basisfuncties voor betalen ontbreken (bijv. iDEAL, IBAN kopiëren)"),
        (r"niet uitgevoerd|vertraagd|delayed|geweigerd|declined|not in my account|holding|blocked",
         "payments are refused, delayed or held", "betalingen worden geweigerd, vertraagd of vastgehouden"),
        (r"storten|deposit|top.?up", "depositing or returning money is awkward", "geld storten of terugstorten is omslachtig"),
    ],
    "Fees & costs": [
        (r"charged|upgraded|without my consent|facturen|abonnement|subscription", "they're charged unexpectedly or moved to a paid plan",
         "ze betalen onverwacht of worden naar een betaald abonnement gezet"),
        (r"duur|expensive|for everything|kosten", "it's expensive: fees on everything", "het is duur: overal kosten voor"),
    ],
    "Account blocked or closed": [
        (r"no reason|zonder (een )?reden|geen reden|without reason|routine", "accounts are blocked without a reason",
         "rekeningen worden zonder reden geblokkeerd"),
        (r"geld|money|kept|terug", "their money is held for weeks or months", "hun geld blijft weken of maanden vastzitten"),
        (r"support|reactie|response|answer|contact", "support can't or won't help unblock it", "support kan of wil het niet oplossen"),
    ],
    "Sign-up & verification": [
        (r"selfie|paspoort|passport|identit|verificat|kyc", "the identity check fails or gets rejected", "de identiteitscontrole mislukt of wordt afgewezen"),
        (r"weken|weeks|dagen|days|month|maand|wacht|wait", "approval takes days or weeks", "goedkeuring duurt dagen of weken"),
        (r"afgewezen|rejected|denied|impossible to open|geen klant|niet aanstaat", "they're refused without a clear reason",
         "ze worden zonder duidelijke reden geweigerd"),
    ],
}

# The dashboard's own wording around a quoted change (the quote itself is always the source text)
CHANGE_PREFIX_NL = [
    (r"^New offer: ", "Nieuw aanbod: "), (r"^Offer removed: ", "Aanbod verwijderd: "),
    (r"^New text: ", "Nieuwe tekst: "), (r"^Removed text: ", "Verwijderde tekst: "),
    (r"^New price on page: ", "Nieuwe prijs op de pagina: "), (r"^Price removed from page: ", "Prijs van de pagina verwijderd: "),
    (r"^New onboarding promise: ", "Nieuwe belofte over openen: "), (r"^Onboarding promise removed: ", "Belofte over openen verwijderd: "),
    (r"^Headline changed: ", "Kop gewijzigd: "), (r"^New (\d)★ review: ", r"Nieuwe \1★-review: "),
    (r"^App rating ", "App-score "), (r"^New app version ", "Nieuwe appversie "),
    (r"^(.+?) now highlighted with: ", r"\1 nu uitgelicht met: "), (r"^(.+?) offer text: ", r"\1 aanbiedingstekst: "),
    (r"not listed", "niet vermeld"), (r"^New ad: ", "Nieuwe advertentie: "), (r"^GoDutch now named for: ", "GoDutch nu genoemd bij: "), (r"^GoDutch no longer named for: ", "GoDutch niet meer genoemd bij: "), (r"^Source is working again$", "Bron werkt weer"),
]

CSS = """
:root{--blue:#064EE3;--blue-soft:#DFE8F7;--blue-50:#F2F6FD;--ink:#2A2924;--muted:#72716C;--line:#ECEAE6;--bg:#F4F3F0;--card:#fff;
--green:#0F8A4F;--green-soft:#E3F5EA;--red:#C0362C;--red-soft:#FDE8E6;--amber:#8A5A00;--amber-soft:#FFF1D6}
*{box-sizing:border-box}body{margin:0;font-family:'Host Grotesk',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:var(--bg);color:var(--ink);font-size:14px}
body.l-en .nl,body.l-nl .en{display:none!important}
a{color:var(--blue);text-decoration:none}a:hover{text-decoration:underline}
.app{display:flex;min-height:100vh}
.side{width:236px;flex-shrink:0;background:#fff;border-right:1px solid var(--line);padding:22px 16px;display:flex;flex-direction:column;position:sticky;top:0;height:100vh;overflow-y:auto}
.brand{display:flex;align-items:center;gap:10px;padding:0 8px 18px;border-bottom:1px solid var(--line);margin-bottom:14px}
.logo{font-weight:800;color:var(--blue);font-size:22px;letter-spacing:-.04em;line-height:.8}
.logo small{display:block;font-size:22px}
.brand .sub{font-size:12px;color:var(--muted);line-height:1.2}
.nav a{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:9px 12px;border-radius:10px;color:var(--ink);margin:2px 0;font-weight:500}
.nav a:hover{background:var(--blue-50);text-decoration:none}.nav a.active{background:var(--blue-soft);color:var(--blue)}
.ngrp .nrow{display:flex;align-items:center;gap:2px}.ngrp .nrow a{flex:1;min-width:0}
.ntog{border:0;background:none;color:#8a8f98;width:30px;height:36px;border-radius:8px;cursor:pointer;display:flex;align-items:center;justify-content:center;flex-shrink:0}
.ntog:hover{background:var(--blue-50);color:var(--ink)}.ntog .svgi{transition:transform .15s}.ngrp.open .ntog .svgi{transform:rotate(180deg)}
.nsub{display:none;margin:0 0 4px 21px;padding-left:8px;border-left:1px solid var(--line)}.ngrp.open .nsub{display:block}
.nav a.sub{padding:7px 10px;font-size:13px;margin:1px 0}
.nav .ico{width:18px;display:flex;align-items:center;justify-content:center;color:#8a8f98}.svgi{display:block;flex-shrink:0}.pill .svgi{display:inline-block;vertical-align:-2px;margin-right:4px}.nav .l{display:flex;gap:10px;align-items:center}
.chip{font-size:11px;font-weight:600;padding:2px 8px;border-radius:99px;background:var(--green-soft);color:var(--green);white-space:nowrap;display:inline-block}
.chip.blue{background:var(--blue-soft);color:var(--blue)}.chip.red{background:var(--red-soft);color:var(--red)}.chip.amber{background:var(--amber-soft);color:var(--amber)}.chip.grey{background:#F1F0ED;color:var(--muted)}
.side .foot{margin-top:auto;padding:12px;border-radius:12px;background:var(--blue-50);font-size:12px;color:var(--muted);line-height:1.5}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--green);margin-right:6px}.dot.red{background:var(--red)}
.main{flex:1;min-width:0;padding:18px 28px 60px}
.top{display:flex;align-items:center;gap:14px;padding-bottom:16px;border-bottom:1px solid var(--line)}
.search{flex:1;max-width:420px;display:flex;align-items:center;gap:8px;background:#fff;border:1px solid var(--line);border-radius:12px;padding:9px 12px;color:var(--muted)}
.search input{border:0;outline:0;flex:1;font:inherit;color:var(--ink);background:transparent}
.top .right{margin-left:auto;display:flex;align-items:center;gap:12px}
.lang{display:inline-flex;background:#fff;border:1px solid var(--line);border-radius:12px;padding:3px}
.lang button{border:0;background:transparent;font:inherit;font-weight:600;font-size:13px;padding:6px 12px;border-radius:9px;color:var(--muted);cursor:pointer}
body.l-en .lang .b-en,body.l-nl .lang .b-nl{background:var(--blue);color:#fff}
.avatar{width:34px;height:34px;border-radius:50%;background:var(--blue);color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700}
.who{font-size:12px;color:var(--muted);line-height:1.25}.who b{display:block;color:var(--ink);font-size:14px}
.head{display:flex;align-items:center;gap:10px;margin:22px 0 6px}.head h1{font-size:30px;margin:0;letter-spacing:-.02em}
.langnote{font-size:12px;color:var(--muted);margin:0 0 16px}
.pill{display:inline-flex;align-items:center;gap:8px;background:#fff;border:1px solid var(--line);border-radius:12px;padding:8px 12px;font-size:13px;color:var(--ink);font-weight:500}
.head .pill:first-of-type{margin-left:auto}
.grid{display:grid;gap:16px}.g-main{grid-template-columns:2fr 1fr}.g-half{grid-template-columns:1.25fr 1fr}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px 20px;min-width:0}
.card h2{font-size:17px;margin:0;font-weight:600}.card .ch{display:flex;align-items:center;justify-content:space-between;margin-bottom:14px;gap:10px}
.muted{color:var(--muted)}.small{font-size:12px}
.kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}.kpi .chip{white-space:normal}.kpi{padding:4px 18px;border-left:1px solid var(--line)}.kpi:first-child{border-left:0;padding-left:0}
.kpi .lab{display:flex;align-items:center;gap:8px;color:var(--muted);font-size:13px}.kpi .ic{width:26px;height:26px;border-radius:8px;display:flex;align-items:center;justify-content:center;background:var(--blue-soft);color:var(--blue);font-size:14px;flex-shrink:0}
.kpi .val{font-size:30px;font-weight:600;margin:12px 0 8px;letter-spacing:-.02em}
.bar{height:8px;border-radius:99px;background:#EEF1F7;overflow:hidden;margin:6px 0 14px}.bar i{display:block;height:100%;background:var(--blue);border-radius:99px}
.row{display:flex;justify-content:space-between;font-size:13px;gap:8px}.row b{color:var(--blue);white-space:nowrap}
.chart{display:flex;align-items:flex-end;gap:10px;height:190px;padding:6px 0 0;border-bottom:1px solid var(--line)}
.chart .col{flex:1;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;height:100%}
.chart .col i{display:block;width:100%;max-width:34px}.chart .k{background:var(--blue)}.chart .o{background:#9DB8F2;border-radius:6px 6px 0 0}
.chart .col.empty i{background:#EEF1F7;height:3px}
.xl{display:flex;gap:10px}.xl span.x{flex:1;text-align:center;font-size:11px;color:var(--muted);padding-top:6px}
.legend{display:flex;gap:14px;font-size:12px;color:var(--muted)}.legend i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-left:6px;vertical-align:middle}
.offer{display:flex;gap:12px;align-items:flex-start;padding:12px 0;border-top:1px solid var(--line)}.offer:first-of-type{border-top:0}
.mono{width:36px;height:36px;border-radius:10px;background:var(--blue-50);color:var(--blue);display:flex;align-items:center;justify-content:center;font-weight:700;flex-shrink:0}
.offer .src{white-space:nowrap;padding-top:2px}.offer .t{flex:1;min-width:0}.offer .t b{display:block}.offer .t .q{font-size:12.5px;color:var(--muted)}
table{width:100%;border-collapse:collapse;font-size:13px}th{text-align:left;font-weight:600;color:var(--ink);background:#F8F7F4;padding:10px 12px}
th:first-child{border-radius:10px 0 0 10px}th:last-child{border-radius:0 10px 10px 0}td{padding:11px 12px;border-bottom:1px solid var(--line);vertical-align:top}
tr:last-child td{border-bottom:0}tr.us td{background:var(--blue-50)}tr.us td:first-child{font-weight:700;color:var(--blue)}
.section{margin-top:16px}.btn{display:inline-block;border:1px solid var(--line);border-radius:10px;padding:7px 12px;font-size:13px;color:var(--ink);background:#fff;font-weight:500}
ul.clean{margin:0;padding-left:16px}ul.clean li{margin:2px 0}
.note{font-size:12px;color:var(--muted);margin-top:10px}
.untr{font-size:10px;font-weight:600;color:var(--amber);background:var(--amber-soft);border-radius:6px;padding:1px 5px;margin-left:4px}
.hidden{display:none}
.page{display:none}.page.on{display:block}body.searching .page{display:block}
.page>.card:first-child,.page>.section:first-child{margin-top:0}
.filters{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:0 0 12px}
.fbtn{border:1px solid var(--line);background:#fff;border-radius:99px;padding:5px 11px;font:inherit;font-size:12px;font-weight:600;color:var(--muted);cursor:pointer}
.fbtn.on{background:var(--blue);border-color:var(--blue);color:#fff}tr.fhide{display:none}
.dwrap{max-height:620px;overflow:auto;border:1px solid var(--line);border-radius:12px}.dt th{position:sticky;top:0;z-index:1;border-radius:0!important}.dt{table-layout:fixed}.dt th:nth-child(1){width:110px}.dt th:nth-child(2){width:150px}.dt th:nth-child(3){width:115px}.dt th:nth-child(5){width:80px}.dt td{overflow-wrap:break-word}.dt td:first-child{white-space:nowrap;font-weight:600}
.tabs{display:flex;gap:6px;margin:18px 0 0}.tabs a{padding:8px 14px;border-radius:10px;font-weight:600;color:var(--muted);border:1px solid transparent}
.tabs a:hover{text-decoration:none;background:#fff}.tabs a.on{background:#fff;color:var(--blue);border-color:var(--line)}
@media(max-width:1000px){.side{display:none}.g-main,.g-half{grid-template-columns:1fr}.kpis{grid-template-columns:1fr}.kpi{border-left:0;padding-left:0}}
"""

JS = """
function navToggle(b){const g=b.closest('.ngrp');g.classList.toggle('open');const o=g.classList.contains('open');b.setAttribute('aria-expanded',o);try{localStorage.setItem('gd-'+g.dataset.k,o?'1':'0')}catch(e){}}
(function(){document.querySelectorAll('.ngrp').forEach(g=>{let s=null;try{s=localStorage.getItem('gd-'+g.dataset.k)}catch(e){}
const o=g.querySelector('a.active')?true:(s===null?g.classList.contains('open'):s==='1');
g.classList.toggle('open',o);const b=g.querySelector('.ntog');if(b)b.setAttribute('aria-expanded',o)})})();
function setLang(l){document.body.classList.remove('l-en','l-nl');document.body.classList.add('l-'+l);
document.documentElement.lang=l;try{localStorage.setItem('gd-lang',l)}catch(e){}
document.getElementById('q').placeholder=l==='nl'?'Zoek concurrent, aanbod, wijziging…':'Search competitor, offer, change…';}
setLang((function(){try{return localStorage.getItem('gd-lang')||'en'}catch(e){return 'en'}})());
document.getElementById('q').addEventListener('input',function(){const v=this.value.toLowerCase();
document.body.classList.toggle('searching',!!v);
document.querySelectorAll('[data-s]').forEach(r=>{r.classList.toggle('hidden',v&&!r.dataset.s.includes(v))})});
function showPage(){if(!document.querySelector('.page'))return;let k=(location.hash||'#top').slice(1);
if(!document.querySelector('.page[data-page="'+k+'"]'))k='top';
document.querySelectorAll('.page').forEach(p=>p.classList.toggle('on',p.dataset.page===k));
let act=null;document.querySelectorAll('.nav a[data-nav]').forEach(a=>{const on=a.dataset.nav===k;a.classList.toggle('active',on);if(on)act=a});
const t=document.getElementById('ptitle');if(t&&act)t.innerHTML=act.querySelector('.l').innerHTML.replace(/<span class="ico">[\s\S]*?<\/span>/,'');setTimeout(()=>window.scrollTo(0,0),0)}
window.addEventListener('hashchange',showPage);showPage();
document.querySelectorAll('.fbtn').forEach(b=>b.addEventListener('click',function(){
const card=b.closest('.card');card.querySelectorAll('.fbtn').forEach(x=>x.classList.toggle('on',x===b));const f=b.dataset.f;
card.querySelectorAll('tr[data-type]').forEach(r=>r.classList.toggle('fhide',!!f&&r.dataset.type!==f))}));
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key==='f'){e.preventDefault();document.getElementById('q').focus()}});
"""


# The Part 1 pages (the tracker itself) in every page's sidebar, under "Part 1: competitor tracker" (see part1_nav):
# ((English, Dutch), path from docs/). Paths with # are tabs of the dashboard page, index.html.
PART1_HEAD = ("home", ("Part 1: competitor tracker", "Deel 1: concurrentietracker"))
PART1_NAV = [(("Executive summary", "Managementsamenvatting"), "index.html#top"),
             (("Recent changes", "Recente wijzigingen"), "index.html#changes"),
             (("Offers & onboarding", "Aanbod en openen"), "index.html#offers"),
             (("Comparison sites", "Vergelijkingssites"), "index.html#ranking"),
             (("Ads", "Advertenties"), "index.html#ads"),
             (("AI share of voice", "AI share of voice"), "index.html#ai"),
             (("Feature comparison", "Functievergelijking"), "features.html"),
             (("Reviews and ratings", "Reviews en beoordelingen"), "index.html#complaints"),
             (("Sources", "Bronnen"), "index.html#sources"),
             (("Data", "Gegevens"), "index.html#data")]

# The Part 2 pages in every page's sidebar: (icon, (English, Dutch), path from docs/).
# The first is "Part 2: overview"; the others show in a dropdown underneath it (see part2_nav).
PART2_NAV = [("cards", ("Part 2: overview", "Deel 2: overzicht"), "part2/"),
             ("globe", ("Website plan", "Websiteplan"), "part2/website/"),
             ("mail", ("Email flow", "E-mailflow"), "part2/email-flow/"),
             ("bolt", ("Switcher ads", "Overstapadvertenties"), "part2/switcher-ads/"),
             ("bolt", ("Switcher ads (English)", "Overstapadvertenties (Engels)"), "part2/switcher-ads/?lang=en"),
             ("bolt", ("Switcher ads test", "Test overstapadvertenties"), "part2/ads-test/")]


# Simple line icons (inline SVG, 24x24 grid, drawn with the current text colour)
_ICON_PATHS = {
    "home": '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    "changes": '<path d="M3 12a9 9 0 0 1 15.5-6.2L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-15.5 6.2L3 16"/><path d="M3 21v-5h5"/>',
    "offer": '<path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8Z"/><circle cx="8" cy="8" r="1.5"/>',
    "ranking": '<path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-7"/><path d="M22 20H2"/>',
    "ads": '<path d="M3 11v2a1 1 0 0 0 1 1h3l6 4V6L7 10H4a1 1 0 0 0-1 1Z"/><path d="M17 9a4 4 0 0 1 0 6"/>',
    "features": '<path d="M9 6h12"/><path d="M9 12h12"/><path d="M9 18h12"/><path d="m3 6 1.5 1.5L7 5"/><path d="m3 12 1.5 1.5L7 11"/><path d="m3 18 1.5 1.5L7 17"/>',
    "complaints": '<path d="M21 15a2 2 0 0 1-2 2H8l-5 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2Z"/><path d="M12 7v4"/><path d="M12 14h.01"/>',
    "sources": '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
    "data": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18"/><path d="M3 15h18"/><path d="M9 10v10"/>',
    "bolt": '<path d="M13 2 4 14h7l-1 8 9-12h-7Z"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "check": '<path d="M4.5 12.5 9.5 17.5 19.5 6.5"/>',
    "x": '<path d="M6 6l12 12"/><path d="M18 6 6 18"/>',
    "euro": '<path d="M17 6.5A7 7 0 1 0 17 17.5"/><path d="M4 10.5h9"/><path d="M4 13.5h9"/>',
    "warn": '<path d="M12 3.5 2.5 20h19Z"/><path d="M12 10v4.5"/><path d="M12 17.3h.01"/>',
    "ai": '<path d="M12 3l1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8Z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8Z"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18"/><path d="M8 3v4"/><path d="M16 3v4"/>',
    "cards": '<rect x="3" y="4" width="5" height="16" rx="1.5"/><rect x="9.5" y="4" width="5" height="16" rx="1.5"/><rect x="16" y="4" width="5" height="16" rx="1.5"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3a14 14 0 0 1 0 18"/><path d="M12 3a14 14 0 0 0 0 18"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3.5 6.5 8.5 6.5 8.5-6.5"/>',
    "chev": '<path d="m6 9 6 6 6-6"/>',
}


def icon(name, size=16):
    return (f"<svg class='svgi' width='{size}' height='{size}' viewBox='0 0 24 24' fill='none' stroke='currentColor' "
            f"stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'>{_ICON_PATHS[name]}</svg>")


def _nl(en, nl):
    return f"<span class='en'>{E(en)}</span><span class='nl'>{E(nl)}</span>"


def nav_group(key, head, subs, is_open, what):
    """One dropdown group of the sidebar: a heading link with an arrow button, and its pages underneath.
    head: (icon, (en, nl), href, active); subs: [((en, nl), href, active, extra attributes, badge html)].
    key names the group ("p1", "p2"): the browser remembers whether it was left open (localStorage gd-<key>)."""
    ic, t, h, act = head
    sub_html = "".join(f"<a href='{sh}' class='sub{' active' if sa else ''}'{attrs}><span class='l'>{_nl(*st)}</span>{badge}</a>"
                       for st, sh, sa, attrs, badge in subs)
    return (f"<div class='ngrp{' open' if is_open else ''}' data-k='{key}'><div class='nrow'>"
            f"<a href='{h}' class='{'active' if act else ''}'><span class='l'><span class='ico'>{icon(ic)}</span>{_nl(*t)}</span></a>"
            f"<button type='button' class='ntog' aria-expanded='{'true' if is_open else 'false'}' aria-label='Show or hide the {what} pages' "
            f"onclick='navToggle(this)'>{icon('chev', 15)}</button></div><div class='nsub'>{sub_html}</div></div>")


def part1_nav(up="", active="", dashboard=False, badges=None):
    """The Part 1 group: "Part 1: competitor tracker", with the tracker's pages as a dropdown underneath.
    up: the path from the page to docs/; active: the page's own path from docs/ (e.g. "features.html").
    dashboard=True on index.html itself: its tabs link to #tab and carry data-nav, so the page's script switches them
    without reloading. badges: {path: html} shown at the right of a page's name (dashboard only)."""
    badges = badges or {}
    subs = []
    for t, h in PART1_NAV:
        page, _, tab = h.partition("#")
        href = f"#{tab}" if dashboard and page == "index.html" else up + h
        subs.append((t, href, h == active, f" data-nav='{tab}'" if dashboard else "", badges.get(h, "")))
    head = (PART1_HEAD[0], PART1_HEAD[1], "#top" if dashboard else up + "index.html#top", False)
    return nav_group("p1", head, subs, any(h == active for _, h in PART1_NAV), "Part 1")


def part2_nav(up="", active=""):
    """The Part 2 group of the sidebar: "Part 2: overview", with the other Part 2 pages as a dropdown underneath.
    up: the path from the page to docs/ ("" or "../" ...); active: the page's own path from docs/. The dropdown starts
    open on Part 2 pages and closed elsewhere; the arrow button opens and closes it."""
    (ic0, t0, h0), subs = PART2_NAV[0], PART2_NAV[1:]
    return nav_group("p2", (ic0, t0, up + h0, h0 == active), [(t, up + h, h == active, "", "") for _, t, h in subs],
                     active.startswith("part2/"), "Part 2")


def fmt(ts, short=False, nl=False):
    t = dt.datetime.fromisoformat(ts)
    if nl:
        return f"{t.day:02d} {MONTHS_NL[t.month - 1]}, {t:%H:%M}"
    return t.strftime("%d %b, %H:%M") if short else t.strftime("%a %d %b %Y, %H:%M UTC")


def best_offer(offers):
    """The most concrete offer line: has an amount or a period, not too long."""
    strong = re.compile(r"gratis|free|bonus|cashback|ontvang|maanden|months|rente|interest|welkom", re.I)
    scored = sorted(offers, key=lambda o: (not (strong.search(o) and re.search(r"€|\d", o)),
                                           not re.search(r"€|\d", o), len(o) > 180, len(o) < 25, len(o)))
    return scored[0] if scored else ""


def complaint_themes(reviews, limit=100):
    """Count complaint themes in the latest 1–2★ reviews. Returns (bad_reviews, [(theme, count), ...] sorted)."""
    bad = [v for v in reviews[:limit] if v["rating"] <= 2]
    counts = OrderedDict((t, 0) for t in THEMES)
    for v in bad:
        txt = (v["title"] + " " + v["text"]).lower()
        for t, rx in THEMES.items():
            if re.search(rx, txt):
                counts[t] += 1
    return bad, sorted([(t, n) for t, n in counts.items() if n], key=lambda x: -x[1])


def summary_sentence(bad, themes, nl=False):
    """What reviewers say about the main complaint, e.g. 'Customer service (12 of 22): support doesn't reply… (6); …'"""
    if not bad:
        return "Geen 1–2★-reviews in de laatste reviews." if nl else "No 1–2★ reviews in the latest batch."
    if not themes:
        return f"{len(bad)} slechte reviews, geen duidelijk patroon." if nl else f"{len(bad)} bad reviews, no clear pattern."
    top, n = themes[0]
    about = [v for v in bad if re.search(THEMES[top], (v["title"] + " " + v["text"]).lower())]
    points = []
    for rx, en, du in SAYING.get(top, []):
        k = sum(1 for v in about if re.search(rx, (v["title"] + " " + v["text"]).lower()))
        if k:
            points.append((k, du if nl else en))
    points.sort(key=lambda p: -p[0])
    said = "; ".join(f"{t} ({k})" for k, t in points[:3])
    if nl:
        head = f"{THEMES_NL[top]} ({n} van {len(bad)} slechte reviews)"
        return f"{head}: {said}." if said else f"{head}."
    head = f"{top} ({n} of {len(bad)} bad reviews)"
    return f"{head}: {said}." if said else f"{head}."


# What competitor ads push: (pattern, English, Dutch). An ad counts for every message it matches. Edit freely.
AD_THEMES = [
    (r"\d+\s?(min|minuten|minutes|uur|hours?)\b|minuten|minutes|instant|direct een|vandaag nog|binnen 24", "opening fast", "snel openen"),
    (r"gratis|free|bonus|cashback|cadeau|korting|maanden|months|welkom|actie|€0", "a free account, free months or a bonus",
     "een gratis rekening, gratis maanden of een bonus"),
    (r"boekhoud|administratie|factur|\bbtw\b|bookkeeping|invoic|accounting|belasting|\bai\b", "bookkeeping and admin", "boekhouding en administratie"),
    (r"rente|interest|spaar|savings|\d+[.,]?\d*\s?%", "interest on savings", "rente op sparen"),
    (r"garantie|beschermd|veilig|secure|safe|protected|vergunning|licen", "safety of your money", "veiligheid van je geld"),
    (r"prijs|price|kosten|costs|€|goedkoop|cheap|verborgen|hidden|tarief|lage", "low price or no hidden costs", "lage prijs of geen verborgen kosten"),
    (r"iban|kaart|card|mastercard|apple pay|google pay|app\b", "cards, IBANs and the app", "passen, IBAN's en de app"),
]


def ads_sentence(ads, nl=False):
    """One line on what a company's ads mostly say, e.g. 'Mostly opening fast (12 of 20 ads), then …'"""
    if not ads:
        return "Geen zakelijke zoekadvertenties in de laatste 30 dagen." if nl else "No business search ads in the last 30 days."
    counts = []
    for rx, en, du in AD_THEMES:
        k = sum(1 for a in ads if re.search(rx, (a["headline"] + " " + a["text"]).lower()))
        if k:
            counts.append((k, du if nl else en))
    counts.sort(key=lambda c: -c[0])
    if not counts:
        return f"{len(ads)} advertenties, geen duidelijk patroon." if nl else f"{len(ads)} ads, no clear pattern."
    (k0, t0), rest = counts[0], counts[1:3]
    more = ", ".join(f"{t} ({k})" for k, t in rest)
    if nl:
        return f"Vooral {t0} ({k0} van {len(ads)} advertenties)" + (f", daarna {more}." if more else ".")
    return f"Mostly {t0} ({k0} of {len(ads)} ads)" + (f", then {more}." if more else ".")


def top_headlines(ads, n=3):
    """The headlines used most often, [(ad, times), ...]. Near-identical OCR readings count as the same headline."""
    groups = OrderedDict()
    for a in ads:
        if not a["headline"]:
            continue
        k = re.sub(r"[^a-z0-9€%]", "", a["headline"].lower())
        if k in groups:
            groups[k][1] += 1
        else:
            groups[k] = [a, 1]
    # most used first; on a tie prefer search-ad headlines (read from the blue headline) and clean starts
    return sorted(groups.values(), key=lambda g: (-g[1], not g[0].get("search"), not re.match(r"[A-Z0-9€]", g[0]["headline"])))[:n]


def change_nl(text):
    """Dutch version of a change line: only the dashboard's own words are translated; quoted source text stays as is."""
    for pat, rep in CHANGE_PREFIX_NL:
        text = re.sub(pat, rep, text)
    return text


def displayed_texts(snapshot, history):
    """Every collected string the English view shows, so it can be translated before rendering."""
    out = set()
    for r in snapshot["results"].values():
        d = r.get("data") or {}
        out.add(d.get("headline", ""))
        out.update(d.get("offers", [])[:6])
        out.update(d.get("onboarding", [])[:3])
        for row in d.get("ranking", []):
            out.add(row["badge"])
            out.add(row.get("detail", ""))
        if r["signal"] == "ads":
            out.update(a["headline"] for a, _ in top_headlines(d.get("ads", [])))
    for h in history[:10]:
        for c in h["changes"]:
            out.add(c["text"])
    return {t for t in out if t}



# ---- master data table: every value the tracker collected, one row per item ----
FIELD_LABEL = {
    "status": ("Status", "Status"), "headline": ("Headline", "Kop"), "offer": ("Offer", "Aanbod"),
    "onboarding": ("Onboarding promise", "Belofte over openen"), "prices": ("Prices on page", "Prijzen op de pagina"),
    "promo": ("Promo line", "Promotieregel"), "rating": ("App rating", "App-score"), "version": ("App version", "Appversie"),
    "review": ("Review", "Review"), "ads_total": ("Ads (30 days)", "Advertenties (30 dagen)"), "ad": ("Ad", "Advertentie"),
    "spot": ("Comparison spot", "Plek op vergelijkingssite"), "ai_answer": ("AI answer", "AI-antwoord"),
    "ai_sov": ("AI share of voice (Otterly)", "AI share of voice (Otterly)"),
}


def data_rows(snapshot):
    """Flatten the latest snapshot into rows: company, source key, signal, field, value, link, status."""
    rows = []
    for key, r in snapshot["results"].items():
        d = r.get("data") or {}
        base = {"company": r["competitor"], "key": key, "signal": r["signal"], "via": r.get("via") or "", "url": r["url"],
                "broken": r["status"] != "OK", "reason": r.get("reason", ""), "since": r.get("broken_since", "")}

        def add(field, value, link=""):
            if value not in (None, "", []):
                rows.append({**base, "field": field, "value": str(value), "link": link or r["url"]})
        if r["status"] != "OK":
            add("status", f"Broken: {r.get('reason', '')}" + (" (showing the last good data)" if d else ""))
        if r["signal"] == "app_store":
            add("rating", f"{d.get('rating')}★ ({d.get('rating_count', 0):,} ratings)" if d.get("rating") is not None else "")
            add("version", d.get("version"))
            for rv in d.get("reviews", []):
                add("review", f"{rv.get('rating')}★ {rv.get('date', '')} · {rv.get('title', '')}: {rv.get('text', '')}")
        elif r["signal"] == "ads":
            add("ads_total", f"{d.get('total', '?')} ads; {d.get('read', 0)} read, {d.get('business', 0)} about business accounts")
            for a in d.get("ads", []):
                add("ad", (a.get("headline") or "") + (" — " + a["text"] if a.get("text") and a.get("text") != a.get("headline") else ""), a.get("url"))
        elif r["signal"] == "ai_answers":
            for a in d.get("answers", []):
                add("ai_answer", f"{a['q']} → named: {', '.join(a['brands']) or 'no bank'}; sources: "
                    + ", ".join(x["domain"] for x in a.get("sources", [])))
        elif r["signal"] == "ai_sov":
            for b in d.get("brands", []):
                add("ai_sov", f"{b['brand']}: share of voice {b['share_of_voice']}%, in {b['coverage']}% of answers, "
                    f"{b['mentions']} mentions ({d['from']} to {d['to']}, {d['country'].upper()})")
        elif r["signal"] == "ranking":
            for sp in d.get("ranking", []):
                add("spot", f"#{sp.get('rank')} {sp.get('product', '')}" + (f" [{sp['badge']}]" if sp.get("badge") else "")
                    + (f": {sp['detail']}" if sp.get("detail") else ""))
        else:
            add("headline", d.get("headline"))
            for o in d.get("offers", []):
                add("offer", o)
            for o in d.get("onboarding", []):
                add("onboarding", o)
            add("prices", ", ".join(d.get("prices", [])))
            for o in d.get("promo_lines", []):
                add("promo", o)
    return rows


def write_csv(snapshot, path):
    import csv
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["company", "source", "signal", "field", "value", "link", "source_status", "collected_at"])
        for x in data_rows(snapshot):
            w.writerow([x["company"], x["via"] or "company website", x["signal"], FIELD_LABEL[x["field"]][0], x["value"], x["link"],
                        "broken" if x["broken"] else "working", snapshot["run_at"]])

def render(snapshot, history, cfg, tr=None):
    tr = tr or {}

    def L(en, nl):
        """Dashboard label in both languages (escaped)."""
        return f"<span class='en'>{E(en)}</span><span class='nl'>{E(nl)}</span>"

    def H(en, nl):
        """Like L, for pieces that already contain HTML."""
        return f"<span class='en'>{en}</span><span class='nl'>{nl}</span>"

    def S(orig):
        """Collected text: NL view = original, word for word; EN view = translation (marked if missing)."""
        if not orig:
            return ""
        en = tr.get(orig)
        en_html = E(en) if en is not None else E(orig) + "<span class='untr'>not yet translated</span>"
        return f"<span class='en'>{en_html}</span><span class='nl'>{E(orig)}</span>"

    def C(text):
        """A change line: EN = translated line; NL = Dutch wording around the original quoted text."""
        en = tr.get(text)
        en_html = E(en) if en is not None else E(text)
        return f"<span class='en'>{en_html}</span><span class='nl'>{E(change_nl(text))}</span>"

    def SIG(signal):
        return L(*SIGNAL_LABEL.get(signal, (signal.replace("_", " "),) * 2))

    def both(*parts):
        """Lower-cased search text in both languages."""
        return E(" ".join(p for p in parts if p).lower())

    res = snapshot["results"]
    last = history[0]
    broken = [r for r in res.values() if r["status"] == "BROKEN"]
    competitors = [c for c in cfg.get("competitors", {}) if c != "GoDutch"]
    n_key = 0 if last["first_run"] else sum(1 for c in last["changes"] if c.get("key"))
    prev_key = sum(1 for c in history[1]["changes"] if c.get("key")) if len(history) > 1 and not history[1]["first_run"] else 0

    by_comp = OrderedDict()
    for r in res.values():
        if r["signal"] != "ranking":
            by_comp.setdefault(r["competitor"], []).append(r)
    rank_srcs = [r for r in res.values() if r["signal"] == "ranking"]
    rank_rows = [row for r in rank_srcs for row in ((r.get("data") or {}).get("ranking", []))]

    def collect(comp, field):
        """Offers / onboarding promises for a company: from its own pages and from comparison-site spots."""
        out = []
        for r in by_comp.get(comp, []):
            if field == "offers" and r["signal"] == "fee_document":
                continue  # fee brochures list fees, not sign-up offers
            for o in (r.get("data") or {}).get(field, []):
                if o not in out:
                    out.append(o)
        for row in rank_rows:
            if not comp.startswith(row["brand"]):
                continue
            for t in (row.get("badge", ""), row.get("detail", "")):
                hit = OFFER_RE.search(t) if field == "offers" else ONBOARD_RE.search(t)
                if t and hit and t not in out:
                    out.append(t)
        return out

    with_offer = [c for c in competitors if any(re.search(r"€|\d", o) for o in collect(c, "offers"))]
    fast = [c for c in competitors if any(re.search(r"\b\d+\s*(min|minuten|minutes)\b", o, re.I) for o in collect(c, "onboarding"))]
    apps = {r["competitor"]: r["data"] for r in res.values() if r["signal"] == "app_store" and r.get("data")}
    gd_app = apps.get("GoDutch", {})
    others = [a["rating"] for c, a in apps.items() if c != "GoDutch" and a.get("rating")]
    avg_rating = round(sum(others) / len(others), 2) if others else 0
    gd_spot = next((r["rank"] for r in rank_rows if r["brand"] == "GoDutch"), None)
    featured = len(rank_rows)
    gd_onb = collect("GoDutch", "onboarding")
    gd_off = best_offer(collect("GoDutch", "offers"))

    # ---- summary ----
    delta = n_key - prev_key
    delta_chip = (f"<span class='chip {'blue' if delta >= 0 else 'grey'}'>{'↑' if delta >= 0 else '↓'} {abs(delta)} "
                  f"{L('vs previous run', 't.o.v. vorige run')}</span>" if not last["first_run"]
                  else f"<span class='chip grey'>{L('baseline run', 'nulmeting')}</span>")
    summary = f"""
<div class='card'><div class='ch'><h2>{L('Summary', 'Samenvatting')}</h2><span class='muted small'>{L('latest run', 'laatste run')}</span></div>
<div class='kpis'>
<div class='kpi'><div class='lab'><span class='ic'>{icon('bolt', 15)}</span>{L('Key changes', 'Belangrijke wijzigingen')}</div><div class='val'>{n_key}</div>{delta_chip}
<div class='note'>{L('offers, prices, onboarding, ranking, complaints', 'aanbod, prijzen, openen, ranking, klachten')}</div></div>
<div class='kpi'><div class='lab'><span class='ic'>{icon('offer', 15)}</span>{L('Competitors with a starter offer', 'Concurrenten met een startersaanbod')}</div>
<div class='val'>{len(with_offer)}/{len(competitors)}</div>
<span class='chip amber'>GoDutch: {S(gd_off) if gd_off else L('no offer found', 'geen aanbod gevonden')}</span>
<div class='note'>{L('bonus, free months or cashback on their pages', 'bonus, gratis maanden of cashback op hun pagina’s')}</div></div>
<div class='kpi'><div class='lab'><span class='ic'>{icon('clock', 15)}</span>{L('Promise “open in minutes”', 'Belofte “open in minuten”')}</div>
<div class='val'>{len(fast)}/{len(competitors)}</div>
<span class='chip red'>GoDutch: “{S(gd_onb[0]) if gd_onb else L('no promise found', 'geen belofte gevonden')}”</span>
<div class='note'>{L('onboarding speed claimed on their pages', 'beloofde snelheid van openen op hun pagina’s')}</div></div>
</div></div>"""

    # ---- GoDutch position ----
    def bar(label, value, pct, note=""):
        return (f"<div class='row'><span>{label}</span><b>{value}</b></div>"
                f"<div class='bar'><i style='width:{max(2, min(100, pct))}%'></i></div>"
                + (f"<div class='note' style='margin:-8px 0 12px'>{note}</div>" if note else ""))
    counts = [a["rating_count"] for c, a in apps.items() if c != "GoDutch"]
    position = f"""
<div class='card'><div class='ch'><h2>{L('GoDutch position', 'Positie van GoDutch')}</h2><a class='small' href='#complaints'>{L('details', 'details')}</a></div>
{bar(L('App Store rating', 'App Store-score'), H(f"{gd_app.get('rating', '–')} vs {avg_rating} avg", f"{gd_app.get('rating', '–')} vs {avg_rating} gem."), (gd_app.get('rating', 0) / 5) * 100)}
{bar(L('Number of App Store ratings', 'Aantal App Store-beoordelingen'), f"{gd_app.get('rating_count', 0):,}", min(100, gd_app.get('rating_count', 0) / 2),
     L(f"Competitors: {min(counts):,} to {max(counts):,}", f"Concurrenten: {min(counts):,} tot {max(counts):,}") if counts else "")}
{bar(L('Featured on comparison sites', 'Uitgelicht op vergelijkingssites'), f"#{gd_spot}" if gd_spot else L(f"0 of {featured} spots", f"0 van {featured} plekken"),
     100 if gd_spot else 0, L('Bank.nl featured spots (ZZP and business pages)', 'Uitgelichte plekken op Bank.nl (zzp- en zakelijke pagina)'))}
</div>"""

    # ---- changes per run chart ----
    runs = list(reversed(history[:12]))
    mx = max([len(h["changes"]) for h in runs if not h["first_run"]] + [1])
    cols, labels = [], []
    for h in runs:
        k = sum(1 for c in h["changes"] if c.get("key"))
        o = len(h["changes"]) - k
        if h["first_run"] or not h["changes"]:
            cols.append("<div class='col empty'><i></i></div>")
        else:
            cols.append(f"<div class='col' title='{k} key, {o} other'><i class='o' style='height:{o / mx * 100}%'></i>"
                        f"<i class='k' style='height:{k / mx * 100}%;border-radius:{'0' if o else '6px 6px 0 0'}'></i></div>")
        d_en, t_ = fmt(h["run_at"], short=True).split(", ")
        d_nl = fmt(h["run_at"], nl=True).split(", ")[0]
        labels.append(f"<span class='x'>{L(d_en, d_nl)}<br>{t_}</span>")
    chart = f"""
<div class='card'><div class='ch'><h2>{L('Changes per run', 'Wijzigingen per run')}</h2><div class='legend'>
<span>{L('Key', 'Belangrijk')}<i style='background:var(--blue)'></i></span><span>{L('Other', 'Overig')}<i style='background:#9DB8F2'></i></span></div></div>
<div class='chart'>{''.join(cols)}</div><div class='xl'>{''.join(labels)}</div>
<div class='note'>{L('Runs automatically every morning at 05:00 San Francisco time (14:00 Amsterdam). A flat bar means nothing changed that run.',
                     'Draait elke ochtend automatisch om 14:00 Amsterdamse tijd (05:00 San Francisco). Een vlakke balk betekent: niets veranderd in die run.')}</div></div>"""

    # ---- top competitor offers ----
    offer_items = []
    for comp in competitors:
        o = best_offer(collect(comp, "offers"))
        if not o:
            continue
        src = next(({"url": r["url"], "signal": r["signal"]} for r in by_comp[comp] if o in (r.get("data") or {}).get("offers", [])),
                   next(({"url": r["url"], "signal": "comparison site"} for r in rank_srcs
                         if any(o in (row.get("badge"), row.get("detail")) for row in (r.get("data") or {}).get("ranking", []))), {}))
        offer_items.append(
            f"<div class='offer' data-s='{both(comp, o, tr.get(o, ''))}'><div class='mono'>{E(comp[0])}</div>"
            f"<div class='t'><b>{E(comp)}</b><span class='q'>{S(o)}</span></div>"
            f"<a class='small src' href='{E(src.get('url', '#'))}'>"
            f"{L(*OFFER_SOURCE.get('comparison site' if 'bank.nl' in src.get('url', '') else src.get('signal', ''), ('Source', 'Bron')))} ↗</a></div>")
    offers_card = f"""
<div class='card'><div class='ch'><h2>{L('Top competitor offers', 'Beste aanbiedingen van concurrenten')}</h2><a class='btn' href='#offers'>{L('Show all', 'Toon alles')}</a></div>
{''.join(offer_items[:5]) or f"<p class='muted'>{L('No offers found.', 'Geen aanbiedingen gevonden.')}</p>"}</div>"""

    # ---- recent changes ----
    recent = [(h["run_at"], c) for h in history[:10] if not h["first_run"] for c in h["changes"]]
    recent.sort(key=lambda x: x[0], reverse=True)
    recent.sort(key=lambda x: (not x[1].get("key"), ORDER.index(x[1]["type"]) if x[1]["type"] in ORDER else 9))
    chip_cls = {"offer": "amber", "price": "", "onboarding": "blue", "ranking": "blue", "complaint": "red", "headline": "blue", "ad": "blue", "ai": "blue"}
    rows = "".join(
        f"<tr data-type='{E(c['type'])}' data-s='{both(c['competitor'], c['text'], tr.get(c['text'], ''), c['type'])}'><td><b>{E(c['competitor'])}</b></td>"
        f"<td>{C(c['text'])}</td><td>{SIG(c['signal'])}</td><td class='muted'>{L(fmt(ts, short=True), fmt(ts, nl=True))}</td>"
        f"<td><span class='chip {chip_cls.get(c['type'], 'grey')}'>{L(*TYPE_LABEL.get(c['type'], (c['type'], c['type'])))}</span></td></tr>"
        for ts, c in recent[:300])
    type_counts = OrderedDict()
    for t in ORDER + sorted({c["type"] for _, c in recent} - set(ORDER)):
        n = sum(c["type"] == t for _, c in recent[:300])
        if n:
            type_counts[t] = n
    filters = (f"<button class='fbtn on' data-f=''>{L('All', 'Alles')} · {min(len(recent), 300)}</button>" + "".join(
        f"<button class='fbtn' data-f='{E(t)}'>{L(*TYPE_LABEL.get(t, (t, t)))} · {n}</button>" for t, n in type_counts.items()))
    if not rows:
        rows = (f"<tr><td colspan='5' class='muted'>{L('No competitor changes yet. The first run is the baseline; changes appear here from the next scheduled run.', 'Nog geen wijzigingen bij concurrenten. De eerste run is de nulmeting; wijzigingen verschijnen hier vanaf de volgende geplande run.')}</td></tr>")
    changes_card = f"""
<div class='card section' id='card-changes'><div class='ch'><h2>{L('Recent changes', 'Recente wijzigingen')}</h2>
<span class='muted small'>{L('key changes first · last 10 runs', 'belangrijkste eerst · laatste 10 runs')}</span></div>
<div class='filters'><span class='small muted'>{L('Filter by type:', 'Filter op soort:')}</span> {filters}</div>
<table id='ctable'><tr><th>{L('Competitor', 'Concurrent')}</th><th>{L('What changed', 'Wat is er veranderd')}</th><th>{L('Source', 'Bron')}</th>
<th>{L('Date (UTC)', 'Datum (UTC)')}</th><th>{L('Type', 'Soort')}</th></tr>{rows}</table></div>"""

    # ---- offers & onboarding table ----
    oo_rows = []
    none = f"<li class='muted'>{L('none found', 'niets gevonden')}</li>"
    ad_bonus_re = re.compile(r"[^.!?|\-–]*(€\s?\d+[^.!?|\-–]{0,30}(bonus|welkomst|cadeau)|(bonus|welkomst)[^.!?|\-–]{0,30}€\s?\d+)[^.!?|\-–]*", re.I)

    def ad_offers(comp, site_offers):
        """Bonus offers a company runs in its Google ads but doesn't show on its own pages: one line per amount."""
        best = {}
        for a in ((res.get(f"{comp}|ads") or {}).get("data") or {}).get("ads", []):
            for t in (a.get("headline", ""), a.get("text", "")):
                m = ad_bonus_re.search(t or "")
                if not m:
                    continue
                s = m.group(0).strip()
                amt = re.search(r"€\s?\d+", s).group(0).replace(" ", "")
                if any(amt in o.replace(" ", "") for o in site_offers):
                    continue  # already on the website
                if amt in cfg.get("competitors", {}).get(comp, {}).get("expired_ad_offers", []):
                    continue  # confirmed expired by hand (see config.json)
                if amt not in best or len(s) < len(best[amt]):
                    best[amt] = s
        return list(best.values())

    ads_tag = f" <span class='chip amber'>{L('in ads only, not on website', 'alleen in advertenties, niet op de website')}</span>"
    for comp in ["GoDutch"] + competitors:
        offs = collect(comp, "offers")[:6]
        ad_offs = ad_offers(comp, collect(comp, "offers"))
        onb = collect(comp, "onboarding")[:3]
        oo_rows.append(
            f"<tr class='{'us' if comp == 'GoDutch' else ''}' data-s='{both(comp, *offs, *ad_offs, *onb, *(tr.get(x, '') for x in offs + ad_offs + onb))}'><td>{E(comp)}</td>"
            f"<td><ul class='clean'>{''.join(f'<li>{S(o)}{ads_tag}</li>' for o in ad_offs)}{''.join(f'<li>{S(o)}</li>' for o in offs) or ('' if ad_offs else none)}</ul></td>"
            f"<td><ul class='clean'>{''.join(f'<li>{S(o)}</li>' for o in onb) or none}</ul></td></tr>")
    oo_card = f"""
<div class='card section' id='card-offers'><div class='ch'><h2>{L('Sign-up offers and onboarding promises', 'Aanbiedingen en beloftes over openen')}</h2>
<span class='muted small'>{L('what each company says today', 'wat elk bedrijf vandaag zegt')}</span></div>
<table><tr><th>{L('Company', 'Bedrijf')}</th><th>{L('Offers (bonus, free months, cashback)', 'Aanbod (bonus, gratis maanden, cashback)')}</th>
<th>{L('Onboarding promise', 'Belofte over openen')}</th></tr>{''.join(oo_rows)}</table></div>"""

    # ---- comparison ranking ----
    rank_parts = []
    for rs in rank_srcs:
        d = rs.get("data") or {}
        if not d.get("ranking"):
            continue
        rrows = "".join(
            f"<tr class='{'us' if r['brand'] == 'GoDutch' else ''}'><td>#{r['rank']}</td><td>{E(r['product'])}</td>"
            f"<td>{S(r['badge']) or '<span class=muted>–</span>'}</td></tr>" for r in d["ranking"])
        gd = (L(f"GoDutch is #{d['godutch_rank']}", f"GoDutch staat op #{d['godutch_rank']}") if d.get("godutch_rank")
              else L("GoDutch is not featured", "GoDutch wordt niet uitgelicht"))
        title = L("ZZP account comparison", "Vergelijking zzp-rekeningen") if "zzp" in rs["url"] else L("Business account comparison", "Vergelijking zakelijke rekeningen")
        rank_parts.append(f"<p class='small muted' style='margin:0 0 8px'><a href='{E(rs['url'])}'>Bank.nl: {title}</a> · <b>{gd}</b></p>"
                          f"<table style='margin-bottom:14px'><tr><th>{L('Spot', 'Plek')}</th><th>{L('Account', 'Rekening')}</th>"
                          f"<th>{L('Label / offer', 'Label / aanbod')}</th></tr>{rrows}</table>")
    rank_card = (f"<div class='card' id='card-ranking'><div class='ch'><h2>{L('Comparison sites', 'Vergelijkingssites')}</h2>"
                 f"<span class='muted small'>{L('featured spots entrepreneurs see first', 'uitgelichte plekken die ondernemers als eerste zien')}</span></div>"
                 f"{''.join(rank_parts) or L('Ranking not available.', 'Ranking niet beschikbaar.')}</div>")

    # ---- ads ----
    ad_rows = []
    for comp, m in cfg.get("competitors", {}).items():
        r = res.get(f"{comp}|ads") or {}
        d = r.get("data") or {}
        meta = (f"https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=NL"
                f"&q={quote(m.get('ad_search', comp))}&search_type=keyword_unordered")
        linkedin = f"https://www.linkedin.com/ad-library/search?companyName={quote(m.get('ad_search', comp))}"
        sources = (f"<a href='{E(r.get('url') or '#')}'>{L('Google Ads Transparency', 'Google Ads Transparency')} ↗</a>"
                   f"<div class='small muted'>{L('check by hand', 'zelf bekijken')}: <a href='{meta}'>Meta ↗</a> · <a href='{linkedin}'>LinkedIn ↗</a></div>")
        if r.get("status") != "OK":
            said = f"<span class='muted'>{L('Not collected this run', 'Niet verzameld in deze run')}</span>"
            heads, count = "", "–"
        else:
            ads = d.get("ads", [])
            said = L(ads_sentence(ads), ads_sentence(ads, nl=True))
            heads = "".join(f"<li><a href='{E(a['url'])}'>{S(a['headline'])}</a>{f' <span class=muted>×{n}</span>' if n > 1 else ''}</li>"
                            for a, n in top_headlines(ads))
            count = (f"{E(d.get('total', '?'))}<div class='small muted'>{L(f'{len(ads)} business ads read', f'{len(ads)} zakelijke advertenties gelezen')}</div>")
        ad_rows.append(f"<tr class='{'us' if comp == 'GoDutch' else ''}' data-s='{both(comp, *(a['headline'] for a in d.get('ads', [])))}'>"
                       f"<td>{E(comp)}</td><td>{count}</td><td class='small'>{said}</td>"
                       f"<td><ul class='clean small'>{heads or ''}</ul></td><td class='small'>{sources}</td></tr>")
    ads_card = f"""<div class='card section' id='card-ads'><div class='ch'><h2>{L('Ads running now', 'Advertenties die nu lopen')}</h2>
<span class='muted small'>{L('Google ads shown in the Netherlands, last 30 days', 'Google-advertenties getoond in Nederland, laatste 30 dagen')}</span></div>
<table><tr><th>{L('Company', 'Bedrijf')}</th><th>{L('Ads (30 days)', 'Advertenties (30 dagen)')}</th><th>{L('What their ads say', 'Wat hun advertenties zeggen')}</th>
<th>{L('Most used headlines', 'Meest gebruikte koppen')}</th><th>{L('Source', 'Bron')}</th></tr>{''.join(ad_rows)}</table>
<div class='note'>{L("Google stores ads as images; the tracker screenshots the newest 40 per company, reads them with OCR (an odd character can be off) and keeps the business ones. Meta's and LinkedIn's ad libraries don't allow automated visits (robots.txt), so they are linked to check by hand.",
                     'Google bewaart advertenties als afbeeldingen; de tracker maakt een schermafbeelding van de nieuwste 40 per bedrijf, leest ze met OCR (soms wijkt een teken af) en houdt de zakelijke over. De advertentiebibliotheken van Meta en LinkedIn staan geen automatische bezoeken toe (robots.txt), dus die staan er als link om zelf te bekijken.')}</div></div>"""

    # ---- complaints ----
    market = OrderedDict((t, 0) for t in THEMES)
    market_bad = 0
    rv_rows = []
    tpd = trustpilot()
    for c, a in sorted(apps.items(), key=lambda x: -x[1]["rating"]):
        bad, themes = complaint_themes(a["reviews"])
        if c != "GoDutch":
            market_bad += len(bad)
            for t, n in themes:
                market[t] += n
        chips = "".join(f"<span class='chip {'red' if i == 0 else 'grey'}' style='margin:2px 4px 2px 0'>{L(t, THEMES_NL[t])} · {n}</span>"
                        for i, (t, n) in enumerate(themes[:3])) or "<span class='muted'>–</span>"
        n_ratings = f"{a['rating_count']:,}"
        n_latest = len(a["reviews"][:100])
        tp = tpd["companies"].get(c)
        tp_n = f"{tp['reviews']:,} reviews" if tp else ""
        tp_cell = (f"<td><a href='{E(tp['url'])}'>{tp['score']}★</a><div class='small muted'>{E(tp_n)}"
                   f"{(' · ' + E(tp['note'])) if tp.get('note') else ''}</div></td>") if tp else "<td class='muted'>–</td>"
        rv_rows.append(
            f"<tr class='{'us' if c == 'GoDutch' else ''}' data-s='{both(c, *(t for t, _ in themes), *(THEMES_NL[t] for t, _ in themes))}'>"
            f"<td>{E(c)}</td><td>{a['rating']}★<div class='small muted'>{L(n_ratings + ' ratings', n_ratings + ' beoordelingen')}</div></td>{tp_cell}"
            f"<td>{L(f'{len(bad)} of {n_latest}', f'{len(bad)} van {n_latest}')}</td>"
            f"<td>{chips}</td><td class='small'>{L(summary_sentence(bad, themes), summary_sentence(bad, themes, nl=True))}</td></tr>")
    mk = sorted([(t, n) for t, n in market.items() if n], key=lambda x: -x[1])
    mx_t = max([n for _, n in mk] + [1])
    market_bars = "".join(
        f"<div class='row'><span>{L(t, THEMES_NL[t])}</span><b>{n}</b></div><div class='bar'><i style='width:{n / mx_t * 100}%'></i></div>" for t, n in mk)
    complaints_card = f"""<div class='card' id='card-complaints'><div class='ch'><h2>{L("What competitors' customers complain about", 'Waar klanten van concurrenten over klagen')}</h2></div>
<p class='small muted' style='margin-top:0'>{L(f'Themes in {market_bad} recent 1–2★ App Store reviews of the 7 competitors. A review can count for more than one theme.',
                                               f'Thema’s in {market_bad} recente 1–2★-reviews in de App Store van de 7 concurrenten. Een review kan bij meer dan één thema horen.')}</p>
{market_bars or L('No bad reviews collected yet.', 'Nog geen slechte reviews verzameld.')}
<div class='note'>{L('Use: these are the frustrations GoDutch can promise to solve (e.g. real human support, care) in ads and emails. Note: ING and Rabobank reviews cover their whole app, not just business accounts.',
                     'Gebruik: dit zijn de frustraties die GoDutch kan oplossen (bijv. echte menselijke support, zorg) in advertenties en e-mails. Let op: reviews van ING en Rabobank gaan over hun hele app, niet alleen zakelijke rekeningen.')}</div></div>"""
    reviews_card = f"""<div class='card' id='reviews'><div class='ch'><h2>{L('Bad reviews by company', 'Slechte reviews per bedrijf')}</h2>
<span class='muted small'>{L('latest App Store reviews, summarised by theme', 'laatste App Store-reviews, samengevat per thema')}</span></div>
<div style='overflow-x:auto'><table><tr><th>{L('Company', 'Bedrijf')}</th><th>{L('App Store rating', 'App Store-score')}</th><th>{L('Trustpilot score', 'Trustpilot-score')}</th><th>{L('1–2★ reviews', '1–2★-reviews')}</th>
<th>{L('Main complaints', 'Belangrijkste klachten')}</th><th style='min-width:220px'>{L('Summary', 'Samenvatting')}</th></tr>{''.join(rv_rows)}</table></div>
<div class='note'>{L(f"Trustpilot scores (out of 5) were read by hand from nl.trustpilot.com on {tpd.get('checked_on', '?')}: Trustpilot does not allow automated visits. Update them in tracker/trustpilot.json. Complaint themes come from the App Store reviews.",
                     f"Trustpilot-scores (op 5) zijn met de hand overgenomen van nl.trustpilot.com op {tpd.get('checked_on', '?')}: Trustpilot staat geen automatische bezoeken toe. Bijwerken in tracker/trustpilot.json. Klachtthema’s komen uit de App Store-reviews.")}</div></div>"""

    # ---- sources ----
    def data_from(r):
        if r["signal"] == "app_store":
            return L("Apple App Store API", "Apple App Store API")
        if r.get("via"):
            return E(r["via"])
        return L("company website", "website van het bedrijf")
    fixed_lbl = L('Fixed automatically this run: ', 'Deze run automatisch hersteld: ')
    src_rows = "".join(
        f"<tr data-s='{both(r['competitor'], r['signal'])}'><td>{E(r['competitor'])}</td><td>{SIG(r['signal'])}</td>"
        f"<td class='small muted'>{data_from(r)}</td>"
        f"<td><span class='chip {'' if r['status'] == 'OK' else 'red'}'>{L('Working', 'Werkt') if r['status'] == 'OK' else L('Broken', 'Kapot')}</span>"
        f"{'<div class=small>' + E(r.get('reason', '')) + '</div>' if r['status'] != 'OK' else ''}"
        f"{'<div class=small muted>' + fixed_lbl + E(r.get('fixed_note', '')) + '</div>' if r.get('fixed_note') else ''}</td>"
        f"<td><a href='{E(r['url'])}'>{L('open', 'open')} ↗</a></td></tr>" for r in res.values())
    sources_card = f"""<div class='card section' id='card-sources'><div class='ch'><h2>{L('Sources', 'Bronnen')}</h2>
<span class='muted small'>{L('robots.txt checked before every visit · broken sources repaired automatically', 'robots.txt gecontroleerd voor elk bezoek · kapotte bronnen automatisch hersteld')} · <a href='{GITHUB}/blob/main/tracker/config.json'>{L('edit list', 'lijst bewerken')}</a></span></div>
<table><tr><th>{L('Company', 'Bedrijf')}</th><th>{L('Signal', 'Signaal')}</th><th>{L('Data from', 'Gegevens van')}</th><th>{L('Status', 'Status')}</th><th></th></tr>{src_rows}</table></div>"""

    # ---- master data ----
    drows = data_rows(snapshot)
    broken_chip = f"<span class='chip red'>{L('Broken', 'Kapot')}</span> "
    data_tr = "".join(
        f"<tr data-s='{both(x['company'], x['value'][:300], FIELD_LABEL[x['field']][0])}'><td>{E(x['company'])}</td>"
        f"<td class='small'>{SIG(x['signal'])}<div class='muted'>{E(x['via']) if x['via'] else L('company website', 'website van het bedrijf')}</div></td>"
        f"<td class='small'>{L(*FIELD_LABEL[x['field']])}</td>"
        f"<td class='small'>{E(x['value'])}</td>"
        f"<td>{broken_chip if x['broken'] else ''}<a href='{E(x['link'])}'>{L('open', 'open')} ↗</a></td></tr>"
        for x in drows)
    data_card = f"""<div class='card section' id='card-data'><div class='ch'><h2>{L('Data', 'Gegevens')}</h2>
<span class='muted small'>{L(f'{len(drows)} values from the latest run ({fmt(snapshot["run_at"], short=True)} UTC)', f'{len(drows)} waarden uit de laatste run ({fmt(snapshot["run_at"], nl=True)} UTC)')} ·
<a href='data/data.csv'>{L('Download CSV', 'CSV downloaden')}</a> · <a href='data/latest.json'>JSON</a></span></div>
<p class='small muted' style='margin-top:0'>{L('Everything the tracker collected, one row per value. Values are exactly as on the source (not translated). The search box above filters this table too.',
                                               'Alles wat de tracker heeft verzameld, één rij per waarde. Waarden staan er precies zoals op de bron. Het zoekveld hierboven filtert ook deze tabel.')}</p>
<div class='dwrap'><table class='dt'><thead><tr><th>{L('Company', 'Bedrijf')}</th><th>{L('Source', 'Bron')}</th><th>{L('Field', 'Veld')}</th><th>{L('Value', 'Waarde')}</th><th></th></tr></thead>
<tbody>{data_tr}</tbody></table></div></div>"""

    exec_html = exec_view.render(snapshot, history, cfg, L, H, C, fmt, apps=apps, rank_rows=rank_rows, competitors=competitors,
                                 with_offer=with_offer, fast=fast, gd_onb=gd_onb, type_label=TYPE_LABEL)
    status = (f"<span class='dot'></span>{L(f'All {len(res)} sources working', f'Alle {len(res)} bronnen werken')}" if not broken
              else f"<span class='dot red'></span>{L(f'{len(broken)} of {len(res)} sources broken', f'{len(broken)} van {len(res)} bronnen kapot')}")
    first = history[-1]["run_at"]
    badges = {"index.html#top": f"<span class='chip blue'>{n_key}</span>" if n_key else "",
              "index.html#sources": f"<span class='chip red'>{len(broken)}</span>" if broken else ""}
    nav_html = part1_nav(active="index.html#top", dashboard=True, badges=badges) + part2_nav()
    period = L(f"{fmt(first, short=True)} – {fmt(last['run_at'], short=True)} UTC", f"{fmt(first, nl=True)} – {fmt(last['run_at'], nl=True)} UTC")

    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GoDutch competitor tracker</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Host+Grotesk:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>{CSS}{exec_view.CSS}</style></head><body class="l-en"><div class="app" id="top">
<aside class="side">
<div class="brand"><div class="logo">go<small>dutch</small></div><div class="sub">{L('Competitor', 'Concurrentie')}<br>tracker</div></div>
<nav class="nav">{nav_html}</nav>
<div class="foot">{status}<br>{L('Runs daily at 05:00 PT (14:00 Amsterdam); broken sources are repaired automatically', 'Draait dagelijks om 14:00 (05:00 PT); kapotte bronnen worden automatisch hersteld')}<br>
{L(f"{len(history)} run(s) since {fmt(first, short=True)}", f"{len(history)} run(s) sinds {fmt(first, nl=True)}")}<br>
<a href="{GITHUB}/actions">{L('Run history', 'Run-geschiedenis')} ↗</a></div>
</aside>
<main class="main">
<div class="top"><label class="search">⌕<input id="q" placeholder="Search competitor, offer, change…"><span class="small">CTRL + F</span></label>
<div class="right"><div class="lang" role="group" aria-label="Language"><button class="b-en" onclick="setLang('en')">EN</button><button class="b-nl" onclick="setLang('nl')">NL</button></div>
<a class="pill" href="{GITHUB}">{L('How it works', 'Hoe het werkt')} ↗</a><div class="avatar">G</div>
<div class="who">{L('Prepared for', 'Gemaakt voor')}<b>GoDutch Growth</b></div></div></div>
<div class="head"><h1 id="ptitle">{L('Executive summary', 'Managementsamenvatting')}</h1><span class="pill">{icon("calendar", 14)} {period}</span>
<a class="pill" href="{GITHUB}/actions/workflows/track.yml">↻ {L('Run now', 'Nu draaien')}</a></div>
<p class="langnote">{L('English view: collected text is translated. Switch to NL to see it exactly as on the source.',
                       'Nederlandse weergave: alle verzamelde tekst staat er woord voor woord zoals op de bron (niet vertaald, niet ingekort).')}</p>
<section class="page" data-page="top">{exec_html}</section>
<section class="page" data-page="changes">{changes_card}</section>
<section class="page" data-page="offers">{oo_card}</section>
<section class="page" data-page="ranking"><div class="section">{rank_card}</div></section>
<section class="page" data-page="ads">{ads_card}</section>
<section class="page" data-page="ai">{ai_view.render(snapshot, history, cfg, L, both, fmt)}</section>
<section class="page" data-page="complaints"><div class="grid section" style="grid-template-columns:minmax(0,1fr) minmax(0,2fr)">{complaints_card}{reviews_card}</div></section>
<section class="page" data-page="sources">{sources_card}</section>
<section class="page" data-page="data">{data_card}</section>
<p class="note" style="margin-top:24px">{L("Built for the GoDutch Growth Associate case. Data: public pricing and home pages, comparison sites and official fee PDFs (robots.txt respected), Apple's App Store API. English view: Dutch text translated with Claude and cached.",
                                           "Gemaakt voor de GoDutch Growth Associate-case. Gegevens: openbare prijs- en homepagina’s, vergelijkingssites en officiële tarieven-PDF’s (robots.txt gerespecteerd), de App Store API van Apple. Engelse weergave: Nederlandse tekst vertaald met Claude en opgeslagen.")}</p>
</main></div><script>{JS}</script></body></html>"""
