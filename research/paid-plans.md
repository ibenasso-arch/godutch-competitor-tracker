# Growing paid accounts, not just sign-ups

Research done 10 Dec 2026 (about 20 minutes), with Claude Code (Opus 5.5) and web search. Figures are what the companies report. Anything about GoDutch that isn't in the case brief or our own research is labelled **assumption**.

## 1. What the numbers say
- **Monzo:** **47% of its monthly active business customers pay** for a plan (annual report, 2026). Paid plans: Pro £9 (accounting integrations and tax management) and Team £25 (expense cards, bulk payments). Lite is free.
- **Revolut:** subscription income rose 74% in 2024 and **67% in 2025, to $936M**. The number of paying customers grew 45% and 42%. Revolut credits "enhanced paid tier benefits" (retail and business combined).
- **Typical software conversion rates:**
  - A free plan converts about **3–5%** of users to paid.
  - A "reverse trial" (everyone starts on the paid plan for free, then chooses) converts **4–6%** (good) to **8–12%** (great). That comes from ChartMogul's 2026 report, which says its sample was small.
  - A trial where you enter your card upfront converts 25–35%.

## 2. Six ways similar companies grow paid accounts

| Play | Who | How it works | GoDutch today |
|---|---|---|---|
| **1. Start everyone on a paid plan for free** | Qonto, Mercury, bunq | A 30-day free trial of a paid plan. When it ends, people choose whether to keep it. | Starter (€12) is pre-selected in sign-up. Whether there's a trial is **unknown**. |
| **2. Put the plan's value in euros** | Revolut | Plan pages say what the plan is worth a year (£1,750–2,000). Higher plans get a higher savings rate. | Pro has 0.5% cashback and 2.84% Treasury yield, Max 1% cashback, but nothing tells a customer **what that's worth to them**. |
| **3. Charge for the jobs people have to do anyway** | Monzo, Tide, Mercury | What people pay for is tax, invoicing and bookkeeping tools, not the account itself. Tide also sells add-ons, e.g. Invoice Assistant £5.99. | The tax agent is on Starter and up. Invoices, receipts and integrations have limits per plan. |
| **4. Tie bonuses to paying and using, not to signing up** | Qonto, Knab, ING | Qonto's €250 needed €800 a month in card spend for 3 months. Knab's needs €5,000 paid in. | The top-up bonus is paid after 3 months on a paid plan (good), but the €150 in ads has unclear conditions. |
| **5. Discount for paying yearly** | Mercury (15% off since Aug 2025), Finom (−20%), Qonto (12 months of intro prices with yearly billing) | A year paid upfront means fewer cancellations. | **Unknown** whether GoDutch offers yearly billing. |
| **6. Better support on paid plans** | Mercury (priority support on paid plans since Oct 2026) | Support becomes a reason to pay. | **Don't copy this.** 24/7 human phone support on every plan is GoDutch's strongest point, and "care" is its core value. |

**Two things that stand out at GoDutch:**
- **The fees are the same on every plan** (€0.12 per transfer). At Qonto, Revolut and bunq, higher plans include more free transfers, which nudges busy accounts to upgrade. GoDutch can't use that lever. Its levers are cashback, yield and feature limits.
- **The ads pull people towards the free plan.** One ad says "Je concurrenten betalen voor hun rekening. Jij niet." ("Your competitors pay for their account. You don't."), and the top ad by impressions sells yield. Nothing in the ads says why the paid plans are worth paying for.

---

## 3. The idea: "Pro pays for itself"

> **Built as an email flow (10 Dec):** `docs/part2/emails/`. Five emails, a live calculator, and the test plan. All text and subject lines are in `emails.json`.

Show every customer, in euros, which plan is cheapest **for them** once cashback and yield are counted. Recommend an upgrade only when it really pays. That's Revolut's play 2, made personal and honest, which fits a brand built on care.

