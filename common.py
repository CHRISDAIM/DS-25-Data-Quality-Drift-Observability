TITLE='Automated Data Quality and Drift Observability'
SOURCE='https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page'
LIMIT='Trip batches; quarantine structural failures and review drift warnings separately.'
import argparse
from pathlib import Path
import html, io, json, os, urllib.request, zipfile
from hashlib import sha256
import numpy as np
import pandas as pd

def fetch(directory, url):
    path = directory / url.rsplit("/", 1)[-1]
    directory.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        tmp = path.with_suffix(path.suffix + ".tmp")
        try:
            from shutil import copyfileobj
            with urllib.request.urlopen(url, timeout=90) as r, tmp.open("wb") as f:
                copyfileobj(r, f)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    return path

def checksum(path):
    with path.open("rb") as f:
        from hashlib import file_digest
        return file_digest(f, "sha256").hexdigest()

def csv_from_zip(path, member, **kwargs):
    with zipfile.ZipFile(path) as z, z.open(member) as f:
        return pd.read_csv(f, **kwargs)

def read_args():
    p = argparse.ArgumentParser()
    p.add_argument("--data-dir", type=Path, default=Path("data"))
    return p.parse_args()

def report(results, widget=""):
    out = Path("docs"); out.mkdir(exist_ok=True)
    out.joinpath("results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    body = []
    for name, value in results.items():
        value = json.dumps(value, indent=2, ensure_ascii=False) if isinstance(value, (dict,list)) else str(value)
        body.append("<details open><summary>" + html.escape(name) + "</summary><pre>" + html.escape(value) + "</pre></details>")
    page = "<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
    page += "<title>Operational validation</title><style>body{font:16px system-ui;background:#0c1727;color:#eef4ff;max-width:60rem;margin:2rem auto;padding:1rem}a{color:#7bd6e4}section,details{background:#172942;padding:1rem;margin:1rem 0;border-radius:.7rem}pre{overflow:auto;color:#b9d9ec;white-space:pre-wrap}summary{cursor:pointer;font-weight:bold}input,select{margin:0 .5em}</style>"
    page += "<h1>" + html.escape(TITLE) + "</h1><p>" + html.escape(LIMIT) + "</p><a href='" + SOURCE + "'>Primary data and terms</a>"
    page += widget + "".join(body) + "</html>"
    out.joinpath("index.html").write_text(page,encoding="utf-8")
    print(json.dumps({k:v for k,v in results.items() if k not in ("zones","batches","sensors")},allow_nan=False))
