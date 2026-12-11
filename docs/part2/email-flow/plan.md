# Email Flow: Upgrade Free customers when Pro pays for itself

**The idea:** an email flow that moves existing Free customers to Pro. It starts only in the month Pro pays for itself for them, based on their own card spend and balance. It then shows where GoDutch stands out, without naming any competitor.

**Status:** an idea. A demo page with a live calculator exists for an earlier, five-email version, but it isn't updated or online yet.

## Connection to the tracker

The tracker's feature comparison shows where GoDutch is ahead of most of the 7 competitors it follows, and those strengths are what the emails stress.

## Why: Free customers can't see when Pro pays for itself

Pro can cost a Free customer less than Free, but nothing tells them when they reach that point.

- **Pro earns money back.** It pays 0.5% cashback on card spend and 2.84% a year on money in Treasury. At about €5,800 a month on the card, or €12,300 in Treasury, that covers its €29 price.

## What I'd build

### 1. A monthly "Pro pays for itself" flag

Once a month, GoDutch works out what Pro would have earned each Free customer over the last 30 days. The flag turns on when that is at least Pro's €29 price. Customers below break-even get no emails, and they join the flow in the first month their numbers pass it.

### 2. Four emails, starting the month the flag turns on

1. **Pro now pays for itself**, the first month the flag turns on: the customer's own numbers for the last 30 days, the euros they would have kept on Pro, and "switch back to Free any month". *Strength: cashback and yield in one plan.*
2. **Why customers choose GoDutch**, a week later if they haven't upgraded: the five strengths below, one line each. *Strengths: all five.*
3. **Reminder**, 30 days after email 1 and only if the flag is still on: the new month's numbers and "this is our last email about it". *Strength: prices that don't jump.*
4. **Monthly summary after upgrading**: what Pro earned them that month, so the upgrade sticks. *Strengths: real people on the phone; your account grows with you.*

### 3. Email 2: GoDutch's strengths, without naming competitors

The tracker shows GoDutch ahead of most of the 7 competitors on these five points. The email states each one positively, without comparing.

| Strength | Tracker evidence (7 competitors) | How the email says it |
| --- | --- | --- |
| Cashback and yield in one plan | Only Finom also pays cashback, and none pairs it with a yield near 2.8% | "On Pro you get money back on every card payment and a return on your balance." |
| 2.84% for as long as you're on Pro | Most pay 0.5–2.5% once their promotions end; bunq advertises up to 3.11% | "2.84% with Treasury, for as long as you're on Pro." |
| Prices that don't jump | 4 have intro prices that rise after 6 or 12 months (Knab, ING, Rabobank, Qonto) | "Your price stays your price: €29 for Pro, now and a year from now." |
| Real people on the phone, day and night | 4 answer only on weekdays or only by chat (Knab, Rabobank, Revolut, Finom); support is the top complaint in competitors' app reviews | "Call us day or night, and a real person answers." |
| Every legal form, any number of directors | Knab refuses VOFs and BVs with more than one director; Rabobank takes them by phone only | "Taking on a partner or starting a holding? Your account grows with you." |

Left out on purpose, because the tracker shows GoDutch behind: App Store rating (last of 8), how fast an account opens, per-transfer fees and deposit protection.

## Sources

- **Tracker:** the [feature comparison](../../features.html) (`tracker/features.json`) and the daily pricing-page readings. [Dashboard](../../index.html)
- **GoDutch's plans:** [godutch.com/en/pricing](https://godutch.com/en/pricing) and the sign-up flow, Dec 2026.
