# CXPulse: E-Commerce Customer Experience Intelligence & Decision Platform

*From customer friction to data-driven business decisions.*

CXPulse analyses 99,441 real marketplace orders to show where customers have bad experiences, what those experiences are linked to, and what to fix first. It combines a SQL warehouse, root cause analysis, a delivery-risk model, a what-if simulator and a seven-page dashboard.

**[Open the live dashboard](https://cxpulse-customer-experience-intelligence-ecv7gkre5eappn4vsvy9v.streamlit.app)** (if it is asleep, click the button to wake it and wait about a minute)

![Executive overview](docs/images/overview.png)

## Main findings

1. **Late and undelivered orders are 9.6% of orders and 42.8% of negative reviews.**
2. **Customers forgive a day or two, not a week.** 25% of reviews are negative at 1-2 days late, 61% at 3-6 days and 79% at 7-14 days. On-time orders average 9%.
3. **Most delays happen after the seller has done its part.** 72% of late orders were handed to the carrier on time. Their median transit was 29 days, against 7 for on-time orders.
4. **One lane matters most.** São Paulo to Rio de Janeiro has 1,152 late orders, 18% of the national total. Distance does not explain it: São Paulo to Minas Gerais is longer at the median and has a late rate of 5.3% against 14.1%.
5. **Orders split across sellers are a hidden problem.** 47% get negative reviews although they are rarely recorded as late.
6. **Freight burden is not a meaningful driver.** After adjustment, the most freight-heavy fifth of orders has a negative rate only 1 point higher.

These are associations in historical data. They show where to act and what to test, not proven causes.

## Business problem

Management needs to know where customers have problems, why, how many are affected, what to fix first, what to do, and how to measure it. Each question maps to a dashboard page.

| Page | Question it answers |
|---|---|
| Executive overview | How are we doing, and what is the biggest issue? |
| Customer experience | Who is unhappy, and about which categories? |
| Delivery and operations | Where are delays, and which sellers and lanes are involved? |
| Root cause analysis | What is linked to bad reviews, and what ranks first? |
| Predictive risk | Which new orders are likely to be late? |
| Decision simulator | What could change if we fixed specific problems? |
| Recommendations | What should each team do, and which KPI should it watch? |

## Run it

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

To rebuild everything from raw data (downloads about 120 MB the first time, then takes about a minute), then test it:

```powershell
.venv\Scripts\python run_pipeline.py
.venv\Scripts\python -m pytest
```

Tests that need the DuckDB file are skipped until the pipeline has run once.

## Architecture

![Architecture](docs/images/architecture.png)

```
app/                 Streamlit dashboard: entry point, shared UI, one file per page in views/
sql/                 01 staging, 02 marts, 03 model features
sql/analysis/        11 reusable analysis queries
src/cxpulse/         ingest, validate, warehouse, kpis, rca, segments, model, simulator, recommendations, pipeline
tests/               pytest suite, including in-process tests of every dashboard page
data/processed/      Parquet tables the dashboard reads
models/, reports/    saved model, metrics, and findings as CSV and JSON
docs/                methodology, test results, screenshots
```

**Stack:** Python, SQL, DuckDB, pandas, NumPy, statsmodels, scikit-learn, LightGBM, Plotly, Streamlit, pytest.

## Dataset

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce): nine tables covering orders, customers, items, products, sellers, payments, reviews, geolocation and category translations, from September 2016 to October 2018. The pipeline downloads it from [Olist's GitHub repository](https://github.com/olist/work-at-olist-data). Raw files are not stored here. Check Olist's licence terms before any commercial use.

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
- **Segments:** a seller, state or category is only called weak when its whole 95% confidence interval is worse than average. Sellers flagged on orders before February 2018 still had 22.7% negative reviews afterwards, against 14.6% for other rated sellers.

Details are in [docs/METHODOLOGY.md](docs/METHODOLOGY.md).

![Root cause analysis](docs/images/root_cause.png)

## Delivery-risk model

The model scores an order at checkout for the risk of arriving late. It does not predict customer dissatisfaction. It was tested on May-August 2018 orders after training on earlier ones.

| Model | ROC-AUC, validation | ROC-AUC, test | Precision, top 10% | Recall, top 10% | F1, top 10% |
|---|---|---|---|---|---|
| **Logistic regression (chosen)** | **0.731** | **0.696** | **0.113** | **0.257** | **0.157** |
| LightGBM | 0.708 | 0.592 | 0.089 | 0.202 | 0.123 |
| Random forest | 0.661 | 0.578 | 0.079 | 0.179 | 0.110 |

Precision, recall and F1 are test results. Checking the riskiest 10% of orders finds 26% of late orders, 2.6 times better than random. Only 11% of those flagged are late (base rate 4.4%), so it suits low-cost actions only. The simple model won because it held up better when delivery conditions changed.

![Predictive risk](docs/images/risk.png)

## Recommendations

| Priority | Action | Owner | KPI |
|---|---|---|---|
| P1 | Act on late orders before day 3: alert on the promised date, give a new date, escalate | Logistics, CX | Negative rate among late orders |
| P1 | Rescue stalled orders with a daily exception queue | Order operations | Non-delivery rate |
| P1 | Fix the São Paulo to Rio de Janeiro lane first | Logistics | Late rate by lane |
| P2 | Put 67 watchlist and 86 dispatch-risk sellers on improvement plans | Seller management | Late-handoff rate |
| P2 | Show a date for each parcel on orders split across sellers | Fulfilment, product | Negative rate on split orders |
| P3 | Audit office furniture and bed, bath and table listings | Category management | Negative rate on on-time orders |
| Pilot | Test risk-based delivery intervention against a control group | Analytics | Late rate, treated against control |

The dashboard shows the evidence and caveat behind each one.

![Decision simulator](docs/images/simulator.png)

## Tests

54 tests cover data loading, SQL, KPI values (hand-worked, and Python against SQL), model leakage, simulator arithmetic, and every dashboard page with filters and empty selections. The latest run is in [docs/TEST_RESULTS.md](docs/TEST_RESULTS.md).

## Limitations

- Observational data. Nothing here proves cause, and simulator results are scenarios, not forecasts.
- For most orders 3 or more days late, the review was requested before the parcel arrived. Those reviews rate the wait, not the product.
- No carrier, return, support-ticket or profit data. No financial savings are claimed.
- The data is Brazilian and from 2016-2018. The method carries over to other marketplaces; the numbers do not.
- Model probabilities run about three times too high in the test months. Use them for ranking only.
- About 3% of customers ordered twice, so retention analysis is limited.
