# Methodology

## Data model

| Table | One row per | Used for |
|---|---|---|
| `mart_orders` | order | every KPI |
| `mart_order_sellers` | order and seller | seller scorecard |
| `mart_order_items` | item | building the other two |
| `model_features` | delivered order | delivery-risk model |
| `recovery_features` | order at its service checkpoint | service-recovery model |

- **Reviews:** 551 extra review rows exist. The latest answered review per order is kept.
- **Main category and seller:** taken from the most expensive item in the order.
- **Customers:** `customer_id` changes with every order, so repeat purchase uses `customer_unique_id`.
- **Location:** the million geolocation rows are reduced to one median point per zip prefix. Distance is great-circle.
- **Seller scorecard limit:** the source has one delivery date and one review per order, so on split orders both count for every seller involved.

The checks and their results are in `reports/data_quality.csv`.

## SQL layer

The numbered files build tables; `sql/analysis/` holds queries that only read them. `warehouse.query(con, name)` runs any of them.

| Technique | Where |
|---|---|
| Point-in-time history with `ASOF JOIN` | `03_model_features.sql` |
| Funnel with conditional aggregates, `LAG` and `FIRST_VALUE` | `12_journey_funnel.sql` |
| Cohort retention with a generated month grid, so "nobody returned" differs from "not yet known" | `13_cohort_retention.sql` |
| Control chart with a named rolling window | `15_weekly_control.sql` |
| Pareto with running totals | `16_seller_pareto.sql` |
| Longest run of bad months (gaps and islands) | `17_state_persistence.sql` |
| Quintiles with `NTILE` | `08_customer_rfm.sql`, `11_freight_and_value_bands.sql` |

Weekly control limits and KPIs are calculated in both SQL and Python, and tests check that they agree.

## Late delivery

An order is late when its delivery date is a later calendar day than its promised date. Only delivered orders can be late or on time. Undelivered orders are tracked by the non-delivery rate.

## Root cause analysis

**Raw gap:** negative rate with the factor minus negative rate without it.

**Adjusted gap:** a logistic regression predicts a negative review from all factors together plus category, region and month. For the affected orders, the factor is then switched off and the average change in predicted probability is reported. Odds ratios with 95% intervals are in `reports/effects.csv`.

**Reading it:** seller late handoff has a raw gap of 12 points and an adjusted gap of 3. Most of its link to bad reviews runs through late delivery. Because lateness is itself a result of a late handoff, the adjusted figure is the part *not* explained by lateness, not the full effect.

**Not controlled:** carrier, stock, product quality, customer temperament, and anything else not in the data.

## Automated insights

**What counts as a change:** two full-month periods are compared with a two-proportion test. The four KPI tests are adjusted together (Benjamini-Hochberg, 5%). A KPI that could have moved by chance is not reported.

**Who caused it:** for each segment, with share of orders *w* and rate *r* before (0) and after (1):

- rate effect = average *w* x (r1 - r0)
- mix effect = (w1 - w0) x (average *r* - average overall rate)

The effects of all segments add up exactly to the KPI change. The segment named is the one whose share of the change most exceeds its share of orders, because a large segment always moves the total most.

**Unusual weeks:** a week is flagged when it is three standard errors from its trailing eight-week mean. The error adds normal week-to-week variance to sampling error. Without the first part, busy weeks would be flagged constantly.

**Emerging risks:** states, categories and sellers with 100+ orders in both periods, tested together with the same adjustment.

## Investigation

- **Breakdown:** each segment against all other orders in the selection, with a 95% Newcombe interval and adjusted p-values. *Excess* is events above what the average rate would give, so all segments sum to zero.
- **Worst combinations:** pairs of factors with 150+ orders must be worse than average, and at least 2 points worse than either factor alone, on orders before February 2018. They are then re-measured on later orders and kept only if still reliably worse.
- **Seller benchmark:** a logistic regression on category, region, month, basket type and order value gives the negative reviews an average seller would get on the same orders. *Actual / expected* has an exact Poisson interval. Delivered orders only.
- **Persistent regions:** months in which a state's late rate beat the network's, and its longest unbroken run.

A segment can look different here and in the watchlist. The watchlist compares raw rates with the network; the benchmark removes order mix. The second is fairer for judging a seller, the first shows where complaints are.

## Customer journey

Five frictions are measured: payment over 24 hours, a missed shipping limit, more than 14 days with the carrier, a missed promise, and several sellers. The 24-hour and 14-day cut-offs are judgements, set near the slowest fifth of orders. Frictions overlap by design: a long transit often ends in a missed promise, which is why the page also shows the negative rate for orders that arrived on time anyway.

## Customers

- **Returning** means a new order more than 24 hours after the first. Orders closer together are one shopping trip.
- **Fair windows:** the 180-day comparison uses first orders from January 2017 to February 2018, so every customer has the full window.
- **Adjusted link with returning:** one logistic regression per factor, with category, region, month and order value. A bad review is partly a result of lateness, so the two are not put in the same model.

## Problem priority score

Each measure is divided by the largest value in its list, then weighted:

`40% excess negatives + 25% severity + 20% frequency + 15% order value touched`

- *Severity* is the gap in negative rate against comparable orders.
- *Excess negatives* is affected reviewed orders multiplied by severity.
- *Order value* is exposure, not money lost.

The weights are a judgement. The dashboard shows how often each problem ranks first under 2,000 random weightings. Problems overlap, so their counts must not be added.

What goes wrong ("Problem") and where it concentrates ("Hotspot") are ranked separately because they are different kinds of thing.