### The maths (from GoDutch's published rates)
| Upgrade | Extra cost a month | Pays for itself with cashback alone | …or with Treasury yield alone |
|---|---|---|---|
| Starter → Pro | €17 | €3,400 card spend a month (0.5%) | about €7,200 kept in Treasury (2.84%) |
| Free → Pro | €29 | €5,800 card spend a month | about €12,300 in Treasury |
| Pro → Max | €20 | €4,000 card spend a month (the extra 0.5%) | — (**assumption**: same Treasury rate) |

Example: a BV with €15,000 in Treasury and €2,000 a month on the card earns about €35.50 in yield and €10 in cashback on Pro. That's €45.50 against a €29 plan, so **Pro is cheaper than Free** for them.

### Three places it shows up
1. **Website: a plan picker on the pricing page.** Two sliders, "card spend a month" and "money in the account". It shows the net cost of each plan and recommends one. This also fixes the four plan tabs that are hard to compare on mobile.
2. **Email and in-app: a monthly "your plan check".** Only sent to customers on Free or Starter whose own last month shows Pro would have cost them less: "Last month Pro would have earned you €41.20, €12.20 more than it costs." Customers already on Pro get "Pro earned you €X this month", which helps keep them.
3. **Ads: a concrete break-even line** instead of only "free": "Spend €3,400 a month on the card? Pro costs you nothing."

### Test plan
- **Hypothesis:** customers on Free or Starter upgrade more often when they see, in euros and from their own numbers, that a higher plan costs them less.
- **Metric to watch:** upgrades per 1,000 eligible customers, compared with a group that doesn't get the message (50/50 split), and extra monthly plan revenue.
- **Guardrail:** downgrades and cancellations within 60 days of upgrading, plus complaints. Upgrades that people regret would damage trust.
- **Expected effect (assumption):** say 10% of the 27,500 active users (2,750) are on Free or Starter and would come out ahead on Pro. If 10% of them upgrade after seeing their numbers, that's about 275 upgrades, or about €4,700 more plan revenue a month at €17 each. Showing people their own numbers should beat the 3–5% a free plan usually converts.
- **How long, and when to stop:** 8 weeks, with a first look at week 4. Stop if 60-day downgrades among upgraders are above the normal rate, if complaints rise, or if there's no lift by week 4.

### Check in week 1
| Assumption | How to check |
|---|---|
| Treasury yield is only on Pro and Max, and cashback is as published | Pricing page and the product team |
| A meaningful number of Free and Starter customers would come out ahead on Pro | Data: card spend and balances per customer, by plan. This sizes the whole idea. |
| Prices are excluding VAT, and the yield can be shown as a figure | Pricing page; check the yield wording with compliance, since Treasury is a fund and the yield isn't guaranteed |
| GoDutch has (or could add) a trial or yearly billing | Product and finance teams |
| Current plan mix and upgrade rate | Data: share of active accounts on each plan, and upgrades per month |

### In the tracker
No new build is needed. The tracker already watches every competitor's pricing page daily, so new trials, intro prices, yearly discounts and plan changes show up under "what changed".

---

