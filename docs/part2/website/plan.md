# Website: Increase AI Share of Voice

**The idea:** rewrite godutch.com/en/pricing and the Dutch page, godutch.com/prijzen, so that when an entrepreneur asks an AI "which business account should I pick?", the answer names GoDutch and gets its prices right.

**Status:** an idea, not built.

## Connection to the tracker

The tracker found this gap: its daily Otterly.AI readings show GoDutch named in fewer AI answers than any competitor, even though AI tools already cite godutch.com.

## Why: AI tools rarely recommend GoDutch

GoDutch is named in fewer AI answers about Dutch business accounts than any of the 7 competitors the tracker follows.

```chart
{
  "title": "Share of AI answers that name each account (%)",
  "rows": [["bunq", 63], ["ING", 61], ["Qonto", 59], ["Rabobank", 57], ["Knab", 52], ["Finom", 47], ["Revolut Business", 44], ["GoDutch", 43]],
  "highlight": "GoDutch",
  "average_label": "Competitor average",
  "caption": "Otterly.AI, read by the competitor tracker · 15 prompts, Netherlands, 4–10 Dec 2026"
}
```

- **On share of voice** (all mentions counted), GoDutch is #7 of 8: 10%, against bunq's 15%.
- **AI tools already read godutch.com.** It's the 2nd most-cited website in those answers: 40 citations, behind qonto.com (51). *Assumption:* what's missing is a short, clear answer on the page that an AI tool can lift and repeat.
- **The pricing page is where the facts live.** Price is the first thing people compare and AI platforms are looking for verifiable facts to show users.
- **When AI answers do mention GoDutch, they're positive.** GoDutch is #2 of 8 on sentiment. The problem is being mentioned, not how it's described.

## What's already in place (checked 10 Dec)

The technical advice in the research is mostly done already, so I wouldn't spend time there:

- **Crawlers aren't blocked:** robots.txt allows every crawler and names GPTBot and OAI-SearchBot (OpenAI's crawlers).
- **There's an llms.txt** (a summary of the site for AI tools).
- **Structured data exists:** the pricing page tells search engines, in code, about the company, the 10 FAQ questions and each plan with its price.

The gap is the words on the page.

## What I'd change

### 1. A "GoDutch pricing in short" block under the four plan cards

Today the key costs are spread over the plan cards, a long fee table, footnotes and the FAQ. The €5 inactivity fee on Free only shows up in the fee table and one FAQ answer. Proposed block, written so every line still makes sense when it's copied on its own:

> **GoDutch pricing in short** (checked [date])
>
> - **Plans:** GoDutch has four plans: Free €0, Starter €12, Pro €29 and Max €49 a month, excluding VAT. Foundations, associations and owners' associations (VvE) pay 0% VAT.
> - **Transfers:** every GoDutch plan charges €0.12 per SEPA transfer, instant or regular. No setup costs.
> - **Free plan:** for a sole proprietorship (eenmanszaak), BV or VOF, for as long as you like. GoDutch charges €5 in any calendar month without transactions.
> - **Cards:** Free includes 1 virtual Mastercard. A physical card comes with Starter.
> - **Cashback:** 0.5% on Pro and 1% on Max, with no cap, paid every quarter.
> - **Treasury:** available from Pro in euros; Max adds US dollars and pounds. Treasury invests your balance in a fund. It isn't a savings account, and returns aren't guaranteed.
> - **Opening an account:** [one speed promise] · you need your KVK number and a passport or ID card.

### 2. Explain every acronym, once

The page uses a lot of terms a freelancer won't know, and an AI tool can't explain them for GoDutch:

- **Banking terms:** IBAN, SEPA, PSD2, and "KYC, KYB, AML" as a feature row.
- **Treasury note:** UCITS, AMF, SICAV, KID.
- **Dutch business types:** BV, VOF, NV, CV, maatschap.

Explain each one in brackets the first time it appears or add a short glossary at the bottom of the page (draft in the appendix).

### 3. FAQ: say "GoDutch", and link every answer to its proof

An AI tool lifts one answer out of the page. If the answer says "you" or "we", the brand is lost.

