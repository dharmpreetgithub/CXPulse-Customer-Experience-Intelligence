# Methodology

## Data model

| Table | One row per | Used for |
|---|---|---|
| `mart_orders` | order | every KPI |
| `mart_order_sellers` | order and seller | seller scorecard |
| `mart_order_items` | item | building the other two |
| `model_features` | delivered order | delivery-risk model |

- **Reviews:** 551 extra review rows exist. The latest answered review per order is kept.
- **Main category and seller:** taken from the most expensive item in the order.
- **Customers:** `customer_id` changes with every order, so repeat purchase uses `customer_unique_id`.
- **Location:** the million geolocation rows are reduced to one median point per zip prefix. Distance is great-circle.
- **Seller scorecard limit:** the source has one delivery date and one review per order, so on split orders both count for every seller involved.

The checks and their results are in `reports/data_quality.csv`.

## Late delivery

An order is late when its delivery date is a later calendar day than its promised date. Only delivered orders can be late or on time. Undelivered orders are tracked by the non-delivery rate.

## Root cause analysis

**Raw gap:** negative rate with the factor minus negative rate without it.

**Adjusted gap:** a logistic regression predicts a negative review from all factors together plus category, region and month. For the affected orders, the factor is then switched off and the average change in predicted probability is reported. Odds ratios with 95% intervals are in `reports/effects.csv`.

**Reading it:** seller late handoff has a raw gap of 12 points and an adjusted gap of 3. Most of its link to bad reviews runs through late delivery. Because lateness is itself a result of a late handoff, the adjusted figure is the part *not* explained by lateness, not the full effect.

**Not controlled:** carrier, stock, product quality, customer temperament, and anything else not in the data.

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

## Simulator

- Avoided negatives = orders fixed x gap x assumed causal share. The default share is 50% because gaps are associations.
- Late-order levers multiply, so one late order cannot be prevented twice. The seller lever counts on-time orders only.
- The late gap is the national adjusted figure, applied to whatever selection is active.
- The undelivered and seller gaps are raw, not adjusted.
- No money values are produced.
