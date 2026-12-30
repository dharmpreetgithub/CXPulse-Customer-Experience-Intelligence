# Model card

CXPulse contains two models. Neither is recommended for costly or automatic decisions.

| | Late-delivery risk | Service recovery |
|---|---|---|
| Question | Will this order arrive after its promised date? | Will this customer leave a 1-2 star review? |
| When it scores | At checkout | On delivery day, or the day after a missed promise |
| Chosen model | Logistic regression | LightGBM |
| ROC-AUC, May-August 2018 | 0.696 | 0.745 |
| Recommended use | Ranking orders for cheap actions, in a pilot | **Use the simple rule instead** |
| Code | `src/cxpulse/model.py` | `src/cxpulse/recovery.py` |

Data: Olist orders from January 2017 to August 2018. See the [data dictionary](DATA_DICTIONARY.md).

## Model 1: late-delivery risk

### Intended use

Rank orders at checkout so that a team can take a low-cost step on the riskiest 10%, such as an early carrier check. Measure the effect against a control group.

**Do not use it to:**
- refuse or cancel orders
- penalise a seller or a region
- predict customer dissatisfaction
- quote a probability to a customer

### Inputs

19 facts known at checkout: promised days, distance, same-state flag, item value, freight, freight ratio, weight, volume, items, sellers, payment by boleto, day, hour, the seller's recent workload, and past late rates of the seller, the state and the network.

**Prediction point:** checkout. Actual shipping, delivery and review data for the order is never used.

**History features:** a past order counts only once its outcome was known, which is the day after delivery if on time, or the day after the promised date if late. This uses DuckDB `ASOF JOIN` in `sql/03_model_features.sql`. A test recounts it by brute force.

### Data split

| Set | Orders | Purpose |
|---|---|---|
| Train | 50,356 with a promised date before 1 March 2018 | Fit |
| Validation | 13,801 bought in March-April 2018 | Choose the model and cut-off |
| Refit | 65,490 with a promised date before 1 May 2018 | Final fit |
| Test | 25,352 bought in May-August 2018, 1,115 late | Final score |

Cutting on the promised date means every training outcome was already known, without removing late orders selectively.

### Results

| Model | ROC-AUC, validation | ROC-AUC, test | PR-AUC, test | Precision, top 10% | Recall, top 10% | F1, top 10% |
|---|---|---|---|---|---|---|
| **Logistic regression** | **0.731** | **0.696** | **0.095** | **0.113** | **0.257** | **0.157** |
| LightGBM | 0.708 | 0.592 | 0.073 | 0.089 | 0.202 | 0.123 |
| Random forest | 0.661 | 0.578 | 0.070 | 0.079 | 0.179 | 0.110 |
| State's recent late rate, no model | | 0.503 | | | 0.166 | |

Precision, recall and F1 are test results. The 95% bootstrap interval for the winner's test ROC-AUC is 0.682 to 0.710.

In counts, the riskiest 10% is 2,535 orders. 286 of them were late, out of 1,115 late orders in total. The other 2,249 were on time.

**Selection rule:** highest ROC-AUC on validation. LightGBM had the better PR-AUC there (0.260 against 0.234), so another rule could have chosen it. Test scores for all three models were seen during development, but the choice rests on validation alone.

**Cut-off:** the cut-off that maximised F1 on validation flags 60% of test orders, because the late rate fell from 11.8% to 4.4%. The recommended policy is therefore the riskiest 10% by rank.

### Stress tests

- **Monthly backtest:** for each month from July 2017 to August 2018, the model is refitted on orders promised before that month and scored on that month. ROC-AUC runs from 0.61 to 0.77, with a median of 0.70. It beats LightGBM in 12 of 14 months and the state rule in 13. The top 10% finds 17% to 34% of late orders.
- **Class imbalance:** balanced weights lowered validation ROC-AUC from 0.731 to 0.708 and raised calibration error from 0.04 to 0.40, so they are not used.
- **Calibration:** the log-odds were shifted to match the late rate of the last 30 or 60 days. Judged by Brier score on July 2017 to April 2018, no adjustment won. The 30-day version did better afterwards, but that could not have been known.

These months overlap with the validation and test periods, so the backtest shows stability. It is not new unseen evidence.

### Explainability

Each prediction is a sum of exact contributions, shown under "Explain one order" on the Delivery risk page. The promised window matters most: shuffling it lowers test ROC-AUC by 0.17, against 0.02 for the next feature. These are patterns, not causes.

### Limitations

- It covers delivered orders only. Orders that never arrived are outside its scope.
- **Probabilities are about three times too high** in the test months: 13.6% predicted against 4.4% actual. Use the order of scores, not their level.
- Monthly late rates run from 1% to 19%, so performance drifts. August 2018 was the weakest month.
- There is no carrier, weather, holiday or stock data.
- State and seller history are inputs, so states and sellers with recent delays score higher. Any action must help those customers, not give them worse service.

## Model 2: service recovery

### Intended use

Choose which customers to contact before the review request goes out, so that the problem can be solved. Contact must never be used to discourage honest reviews.

### Inputs and prediction point

It uses 16 facts, including overdue status, a missed shipping limit, days elapsed, items, sellers, value, freight, distance, and past negative rates of the seller and category. It scores each order on the delivery day, or the day after the promised date if the order has not arrived. Orders already reviewed by then are left out. Cancelled orders are left out because the data has no cancellation date.

### Results, May-August 2018

27,089 orders, of which 3,074 had negative reviews.

| Method | ROC-AUC | PR-AUC | Precision, top 10% | Recall, top 10% |
|---|---|---|---|---|
| LightGBM (chosen on validation) | 0.745 | 0.406 | 0.460 | 0.405 |
| Logistic regression | 0.742 | 0.387 | 0.454 | 0.400 |
| Simple rule, no model | 0.698 | 0.302 | 0.450 | 0.397 |

**The rule:** overdue orders first, then orders from several sellers, then orders with several items.

At 10% the model finds 0.8 points more negative reviews than the rule (95% interval 0.1 to 1.8). That does not justify running a model, so **the recommendation is the rule**. The model would earn its place only if a team could contact well over 10% of customers.

### A leak that was found and fixed

Past negative rates of sellers and categories come from other training rows, in five folds. A first version left out only the row itself. That revealed the answer to the tree model, whose validation ROC-AUC was 0.71, against 0.84 after the fix. A test now guards against it.

### Limitations

- Leaving out cancelled orders uses hindsight, because at scoring time some of them were not yet cancelled.
- Training rows need 30 days for reviews to arrive, so the model learns with a delay.
- A review is a response to many things. The model sees only delivery and order facts.

## Before real use

1. Retrain and test on the company's own recent data.
2. Run a pilot with a random control group.
3. Track monthly ROC-AUC, late orders found in the top 10%, and predicted against actual rates.
4. Check flagged share and outcomes by region and by seller size.
5. Stop if the action does not lower the rate against control, or if a guardrail worsens.