| Today | Proposed |
| --- | --- |
| "Yes, you can move to a different plan at any time. You keep the same account; only the features and limits change with your new plan." | "Yes. GoDutch customers can switch between Free, Starter, Pro and Max at any time in the app. The account and IBAN stay the same. [Compare the plans]" |
| "A SEPA transfer costs €0.12 on every plan, both instant and regular." | "A SEPA transfer costs €0.12 on every GoDutch plan, instant or regular. [Full fee overview (PDF)]" |
| "We have a fair use policy on our products and services." | Say what the policy covers in one sentence, name GoDutch, and link to it. |

Every answer should point to the page that backs it up: the fee PDF, the business account page, the Treasury page.

**Add the questions people ask AI tools,** answered in GoDutch's own words:

- "Which business types can open a GoDutch account?" This is a real strength: GoDutch takes every legal form online. Knab refuses VOFs and BVs with more than one director, and Rabobank sends them to the phone.
- "How long does it take to open a GoDutch account, and what do I need?"
- "Is GoDutch a bank?" AI tools will answer this anyway, so the answer should come from GoDutch. Compliance writes it.
- "How does GoDutch compare with bunq, Knab and Qonto?"

### 4. A comparison table with a date on it (the "beat it" part)

Add "How GoDutch compares", with the facts per business type and a "checked on" date with sources:

- cheapest plan with a card;
- whether a Free plan exists for a BV or VOF;
- which legal forms can open online;
- transfer fees;
- 24/7 human support;
- year-1 cost.

The data already exists in the tracker's feature comparison. The tracker logs competitor price changes every day, so each change is the cue to update the table.

GoDutch doesn't win every row: it's #3 of 8 on year-1 cost for a sole proprietorship. I'd still publish it:

- a fair, dated table is exactly what AI tools and comparison sites quote;
- an honest table fits "care";
- the table leads with the rows GoDutch wins: Free for BVs and VOFs, every legal form online, real people 24/7.

### What the page alone won't fix

After godutch.com, the sites AI tools cite most are boekhouder.nl, zakelijkbankieren.nl, bank.nl and onderneming.nl. GoDutch holds none of the featured spots on Bank.nl's lists. The same facts need to reach those sites, which is a separate piece of work.

## Appendix: draft glossary

- **IBAN:** your account number, used for payments across Europe.
- **SEPA:** the European payments area (the EU plus a few other countries), where euro transfers work the same way as at home.
- **KYC (Know Your Customer):** the identity check every bank and payment provider must do on the person opening the account.
- **KYB (Know Your Business):** the same check for the company: who owns and controls it, and what it does.
- **AML (anti-money laundering):** the rules that make KYC and KYB compulsory. In the Netherlands, this is the Wwft law.
- **PSD2 / Open Banking:** the EU law that lets you connect other apps to your account, with your permission.
- **UCITS:** a type of investment fund regulated under EU rules.
- **SICAV:** the legal form of the fund behind Treasury (an investment company whose shares can be bought and sold every day).
- **AMF:** France's financial markets regulator, which approved the fund.
- **KID (Key Information Document):** a short, standard summary of an investment product that EU law requires.
- **KVK number:** your registration number at the Dutch Chamber of Commerce (Kamer van Koophandel).
- **Business types:** eenmanszaak (sole proprietorship), BV (private limited company), NV (public limited company), VOF (general partnership), CV (limited partnership), maatschap (professional partnership), stichting (foundation), vereniging (association), VvE (owners' association of an apartment building).

## Sources

- **Tracker:** Otterly.AI share of voice and most-cited sites (4–10 Dec 2026), the feature comparison, and the AI questions in `tracker/config.json`. [Dashboard](../../index.html)
- **GoDutch's pages, read on 10 Dec 2026:** [godutch.com/en/pricing](https://godutch.com/en/pricing), [godutch.com/prijzen](https://godutch.com/prijzen), [robots.txt](https://godutch.com/robots.txt), [llms.txt](https://godutch.com/llms.txt) and the pricing page's structured data.
- **Otterly.AI:** page recommendations specifically for godutch.com/en/pricing.
- **General research on AI visibility:** [Inc.](https://www.inc.com/john-hall/seo-isnt-enough-anymore-heres-how-to-make-your-brand-ai-visible/91290610), [Harvard Business Review](https://hbr.org/2026/06/how-to-get-ai-to-surface-your-brand), [Yoast](https://yoast.com/improve-ai-brand-visibility/), [YouTube talk](https://www.youtube.com/watch?v=vMC_7ekv3Oo&t=40)
