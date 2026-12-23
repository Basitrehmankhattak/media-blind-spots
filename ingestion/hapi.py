"""Fetch crisis severity data from HDX HAPI (UN OCHA) and save it raw."""

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://hapi.humdata.org/api/v2"
PAGE_SIZE = 10000                 # HAPI maximum per request
START_DATE = "2025-01-01"         # only recent data
OUTPUT_ROOT = Path("data/raw/hapi")

# theme name -> API path
ENDPOINTS = {
    "humanitarian_needs": "/affected-people/humanitarian-needs",
    "idps": "/affected-people/idps",
    "refugees": "/affected-people/refugees-persons-of-concern",
    "conflict_events": "/coordination-context/conflict-events",
}


def fetch_all(path):
    """Download every page of one endpoint and return all rows."""
    rows, offset = [], 0
    while True:
        params = {
            "app_identifier": os.environ["HAPI_APP_IDENTIFIER"],
            "start_date": START_DATE,
            "output_format": "json",
            "limit": PAGE_SIZE,
            "offset": offset,
        }
        response = requests.get(BASE_URL + path, params=params, timeout=120)
        response.raise_for_status()
        page = response.json()["data"]
        rows.extend(page)
        print(f"  offset {offset}: {len(page)} rows")
        if len(page) < PAGE_SIZE:      # last page
            return rows
        offset += PAGE_SIZE
        time.sleep(1)                  # be polite to the API

if __name__ == "__main__":
    run_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    folder = OUTPUT_ROOT / run_date
    folder.mkdir(parents=True, exist_ok=True)

    for theme, path in ENDPOINTS.items():
        out = folder / f"{theme}.jsonl"
        if out.exists():
            print(f"{theme}: already downloaded, skipping")
            continue
        print(f"Fetching {theme} ...")
        rows = fetch_all(path)
        ingested_at = datetime.now(timezone.utc).isoformat()
        # JSON Lines: one row per line, each row tagged with where/when it came from
        with out.open("w") as f:
            for row in rows:
                row["_source"] = BASE_URL + path
                row["_ingested_at"] = ingested_at
                f.write(json.dumps(row) + "\n")
        print(f"  saved {len(rows)} rows -> {out}")
    print("Done.")