## Segments

- **Sellers** (30+ orders): *Watchlist* if the lower 95% bound of the negative rate is above the network average. *Dispatch risk* if the same holds for late handoffs. *Star* if negative reviews are reliably below average and handoffs are at or better than average. *Core* otherwise.
- **States and categories:** same interval rule. Categories use only on-time, single-seller orders, which removes most delivery effects.
- **Persistence check:** groups flagged on data before February 2018 are measured on later orders, because in-sample gaps for groups chosen on their outcome are flattering.
- **Customers:** RFM with recency and spend in fifths. Frequency is a yes/no flag because about 3% of customers order twice. Clustering was left out: with almost no variation in frequency it would mostly redraw the recency and spend bands.

## Delivery-risk model

**Prediction point:** checkout. Actual shipping, delivery and review data for the order is never used.

**History features:** a past order counts only once its outcome was known, which is the day after delivery if on time, or the day after the promised date if late. This uses DuckDB `ASOF JOIN` in `sql/03_model_features.sql`. A test recounts it by brute force.

**Split**

| Set | Orders | Purpose |
|---|---|---|
| Train | 50,356 with a promised date before 1 March 2018 | Fit |
| Validation | 13,801 bought in March-April 2018 | Choose the model and cut-off |
| Refit | 65,490 with a promised date before 1 May 2018 | Final fit |
| Test | 25,352 bought in May-August 2018 | Final score |

Cutting on the promised date means every training outcome was already known, without removing late orders selectively.

**Selection rule:** highest ROC-AUC on validation. LightGBM had the better PR-AUC there (0.260 against 0.234), so another rule could have chosen it. It scored lower on the test months. Test scores for all three models were seen during development, but the choice rests on validation alone.

**Cut-off:** the cut-off that maximised F1 on validation flags 60% of test orders, because the late rate fell from 11.8% to 4.4%. The recommended policy is therefore the riskiest 10% by rank.

**Reference point:** ranking orders by their state's recent late rate alone gives a test ROC-AUC of 0.503.

### Stress tests

- **Backtest:** for each month from July 2017 to August 2018, the model is refitted on orders promised before that month and scored on that month's purchases.
- **Imbalance:** balanced weights are compared with none on the validation months. ROC-AUC, PR-AUC and calibration error are reported.
- **Calibration:** the log-odds are shifted so that predictions match the late rate of orders promised in the last 30 or 60 days. The method is chosen by Brier score on July 2017 to April 2018, then checked on later months. No adjustment won. The 30-day version did better afterwards, but that could not have been known.

These months overlap with the validation and test periods, so the backtest shows stability. It is not new unseen evidence.

## Service-recovery model

**Prediction point:** the delivery day, or the day after the promised date if the order has not arrived. Orders already reviewed by then are left out. Cancelled orders are left out because the data has no cancellation date.

**Training rows:** checkpoint at least 30 days before the cut-off, by which time over 99% of reviews had been answered.

**Past negative rates** of sellers and categories come from other training rows (five folds). A first version left out only the row itself. That leaked the answer to the tree model, whose validation ROC-AUC was 0.71 against 0.84 after the fix. A test now guards against it.

**Result, May-August 2018**

| Method | ROC-AUC | PR-AUC | Precision, top 10% | Recall, top 10% |
|---|---|---|---|---|
| LightGBM (chosen on validation) | 0.745 | 0.406 | 0.460 | 0.405 |
| Logistic regression | 0.742 | 0.387 | 0.454 | 0.400 |
| Simple rule, no model | 0.698 | 0.302 | 0.450 | 0.397 |

At 10% the model finds 0.8 points more negative reviews than the rule (95% interval 0.1 to 1.8). That does not justify running a model.

## Priority matrix

Each recommendation gets 1-5 for impact, scale, urgency and actionability. Impact counts twice. Cut-offs are in `src/cxpulse/prioritise.py`.

- *Impact:* negative reviews above the rate of comparable orders.
- *Scale:* share of orders affected.
- *Urgency:* frequency in the last three full months against the whole period.
- *Actionability:* a judgement, with its reason shown.

P1 needs impact of 4 or more and actionability of 3 or more. This replaced hand-set labels, and it moved the seller plan up to P1, the São Paulo to Rio lane down to P2 (it needs a carrier contract) and the category audit up to P2.

The matrix ranks actions. The problem priority score above ranks problems. They answer different questions.

## Experiments

- **Sample size:** two-sided test of two proportions at 5% significance.
- **Baselines and volumes:** March-August 2018, or May-August for the risk model.
- **Tests by seller:** orders of one seller are alike. The intra-cluster correlation is 0.10, which multiplies the orders needed by about 28. This is approximate, because cluster size changes with test length.
- **Reading a result:** the 50/50 split is checked first. A broken split makes the result unusable whatever the p-value.

## Simulator

- Avoided negatives = orders fixed x gap x assumed causal share. The default share is 50% because gaps are associations.
- Late-order levers multiply, so one late order cannot be prevented twice. The seller lever counts on-time orders only.
- The late gap is the national adjusted figure, applied to whatever selection is active.
- The undelivered and seller gaps are raw, not adjusted.
- The regional lever removes part of the late orders that weak states have above the rate of other states. It is applied before the general late lever, so they do not double count. The category lever excludes watchlist sellers for the same reason.
- *Sensitivity* halves each assumption, then raises it by half, one at a time.
- *Same effort* fixes the same share of each problem, one option at a time. The risk model must handle far more orders than it fixes.
- No money values are produced.
