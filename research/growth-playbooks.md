# How similar business banks grew, and one idea for GoDutch

Research done 10 Dec 2026 (about 25 minutes), with Claude Code (Opus 5.5) and web search. All figures are what the companies or analysts report; I haven't checked them against primary filings. Anything about GoDutch that isn't in the case brief is labelled **assumption**.

Companies looked at: Qonto (FR), Tide (UK), Mercury (US), Relay (US), Shine and Kontist (FR/DE, both now owned by Ageras), Nubank (BR), Wave (US/CA), Monzo and Starling (UK).

---

## 1. Five growth plays that keep coming up

| Play | Who did it | What they did | What it got them |
|---|---|---|---|
| **1. Let partners open the account for the client** | Qonto, Tide, Relay, Mercury, Ageras | Accountants start the sign-up for their client (Qonto: accountants can start the capital deposit for a new company). Relay pays accounting firms $50–300 per client and runs an "Advisor Directory" that sends its own customers who don't have an accountant to partner firms. Tide has a separate landing page and offer for each partner (SeedLegals, NCASS, FounderPass…). | An Ageras job ad for its Dutch business calls the accountant partner network "the single biggest lever on new customer growth in this category". Relay says 64% of businesses that join it still need an accountant. |
| **2. Be there the day the company is born** | Qonto, Shine, Tide | Bundle company formation with the account. In France, a new company must deposit its capital in a bank, so Qonto made that step online. Tide is an authorised Companies House formation agent with the account included. | Qonto says it has helped create 200,000+ companies. Early on, about 10% of new French micro-entrepreneurs registered through Shine. |
| **3. Strike when a competitor stumbles** | Mercury | When Silicon Valley Bank failed (March 2023), Mercury was ready with fast online sign-up. | About $2B in deposits and about 8,700 new customers in a few days; Mercury says 95% were still there 90 days later. |
| **4. Spend the marketing budget on care** | Nubank | Very fast human support (99% of calls answered within 45 seconds, per one analysis), and let word of mouth do the rest. | 80–90% of customers came organically; cost per new customer about $5–7. |
| **5. Show the product before asking for anything** | Mercury, Wave, Monzo | Mercury has a public click-through demo of its app (demo.mercury.com). Wave gives invoicing and accounting away free and earns on payments. Monzo gives sole traders a free tax-filing tool. | Mercury tells of one company that found the demo, signed up and deposited $50M (an anecdote from Mercury's blog). |

**What this means for GoDutch:** play 1 is the one with the most evidence, and it fits GoDutch best. GoDutch already has 100+ partners, and its sign-up flow already asks "How did you discover GoDutch?" with accountant, notary and Chamber of Commerce as answers. It also works *around* the KYC step, which GoDutch can't change.

---

## 2. The idea: "Set up by your accountant" (Klaargezet door je boekhouder)

> **Dropped by Izzy, 10 Dec 2026.** Kept here for reference. The paid-plan idea is in `research/paid-plans.md`.

### What it is
A partner (accountant, bookkeeper or notary) starts the sign-up for their client from the GoDutch partner portal. The client gets an invite where almost everything is already done, and they only do the identity check.

### How it works
1. In the partner portal, the accountant types the client's **KVK number and email**. Nothing else.
2. GoDutch fills in the company details from KVK (it already does this) and suggests a plan.
3. The client gets an email **from their accountant's name**, with:
   - "Your account is 80% ready. [Accountant] has already filled in your company details."
   - the **"What you'll need for the ID check" list for their legal form** (the same checklist as in the KYC package, so it's no extra work);
   - a link that opens a sign-up with the company already filled in. No KVK lookup (that's where Izzy got stuck for ~40 seconds) and no business description to fix.
4. The accountant gets **read access** automatically and a reward once the account is verified.
5. **The loop back:** customers who sign up *without* an accountant see "Find a GoDutch partner accountant" in the app (Relay's Advisor Directory). Partners get clients from GoDutch, so they send more clients to GoDutch.

### Why it's interesting
- **It goes after the KYC drop-off from outside the KYC step.** People arrive prepared (checklist), with a person they trust behind the request, and with less to type before the ID check. GoDutch can't change the KYC step itself, but it can change everything here.
- **It's where Dutch growth is.** In 2025, the number of new businesses fell 10% overall and new ZZP'ers fell 13%, but new BVs rose 21% (Q2 2025, KVK). Every BV has to be set up by a notary, and most have an accountant. That's GoDutch's partner network.
- **It turns a possible enemy into a sales channel.** GoDutch's AI bookkeeping agents could look like a threat to accountants (**assumption**). Sending them clients makes them allies instead.
- **A competitor is assembling this in the Netherlands.** Ageras (owner of Shine and Kontist) renamed Tellow to Shine in NL, bought the Dutch payroll company Employes in 2025, and started as a marketplace that matches businesses with accountants. Shine NL already has a "start your business" page. It isn't a bank in NL yet, but its whole model is "accountants plus banking".

### Test plan (same format as the case asks for)
- **Hypothesis:** clients invited by their accountant finish the identity check more often than people who sign up on their own, because they arrive prepared and trust the person asking.
- **Metric to watch:** verified accounts per 100 invites, and cost per new account (partner reward ÷ verified accounts) compared with paid ads.
- **Guardrail (must not get worse):** activation of the new accounts, meaning the share that makes a first payment within 30 days. Partners could push clients who never use the account.
- **Expected effect (assumption, to check):** if 20 pilot partners each invite 5 clients a month, that's 100 invites a month. If 60% of those get verified, against an assumed 40% for self-serve sign-ups, that's about 20 more accounts a month from the same number of starts. That's small at first. It grows with the number of partners, and each account costs only the reward.
- **How long, and when to stop:** a 6-week pilot with 20 partners from the existing portal, reward €50 per verified account (**assumption**; Relay pays $50–300). Stop early if, after 100 invites, the verification rate is no better than self-serve, or if partners complain about the effort.

### Check in week 1
| Assumption | How to check |
|---|---|
| Partner-referred users already finish KYC more often | Split current KYC completion by the answer to "How did you discover GoDutch?". If accountant and notary sign-ups already do better, the idea is likely to work. **This is the first thing to look at, and the data already exists.** |
| Partners would use it | Call 5 of the most active partners in the portal and show them a mock-up of the invite. |
| The banking-as-a-service provider allows pre-filled sign-ups | Ask the onboarding/compliance team: KVK data can be pre-filled (it already is), but can someone else start the application? |
| Accountants see the AI agents as a threat | Ask the partner manager, and read partner feedback. |
| Rewards are the right size | GoDutch already pays partners once a client passes KYC and deposits €100 (partnerships page). Ask how much it pays, and how many partners referred anyone in the last 3 months. |

### What to show on Friday (small)
- The invite email from the accountant (reuses the KYC checklist).
- A partner landing page such as `godutch.com/partner/<firm-name>` on the test site, Tide style: the firm's name, "Your accountant uses GoDutch", the checklist and the pre-filled sign-up button.

---

### What's public about partner channels (checked 10 Dec 2026)
**Nobody publishes how many clients each accountant refers.** Only GoDutch knows its own numbers, from its partner dashboard. What can be seen from outside:

| Company | What's public | Can the tracker read it automatically? |
|---|---|---|
| **GoDutch** | Partner programme for 4 partner types: accountants and bookkeepers, platforms and networks, VvE (HOA) managers, affiliates. The reward is paid once the client passes the ID check (KYC) **and** deposits €100; the amount isn't public. It already has partner-specific landing pages (TwinQ board, TwinQ administrator, The New Givers). | Yes: the partner pages are listed in godutch.com's sitemap |
| **Qonto** | A public directory of partner accountants: **527 firms in France, 22 in Germany, none in the Netherlands.** | Yes: Qonto has a separate accountant sitemap. If an NL list appears, Qonto is bringing its accountant channel here. |
| **Finom** | Partner programme page for accountants (Dutch materials, Moneybird and Yuki integrations). Its German and Italian pages offer partner clients 3 months free. | No: the site blocks automated visits |
| **Revolut Business** | An "Accounting Partner Program" with a sign-up form. No public list of partners. | No: the site blocks automated visits |
| **Knab** | A bookkeeping package with a page aimed at bookkeepers (/zakelijk/boekhouden/boekhoudprogramma/boekhouders). Not read yet. | Probably: the page is in its sitemap |
| **bunq** | Only accounting software integrations; no accountant programme found. | — |

**This changes the idea slightly:** GoDutch already has the partner programme, the referral link and partner landing pages. So the idea isn't "start a partner channel". It's two additions to the existing one: **pre-filled invites** (the partner types the KVK number) and **sending clients back to partners**.

## 3. Other ideas, one line each
- **Switching moments (Mercury):** ABN AMRO is changing its business fees and renaming its business accounts on 1 Jan 2027, and Knab has been a branch of the Austrian bank BAWAG since 29 Nov 2025. Add competitors' "fee change" pages to the tracker, and have a "switch to GoDutch" email and ad ready to go when a change letter goes out.
- **Referral built on care (Nubank):** GoDutch has no referral reward that you can see, while bunq and Knab pay €50. GoDutch is the only one with 24/7 phone support. Ask for a referral right after a good support call.
- **Public demo (Mercury):** a click-through demo of the GoDutch app before sign-up. It sets expectations and makes the four plans easier to compare than on the mobile tabs.
- **Free AI tax helper (Wave, Monzo):** let ZZP'ers ask GoDutch's AI agent a VAT or tax question without an account, timed for the Q4 VAT deadline (31 Jan) and the income tax return (1 May).

## 4. Add to the tracker
- **Shine NL (formerly Tellow, owned by Ageras):** not tracked yet. Its pages are shine.co/en-nl and shine.co/en-nl/starter. On Friday they might ask you to add a competitor live, and this one would be a good choice.

---

## Sources
- Qonto: [2024 activity report](https://www.lobbyregister.bundestag.de/media/24/01/586158/Qonto_Activity-report_2024_EN.pdf), [capital deposit with your accountant](https://help.qonto.com/en/articles/9038022-do-you-want-to-deposit-your-company-s-capital-qonto-offers-a-simplified-solution-in-partnership-with-your-certified-public-accountant), [TechCrunch 2022](https://techcrunch.com/2022/01/10/business-banking-startup-qonto-raises-552-million-at-5-billion-valuation)
- Tide: [partner landing page (SeedLegals)](https://www.tide.co/partners/seedlegals/cofo/), [company registration offer](https://www.tide.co/register-a-company-ltd75/), [market share](https://www.tide.co/about/)
- Relay: [partner program](https://www.relayfi.com/blog/advisor-partner-program), [Advisor Directory](https://relayfi.com/hc/en-us/articles/23382803094676-Advisor-Directory/)
- Mercury: [Fortune on SVB deposits](https://fortune.com/2023/05/11/mercury-2-billion-deposits/), [Sacra](https://sacra.com/research/mercury), [Designing in the open (demo)](https://mercury.com/blog/designing-in-the-open)
- Shine and Ageras: [TechCrunch 2018 (10% of micro-entrepreneurs)](https://techcrunch.com/2018/09/03/shine-grabs-9-3-million-to-build-a-bank-for-freelancers/), [Ageras buys Employes](https://www.finextra.com/newsarticle/46284/ageras-makes-8th-acquisition-with-payroll-company-employes), [Ageras job ad, NL growth](https://thehub.io/jobs/6aab2d8f1ac1f56bc8db7321), [Shine NL starter page](https://shine.co/en-nl/starter)
- Nubank: [TechCrunch on the IPO filing](https://techcrunch.com/2021/11/01/nubanks-ipo-filing-gives-us-a-peek-into-neobank-economics/), [WhiteSight](https://whitesight.net/inside-nubanks-playbook-for-cost-efficient-hypergrowth/)
- Wave: [tech.co](https://tech.co/accounting-software/wave-invoicing); Monzo: [business features](https://monzo.com/i/business/features)
- Dutch market: [KVK 2025 annual figures](https://www.kvk.nl/en/press/historically-low-growth-in-dutch-business-population-in-2025/), [KVK Q2 2025 (more BVs)](https://www.kvk.nl/pers/kvk-trendrapport-q2-2025-startende-ondernemer-kiest-steeds-vaker-voor-een-bv/), [ABN AMRO fee changes 2027](https://www.abnamro.nl/nl/zakelijk/producten/wijziging-tarieven-en-voorwaarden-2027.html), [Knab is part of BAWAG](https://www.banken.nl/bank/knab/nieuws)
