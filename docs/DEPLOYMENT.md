# Deployment

**Live app:** https://cxpulse-customer-experience-intelligence-ecv7gkre5eappn4vsvy9v.streamlit.app

## Configuration

| Setting | Value |
|---|---|
| Host | Streamlit Community Cloud |
| Repository | `dharmpreetgithub/CXPulse-Customer-Experience-Intelligence` |
| Branch | `main` |
| Main file | `app/streamlit_app.py` |
| Dependencies | `requirements.txt` in the repository root |
| Theme and server options | `.streamlit/config.toml` |
| Secrets | None needed |

A push to `main` updates the live app automatically. The app reads the committed files in `data/processed/`, `reports/` and `models/`. It does not run the pipeline or download anything.

## Release steps

1. Work on a branch and open a pull request.
2. Wait for the `test` check. It tests the committed files, rebuilds from raw data and runs the full suite.
3. Merge into `main`.
4. Open the live app after a minute and check the pages you changed.

If you changed code that affects results, run `python run_pipeline.py` and commit the new files first. Otherwise the live app shows old numbers.

## Run it locally

You need Python 3.11 or newer. On Windows PowerShell:

```powershell
git clone https://github.com/dharmpreetgithub/CXPulse-Customer-Experience-Intelligence.git
cd CXPulse-Customer-Experience-Intelligence
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app/streamlit_app.py
```

On macOS or Linux, use `python3` to create the environment and `.venv/bin/python` afterwards.

To rebuild and test:

```powershell
.venv\Scripts\python run_pipeline.py
.venv\Scripts\python -m pytest
```

## Deploy your own copy

1. Fork the repository.
2. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub and create an app.
3. Choose your fork, branch `main` and main file `app/streamlit_app.py`.
4. In the app's sharing settings, make it public.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| "This app has gone to sleep" | No visitors for 12 hours | Press the wake button and wait about a minute |
| Pages fail with `AttributeError` or `TypeError` just after a deploy | Old data or modules are still in memory | `app/refresh.py` should prevent it. If not, open the app menu on share.streamlit.io and choose **Reboot** |
| "Processed data not found" | `data/processed/orders.parquet` is missing | Run `python run_pipeline.py` |
| "The saved model could not be loaded here" on Delivery risk | The model was saved by a different scikit-learn version | Run the pipeline, or ignore it. Only the "Explain one order" chart is affected |
| Many tests are skipped | The local warehouse has not been built | Run `python run_pipeline.py` once |
| Download fails in the pipeline | GitHub is unreachable or blocked | Download the files by hand, as described in [data/raw/README.md](../data/raw/README.md) |
| Port 8501 is in use | Another Streamlit app is running | Add `--server.port 8502` |

## Known limits

- The app keeps all orders in memory. It used about 730 MB in local testing after every page had been opened.
- Dependencies have minimum versions, not exact ones, so a future release could change behaviour. GitHub Actions installs the newest versions on every run and would show this.
- There is no login. All data is public and anonymised.
