# Experiment: Competitor switcher search ads

> **Hypothesis:** Allocating incremental Google Search budget to competitor-targeted campaigns that highlight GoDutch’s specific competitive advantages will generate more approved new accounts than allocating the same additional budget to existing generic non-brand search campaigns.

## Test design

Randomly assign comparable geographic markets to control and treatment groups, with equal total advertising budget allocations.

| Campaign | Control | Treatment |
| --- | :---: | :---: |
| Existing brand search | ✓ | ✓ |
| Existing non-brand search | ✓ | ✓ |
| Additional non-brand search budget | ✓ | — |
| Competitor-specific search ads | — | ✓ |
| **Total budget** | Equal | Equal |

This isolates the impact of the budget allocation strategy rather than increased spending alone. Monitor actual spend and adjust for pre-experiment differences between markets.

## Success metrics

- **Primary metric:** Total approved new accounts across all acquisition channels.
- **Guardrail:** 30-day account activation rate must not materially decline relative to the control.*
- **Secondary metrics:** Blended CPA, marginal CPA, CPC and click-to-account conversion rate.

**Activation:** An approved account that demonstrates meaningful financial activity within 30 days of opening, such as receiving funds, making a card payment or completing a bank transfer. Align with GoDutch’s existing definition before launch.

*CAC is a valid guardrail, but it is largely redundant with our primary metric given the equal-budget experimental design.

## Expected effect

**Target a 5–10% increase in approved new accounts** relative to the equally funded control. This is an illustrative ambition rather than a validated forecast. Validate by estimating and comparing the marginal returns of competitor search and generic non-brand search.

<details>
<summary>Where the 5–10% target comes from</summary>

An illustrative example: the same extra budget buys more accounts in competitor search, because its clicks are assumed to be cheaper.

| Illustrative assumptions | Control: Additional non-brand search | Treatment: Competitor search |
| --- | ---: | ---: |
| Existing monthly accounts | 200 | 200 |
| Additional budget | €5,000 | €5,000 |
| Marginal CPC | €3.00 | €2.00 |
| Clicks (budget ÷ CPC) | 1,667 | 2,500 |
| Conversion rate | 2% | 2% |
| Additional accounts | 33 | 50 |
| **Total approved accounts** | **233** | **250** |

**Illustrative growth relative to control: +7.1%**, inside the 5–10% target. (250 ÷ 233.3 − 1: the control's additional accounts are 33.3 before rounding.)

### Rationale and risks

- **Upside:** Diminishing marginal returns on existing campaigns could make competitor search a more effective use of additional budget.
- **Downside:** Existing competitor brand preferences could result in lower conversion rates, offsetting any efficiency gains.

### First-week validation

Validate marginal CPC, conversion rates, available search demand and baseline acquisition volume using internal campaign data and Google Keyword Planner.

</details>

## Duration

Initial **4–6 week pilot**, allowing for campaign ramp-up, weekly seasonality and conversion lag while limiting financial exposure. A business account is a high-consideration product with a longer sales cycle: entrepreneurs compare providers before signing up, so the pilot needs to run longer than a typical search ad test. Allow an additional 30 days after final account approvals to evaluate activation.

The pilot will provide directional evidence, but a fully powered experiment may require a longer duration to show a significant effect.

<details>
<summary>How long a fully powered test would take</summary>

| Weekly approved accounts (both groups combined) | Detect 5% uplift | Detect 10% uplift | Detect 15% uplift |
| ---: | ---: | ---: | ---: |
| 100 | 129 weeks | 33 weeks | 15 weeks |
| 250 | 52 weeks | 14 weeks | 6 weeks |
| 500 | 26 weeks | 7 weeks | 3 weeks |
| 1,000 | 13 weeks | 4 weeks | 2 weeks |
| 2,000 | 7 weeks | 2 weeks | 1 week |

*Estimated test durations are based on a two-sided power calculation assuming 80% power to detect a significant difference, a 5% significance level, a 50/50 treatment-control split.*

</details>

## After the experiment: Decision criteria

Evaluate performance after the pilot is complete and sufficient time has passed for account approvals and 30-day activation measurement.

- **Scale:** Treatment generates more approved accounts, maintains activation rates and acquires customers at a cost that is sustainable for GoDutch. Increase the budget gradually if the results are promising but not yet statistically conclusive.
- **Extend:** Results are promising but insufficient conversion data has been collected. Continue within a predefined time and budget limit.
- **Stop:** Treatment underperforms the control based on sufficient evidence, or the expected commercial upside does not justify further investment.

## First-week validation

Confirm existing competitor advertising activity, keyword search volumes, marginal returns on existing campaigns, historical conversion rates, activation definitions, acceptable CPA, geographic test feasibility and required sample size.

## Why prioritize this opportunity?

Competitor-specific search ads offer the potential to unlock a new, high-intent acquisition audience rather than simply improve conversion within the existing funnel. The strategy is relatively quick to launch, scalable if successful and creates a repeatable mechanism for turning competitive intelligence into customer growth.

*All numerical targets and timelines are planning assumptions, subject to internal validation.*
