# Automated Data Quality and Drift Observability

Detect ingestion failures and distribution shifts before the ETA feed is released.

**Evidence:** [NYC TLC Yellow Taxi](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page). The raw data and fitted artifacts are not in version control. The pipeline downloads the named snapshots, prints a report and creates `docs/index.html` and `docs/results.json`. An existing archive with the same filename can be passed via `--data-dir`.

```bash
python -m venv .venv
# Activate the environment first (.venv/bin/activate or Windows Scripts/activate).
pip install -r requirements.txt
python main.py
python -m unittest -v
```

## Decision and limits

Trip batches; quarantine structural failures and review drift warnings separately.

See [method notes](METHOD.md) and the [analysis report](docs/results.json). To view the interface offline, open `docs/index.html` in a browser.
