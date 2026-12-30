# CXPulse: E-Commerce Customer Experience Intelligence & Decision Platform

*From customer friction to data-driven business decisions.*

## LIVE DEMO: [open the dashboard](https://cxpulse-customer-experience-intelligence-ecv7gkre5eappn4vsvy9v.streamlit.app/)

**https://cxpulse-customer-experience-intelligence-ecv7gkre5eappn4vsvy9v.streamlit.app/**

No login is needed. If the app is asleep, press the wake button and wait about a minute.

[![Tests](https://github.com/dharmpreetgithub/CXPulse-Customer-Experience-Intelligence/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/dharmpreetgithub/CXPulse-Customer-Experience-Intelligence/actions/workflows/tests.yml)
[![Live demo](https://img.shields.io/badge/live_demo-Streamlit-ff4b4b?logo=streamlit&logoColor=white)](https://cxpulse-customer-experience-intelligence-ecv7gkre5eappn4vsvy9v.streamlit.app/)
[![Python 3.12 in CI](https://img.shields.io/badge/Python-3.12_in_CI-3776ab?logo=python&logoColor=white)](.github/workflows/tests.yml)
[![Automated tests](https://img.shields.io/badge/automated_tests-139-257de0?logo=pytest&logoColor=white)](docs/TEST_RESULTS.md)

![Executive intelligence](docs/images/overview.png)

## Overview

CXPulse analyses 99,441 real marketplace orders to show where customers have bad experiences, what those experiences are linked to, and what to fix first. A SQL warehouse feeds an eleven-page dashboard that goes from monitoring, to diagnosis, to prediction, to action.

**Main capabilities**

| | |
|---|---|
| **Monitor** | KPIs, automated insights with significance tests, unusual weeks, customer journey |
| **Diagnose** | Adjusted root cause analysis, drill-down, fair seller benchmark, cohorts and segments |
| **Predict** | Late-delivery risk with a 14-month backtest, and service recovery tested against a simple rule |
| **Decide** | Scenario simulator, six experiment designs with sample sizes, prioritised action centre |

**Technology stack:** SQL, DuckDB, Python, pandas, NumPy, SciPy, statsmodels, scikit-learn, LightGBM, Plotly, Streamlit, pytest, GitHub Actions.

**Documentation**

| Document | Content |
|---|---|
| [Business insights](docs/BUSINESS_INSIGHTS.md) | Findings and what to do about them |
| [Architecture](docs/ARCHITECTURE.md) | Data flow, modules and design decisions |
| [Data dictionary](docs/DATA_DICTIONARY.md) | Tables, fields and relationships |
| [Analytical methodology](docs/ANALYTICAL_METHODOLOGY.md) | KPIs, SQL, statistics and segmentation |
| [Model card](docs/MODEL_CARD.md) | Models, validation, limits and proper use |
| [Interview guide](docs/INTERVIEW_GUIDE.md) | The whole project explained, from beginner to advanced |
| [Deployment](docs/DEPLOYMENT.md) | Hosting, releases and troubleshooting |
| [Test results](docs/TEST_RESULTS.md) | Latest full run |

## Main findings

1. **Late and undelivered orders are 9.6% of orders and 42.8% of negative reviews.**
2. **Customers forgive a day or two, not a week.** 25% of reviews are negative at 1-2 days late, 61% at 3-6 days and 79% at 7-14 days. On-time orders average 9%.
3. **Most delays happen after the seller has done its part.** 72% of late orders were handed to the carrier on time. Their median transit was 29 days, against 7 for on-time orders.
4. **One lane matters most.** São Paulo to Rio de Janeiro has 1,152 late orders, 18% of the national total. Distance does not explain it: São Paulo to Minas Gerais is longer at the median and has a late rate of 5.3% against 14.1%.
5. **Orders split across sellers are a hidden problem.** 47% get negative reviews although they are rarely recorded as late.
6. **Few sellers are worse than their order mix explains.** After allowing for each seller's categories, regions, months and basket types, only 24 of 619 rated sellers do reliably worse than expected. 43 of the 66 watchlist sellers in that comparison are within the expected range, so they should be reviewed before being penalised.
7. **Frictions add up.** Delivered orders with none of five frictions (slow payment, late dispatch, long transit, late delivery, several sellers) have 8% negative reviews. With two it is 40%, with three or more 59%.
8. **Almost nobody comes back, whatever their experience.** About 2% of customers order again within 180 days. A late or badly rated first order is not reliably linked to returning in this data (adjusted odds ratio 0.85 for both, intervals include 1).
9. **Freight burden is not a meaningful driver.** After adjustment, the most freight-heavy fifth of orders has a negative rate only 1 point higher.

These are associations in historical data. They show where to act and what to test, not proven causes.

## Dashboard screenshots

| | |
|---|---|
| **Customer journey** ![Customer journey](docs/images/journey.png) | **Investigation** ![Investigation](docs/images/investigate.png) |
| **Root cause analysis** ![Root cause analysis](docs/images/root_cause.png) | **Customer intelligence** ![Customer intelligence](docs/images/customers.png) |
| **Delivery risk** ![Delivery risk](docs/images/risk.png) | **Decision simulator** ![Decision simulator](docs/images/simulator.png) |
| **Experiment design** ![Experiment design](docs/images/experiments.png) | **Action centre** ![Action centre](docs/images/recommendations.png) |

<details>
<summary>Customer experience, and Delivery and operations</summary>

![Customer experience](docs/images/experience.png)

![Delivery and operations](docs/images/delivery.png)

</details>

## Business problem

Management needs to know where customers have problems, why, how many are affected, what to fix first, what to do, and how to measure it. Each question maps to a dashboard page.

| Section | Page | Question it answers |
|---|---|---|
| Monitor | Executive intelligence | What changed, which segments caused it, and what is unusual? |
| | Customer journey | Where does friction start, and how does it build up? |
| | Customer experience | Who is unhappy, and about which categories? |
| | Delivery and operations | Where are delays, and which sellers and lanes are involved? |
| Diagnose | Root cause analysis | What is linked to bad reviews, and what ranks first? |
| | Investigation | Which segment is behind a KPI, and what is behind that segment? |
| | Customer intelligence | Who are the customers, what do they experience, and do they return? |
| Predict and decide | Delivery risk | Which orders are likely to be late, and is acting on the score worth it? |
| | Decision simulator | What could change if we fixed specific problems, and which option helps most? |
| | Experiment design | How would we prove that an action works, and how long would it take? |
| Act | Action centre | What should each team do first, and how should it be monitored? |

## Run it locally

You need Python 3.11 or newer. The processed data is included, so the dashboard starts without rebuilding anything.

**Windows (PowerShell)**

```powershell
git clone https://github.com/dharmpreetgithub/CXPulse-Customer-Experience-Intelligence.git
cd CXPulse-Customer-Experience-Intelligence
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app/streamlit_app.py
```

**macOS or Linux:** the same, with `.venv/bin/python` in place of `.venv\Scripts\python`.

The dashboard opens at http://localhost:8501.

To rebuild everything from raw data (downloads about 120 MB the first time, then takes about 75 seconds), then test it:

```powershell
.venv\Scripts\python run_pipeline.py
.venv\Scripts\python -m pytest
```

Tests that need the DuckDB file are skipped until the pipeline has run once.

## Architecture

![Architecture](docs/images/architecture.png)

```
app/                 Streamlit dashboard: entry point, shared UI, one file per page in views/
sql/                 4 files that build tables
sql/analysis/        19 reusable analysis queries
src/cxpulse/         Python modules for data, diagnosis, prediction and decisions
tests/               pytest suite, including every dashboard page
data/processed/      Parquet tables the dashboard reads
models/, reports/    saved model, metrics, and findings as CSV, JSON and HTML
docs/                documentation and screenshots
.github/workflows/   builds from raw data and runs every test on each pull request
```

The pipeline does the heavy work once and saves small files, so the dashboard starts without a database server. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) explains each step and decision.

## Dataset

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce): nine tables covering orders, customers, items, products, sellers, payments, reviews, geolocation and category translations, from September 2016 to October 2018. The pipeline downloads it from [Olist's GitHub repository](https://github.com/olist/work-at-olist-data). Raw files are not stored here. Fields and relationships are in the [data dictionary](docs/DATA_DICTIONARY.md). Check Olist's licence terms before any commercial use.

## KPI definitions

| KPI | Value | Calculation |
|---|---|---|
| Average review score | 4.09 | Mean of 1-5 stars, one review per order |
| Negative review rate | 14.7% | Reviews of 1-2 stars / reviewed orders |
| On-time delivery rate | 93.2% | Delivered on or before the promised day / delivered orders |
| Late delivery rate | 6.8% | Delivered after the promised day / delivered orders |
| Average delay | 10.6 days | Days past the promised date, late orders only (median 7) |
| Cancellation rate | 1.2% | Status canceled or unavailable / all orders |
| Non-delivery rate | 3.0% | No completed delivery in the data / all orders |
| Repeat purchase rate | 3.1% | Customers with 2+ orders / all customers |
| Freight share | 16.6% | Freight / item value |

The review score is a **review-based satisfaction proxy**. It is not CSAT or NPS. Late is judged by calendar day. Comparing exact timestamps with a midnight promise, as many analyses of this dataset do, gives 8.1% because it counts orders that arrived during the promised day as late.

## Method

- **Data model:** child tables are aggregated before joining, so no join multiplies rows. The build stops if a key, join or total fails a check.
- **Root cause:** a logistic regression measures each factor's link to a negative review with the others held constant, along with category, region and month.
- **Priority score:** 40% excess negative reviews, 25% severity, 20% frequency, 15% order value touched. Late delivery ranks first under 67% of 2,000 random weightings, more than any other problem.
- **Automated insights:** each KPI change is tested for chance, then split exactly into segment contributions. Text is assembled from the results, so it follows the filters.
- **Drill-down:** every segment is compared with all other orders. Flags are adjusted for the number of segments tested.
- **Worst combinations:** 817 pairs of factors were searched on orders before February 2018. Of the 63 flagged for negative reviews, 43 were still worse on later orders. Only those are shown.
- **Segments:** a seller, state or category is only called weak when its whole 95% confidence interval is worse than average. Sellers flagged on orders before February 2018 still had 22.7% negative reviews afterwards, against 14.6% for other rated sellers.

Details are in [docs/ANALYTICAL_METHODOLOGY.md](docs/ANALYTICAL_METHODOLOGY.md).

## Delivery-risk model

The model scores an order at checkout for the risk of arriving late. It does not predict customer dissatisfaction. It was tested on May-August 2018 orders after training on earlier ones.

| Model | ROC-AUC, validation | ROC-AUC, test | Precision, top 10% | Recall, top 10% | F1, top 10% |
|---|---|---|---|---|---|
| **Logistic regression (chosen)** | **0.731** | **0.696** | **0.113** | **0.257** | **0.157** |
| LightGBM | 0.708 | 0.592 | 0.089 | 0.202 | 0.123 |
| Random forest | 0.661 | 0.578 | 0.079 | 0.179 | 0.110 |

Precision, recall and F1 are test results. Checking the riskiest 10% of orders finds 26% of late orders, 2.6 times better than random. Only 11% of those flagged are late (base rate 4.4%), so it suits low-cost actions only. The simple model won because it held up better when delivery conditions changed.

**Stress tests**

- **Monthly backtest:** retrained every month from July 2017 to August 2018, the model's ROC-AUC ranges from 0.61 to 0.77 (median 0.70). It beats LightGBM in 12 of 14 months and a simple rule in 13.
- **Class imbalance:** balanced class weights made the chosen model worse (validation ROC-AUC 0.708 against 0.731) and its probabilities unusable, so they are not used.
- **Calibration:** re-centring the probabilities did not help on the months used to choose a method, so scores are used for ranking only.

**Service recovery, a second use case.** Scored on delivery day, or the day after a missed promise, a LightGBM model finds 40.5% of negative reviews in the top 10% of customers. A rule with no model (overdue first, then several sellers, then several items) finds 39.7%. **The recommendation is to use the rule.**

Full details, intended use and limits are in the [model card](docs/MODEL_CARD.md).

## Recommendations

| Priority | Severity | Action | Owner | KPI |
|---|---|---|---|---|
| P1 | Critical | Act on late orders before day 3: alert on the promised date, give a new date, escalate | Logistics, CX | Negative rate among late orders |
| P1 | Low per order, large scale | Put 67 watchlist and 86 dispatch-risk sellers on improvement plans | Seller management | Late-handoff rate |
| P1 | Critical | Rescue stalled orders with a daily exception queue | Order operations | Non-delivery rate |
| P2 | Low per order, large scale | Audit office furniture and bed, bath and table listings | Category management | Negative rate on on-time orders |
| P2 | Medium | Fix the São Paulo to Rio de Janeiro lane | Logistics | Late rate by lane |
| P2 | High | Show a date for each parcel on orders split across sellers | Fulfilment, product | Negative rate on split orders |
| Pilot | | Test risk-based delivery intervention against a control group | Analytics | Late rate, treated against control |

Priorities come from published scoring rules: impact (counted twice), scale, urgency and actionability. The first three are measured. Actionability is a judgement with a stated reason. Each action also carries its evidence, expected direction, measurement method, monitoring rule and limitation. The full set can be downloaded as an [executive report](reports/executive_report.html).

## Decisions and experiments

The simulator compares options with the same effort, shows which assumption the answer depends on most, and lists where every assumption comes from. With 25% of each problem fixed and half of each gap assumed causal, reducing late deliveries avoids the most negative reviews (424), and rescuing undelivered orders avoids the most per order fixed.

The experiment page turns recommendations into test designs with control, treatment, guardrails and success criteria. Baselines and volumes come from March-August 2018. To detect a 20% improvement, a delay alert needs 516 orders and about 5 weeks of enrolment. Testing a second carrier on the São Paulo to Rio lane would take 47 weeks, so it needs a bolder change or a different KPI. No experiment has been run.

## Tests

139 tests cover data loading, SQL, KPI values (hand-worked, and Python against SQL), statistics (against statsmodels), model leakage, backtest and calibration, simulator arithmetic, experiment design, insight and priority logic, refreshing after a deploy, documentation links and figures, and every dashboard page with filters, drill-downs and empty selections. GitHub Actions rebuilds everything from raw data and runs them on each pull request. The latest run is in [docs/TEST_RESULTS.md](docs/TEST_RESULTS.md).

## Limitations

- Observational data. Nothing here proves cause, and simulator results are scenarios, not forecasts.
- For most orders 3 or more days late, the review was requested before the parcel arrived. Those reviews rate the wait, not the product.
- No carrier, return, support-ticket or profit data. No financial savings are claimed.
- The data is Brazilian and from 2016-2018. The method carries over to other marketplaces; the numbers do not.
- Seller expectations are adjusted for order mix only. Price, stock and product quality are not in the data.
- Priority weights, actionability scores and friction cut-offs are judgements. They are shown so they can be challenged.
- Model probabilities run about three times too high in the test months. Use them for ranking only.
- About 3% of customers ordered twice, so retention analysis is limited.