## Sources
- Monzo: [annual report 2026](https://monzo.com/annual-report/2026), [Express & Star on paying subscribers](https://www.expressandstar.com/uk-news/monzo-annual-profit-surges-as-paying-subscribers-boost-digital-bank-5694749)
- Revolut: [2025 results](https://www.revolut.com/en-AT/news/revolut_reports_record_profit_of_2_3bn_for_2025_as_revenue_surges_to_6bn/), [2024 results](https://www.revolut.com/en-LT/news/record_growth_and_diverse_product_offering_drive_revolut_to_1_4bn_profit_in_2024/), [plan comparison](https://www.revolut.com/en-GB/our-pricing-plans/)
- Mercury: [pricing plans and trial](https://support.mercury.com/hc/en-us/articles/28769703794580-Mercury-pricing-plans), [release notes, paid plans](https://mercury.com/releases?category=Paid+Plans), [priority support added](https://pricingsaas.com/news/article/mercury-adds-free-priority-support-to-its-plus-and-pro-plans)
- Qonto: [pricing](https://qonto.com/en-nl/pricing?select-toggle=solo), [subscription costs and trial](https://support-nl.qonto.com/hc/en-us/articles/37257283895185)
- Tide: [paid plans](https://www.tide.co/help-centre/get-more-done-with-a-paid-plan/), [Sacra](https://sacra.com/research/tide)
- Conversion benchmarks: [ChartMogul conversion report](https://chartmogul.com/reports/saas-conversion-report/), [Userpilot on reverse trials](https://userpilot.com/blog/freemium-to-premium)
- GoDutch and competitor plans and bonuses: `research/feature-comparison.md`, `research/part2-inputs.md`

---

## 4. More upgrade email flows that use the tracker (10 Dec 2026)

Each flow pairs something the tracker sees at competitors with something GoDutch knows about its own customer. GoDutch plan facts are from the feature comparison (`tracker/features.json`).

### Already built: "Pro pays for itself" (`docs/part2/emails/`)
- **Tracker:** competitors are fighting over business balances. bunq advertises 3.11%, Finom 5% for 5 months, Qonto up to 2.5% (tracker run of 10 Dec).
- **The gap:** GoDutch's 2.84% Treasury yield is only on Pro and Max, so a Free customer with a big balance earns 0% while seeing those ads.
- **Not wired in yet:** reading the rates from the tracker's latest run, and a trigger that fires when a competitor advertises more than Treasury pays.

### A. "Your other bank is getting more expensive": make GoDutch the main account
- **Tracker:** daily change detection on competitors' pricing pages and fee documents (the ING and Revolut fee PDFs; the Knab, Qonto, Rabobank and bunq pricing pages). A recorded price or fee rise is the trigger. ABN AMRO changes its business fees on 1 Jan 2027 but isn't tracked yet: add it as a source.
- **GoDutch data:** the account customers top up from shows their other bank, because a Dutch IBAN contains the bank code (INGB, RABO, ABNA, KNAB, BUNQ).
- **Who gets it:** Free customers who top up from the bank whose fees just went up.
- **What it says:** "Your other bank gets more expensive on 1 January", with the real change from the tracker. Then what running their business on GoDutch would cost (Starter €12: physical card, Tax agent, 5 IBANs, no inactivity fee), and a short switching checklist.
- **Upgrade lever:** a main account needs Starter or Pro. **Assumption:** many Free accounts are second accounts.
- **Metric:** upgrades in the targeted group compared with a holdout, and the share of incoming payments that land at GoDutch (a sign it's now the main account).
- **Check first:** whether using top-up IBANs for marketing passes a GDPR legitimate-interest check.

### B. January: the only sign-up bonus around
- **Tracker:** every competitor bonus ends in December (Knab 31 Dec, ING 31 Dec, Rabobank 20 Dec; Qonto's ended 20 Nov). The tracker keeps watching the offer lines and ads; if a competitor starts a January bonus, the email changes.
- **Who gets it:** Free customers who used their account in the last 30 days.
- **Upgrade lever:** GoDutch's top-up bonus, paid after 3 months on a paid plan. The copy should say plainly what's needed, because the tracker shows competitors' bonuses are hard to get (€5,000 paid in at Knab, €800 a month on the card for 3 months at Qonto, €500 plus a claim form at ING).
- **Blocked until:** the bonus conditions are confirmed (see TODO).
- **Guardrail:** downgrades in month 4, right after the bonus is paid.

### C. "You've hit your limit"
- **Tracker (feature comparison):** Qonto gives unlimited invoices and unlimited read-only accountant access on every plan. GoDutch allows 3 / 10 / 50 invoices a month and 1 / 5 / 10 accountant logins, depending on the plan (**check** which plan has which limit). The moment a customer hits a GoDutch limit is the moment Qonto looks better.
- **Trigger:** a customer reaches their invoice, receipt-scan, IBAN or accountant-access limit.
- **What it says:** "You've sent your 3 invoices this month. Here are 3 more from us, this month only", then what Starter includes. That copies Qonto partly without giving everything away.
- **Metric:** upgrades within 14 days of hitting a limit. **Guardrail:** customers who hit a limit and then close their account.

### D. VAT deadline (lighter link to the tracker)
- **Tracker:** Knab, Qonto and ING ("Automatisch Btw Sparen") all market automatic VAT saving. GoDutch's Tax agent is on Starter and up.
- **Trigger:** 3 weeks before each quarterly VAT deadline (next: 31 Jan 2027, for Q4).
- **What it says:** an estimate of the VAT on their incoming payments this quarter (**assumption:** 21% rate, VAT-registered), and how Starter's Tax agent puts it aside automatically.

---

## 5. Rule for emails, and the strengths to stress (10 Dec 2026)

**Rule (Izzy):** customer emails never name or hint at competitors (no "other banks", no "your other bank", no "unlike teaser rates", no rankings), so they don't give anyone the idea of leaving. Tracker data works behind the scenes: it decides **who** gets an email, **when** it goes out, and **which GoDutch strengths** it stresses. Competitor names stay in ads and the write-up.

**Change to flow A:** keep the trigger (the tracker sees a price or fee rise at the bank a customer tops up from), but the email doesn't mention that bank. It says "Make GoDutch your main business account" and shows what Starter adds.

### Where the tracker shows GoDutch ahead of most competitors (feature comparison, 9–10 Dec)
| Strength | Tracker evidence (out of 7 competitors) | How to say it in an email, without comparing | Fits |
|---|---|---|---|
| **Cashback and yield in one plan** | Only Finom also pays cashback (5 have none, bunq unknown). No one else pairs cashback with a ~2.8% yield. | "Met Pro krijg je geld terug op elke kaartbetaling én rendement op je saldo." ("On Pro you get money back on every card payment and a return on your balance.") | Pro pays for itself (all emails) |
| **Treasury 2.84%, not a short promotion** | Ongoing flexible rates elsewhere are 0.5–1.75% (Knab, Qonto after its promo, Revolut, Finom, Rabobank, ING). **Not ahead of bunq**, which advertises up to 3.11%. | "2,84% rendement met Treasury, zolang je Pro hebt." ("2.84% with Treasury, for as long as you're on Pro.") State the risk: it's a fund. | Pro pays for itself |
| **Prices that don't jump** | 4 of 7 have intro prices that rise later: Knab, ING and Rabobank after 6 months, Qonto after 12. | "Je prijs blijft je prijs. €29 voor Pro, nu en over een jaar." ("Your price stays your price: €29 for Pro, now and a year from now.") | Upgrade emails (3, 4); January bonus (B) |
| **Real people on the phone, day and night** | Knab and Rabobank answer on weekdays only, Revolut and Finom by chat only. Support is the top complaint in competitors' app reviews. | "Bel ons, dag en nacht. Je krijgt meteen een mens aan de lijn." ("Call us day or night, and a real person answers straight away.") Already in email 2. | Every email's sign-off |
| **Every legal form, any number of directors** | Knab refuses VOFs and BVs with more than one director, Rabobank handles them by phone only, and bunq only from Core. | "Neem je een compagnon aan, of start je een holding? Je rekening groeit mee." ("Taking on a partner, or starting a holding? Your account grows with you.") | A new trigger: a KVK change (new director, partner or holding) |

### Don't stress these (the tracker shows GoDutch behind)
- **App Store rating:** last of 8.
- **Speed of opening:** competitors say "5 minutes"; GoDutch says 1 working day.
- **Deposit protection:** funds sit with Swan, not in the deposit guarantee scheme. Never write "protected up to €100,000".
- **Per-transfer cost:** €0.12 on every plan, while most competitors include free transfers.
- **Savings rate against bunq's 3.11%.**
- **Credit card:** GoDutch has none.
