# Architecture

CXPulse is a batch pipeline followed by a read-only dashboard. The pipeline does all heavy work once and saves small files. The dashboard only reads those files, so it starts quickly and needs no database server.

![Architecture](images/architecture.png)

## Data flow

| Step | What happens | Code |
|---|---|---|
| 1. Ingest | Download nine CSV files (about 120 MB) if they are missing | `src/cxpulse/ingest.py` |
| 2. Load | Read every column as text into DuckDB | `src/cxpulse/warehouse.py` |
| 3. Stage | Set types, keep one review per order, reduce locations to one point per zip prefix | `sql/01_staging.sql` |
| 4. Model | Build tables with one row per item, per order and seller, and per order | `sql/02_marts.sql` |
| 5. Features | Build model inputs that use only facts known at scoring time | `sql/03_model_features.sql`, `sql/04_recovery_features.sql` |
| 6. Check | Run 17 pass-or-fail checks and 9 notes on known issues. Any failure stops the build | `src/cxpulse/validate.py` |
| 7. Analyse | Run 19 SQL queries, then the Python statistics | `sql/analysis/`, `src/cxpulse/` |
| 8. Predict | Train, choose and test the two models | `model.py`, `evaluation.py`, `recovery.py` |
| 9. Decide | Score priorities, write recommendations and test baselines | `prioritise.py`, `recommendations.py`, `experiments.py` |
| 10. Save | Write Parquet for the app, and CSV, JSON and HTML for people | `pipeline.py` |
| 11. Show | Filter, chart and simulate | `app/` |

`python run_pipeline.py` runs steps 1 to 10 in about 75 seconds once the raw files are present.

## Layers

**SQL layer.** DuckDB runs inside Python and stores the warehouse in one local file. SQL handles joins, cleaning, aggregation and window functions. The four numbered files build tables. The files in `sql/analysis/` only read them.

**Python layer.** `src/cxpulse/` handles what SQL does poorly: regression, confidence intervals, model training and scenario arithmetic. Each module has one job, and none imports Streamlit, so all of it can be tested without the dashboard.

| Group | Modules |
|---|---|
| Data | `config`, `ingest`, `warehouse`, `validate`, `kpis` |
| Diagnosis | `stats`, `insights`, `investigate`, `journey`, `rca`, `segments`, `customers` |
| Prediction | `model`, `evaluation`, `recovery` |
| Decision | `simulator`, `experiments`, `prioritise`, `recommendations`, `reporting` |

**Dashboard layer.** `app/streamlit_app.py` sets up navigation and filters. `app/ui.py` holds shared loading, styling and chart helpers. Each of the 11 pages is one file in `app/views/`.

## Design decisions

| Decision | Reason | Cost |
|---|---|---|
| DuckDB instead of a server database | 1.55 million rows, one user, no setup | Not suitable for many people writing at once |
| Aggregate items and payments before joining | Joining raw tables would multiply rows and inflate totals | Item detail needs a separate table |
| Precompute, then serve files | Pages load without running SQL or training models | New data needs a pipeline run |
| Recalculate filtered KPIs in the app | Filters combine freely, so not every combination can be precomputed | All orders are held in memory |
| Commit processed files, not raw files | The app deploys straight from GitHub | About 16 MB of data files in Git, which must be rebuilt when the logic changes |
| Same KPI in SQL and Python, with a test | Two implementations catch each other's mistakes | Two places to change |

## What is recalculated live

Filters for date, state and category apply to the pages that analyse orders. KPI values, insights, journey stages, drill-downs and simulator baselines follow them. Panels labelled "Full dataset", the models and the action centre do not, because their tests were run once on all orders.

## Caching

- `st.cache_resource` keeps one shared copy of each table for all visitors, which limits memory. Shared tables must never be changed in place.
- `st.cache_data` holds the JSON reports.
- `app/refresh.py` checks the code, data and report files on each page run. If any changed, it clears caches and project modules. Without it, a deploy left old data beside new code and broke four pages.

## Tests

| Kind | Examples |
|---|---|
| Unit | Simulator arithmetic by hand, statistics against statsmodels, scoring boundaries |
| Data | Published row counts, unique keys, one hand-checked late order |
| Leakage | Seller history recounted by a second method, no outcome columns among the features |
| Integration | SQL against Python results, saved model against saved scores, every page run in-process with filters and empty selections |
| Documentation | Links resolve, headline figures match the reports, SQL examples run |

GitHub Actions first tests the committed files as the live app uses them. It then rebuilds everything from raw data and runs the full suite.

## External services

CXPulse calls no web API and exposes none. The pipeline makes plain HTTPS downloads of public files, and the app reads local files.
