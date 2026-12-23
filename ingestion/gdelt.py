"""Fetch daily news attention per country from the GDELT DOC 2.0 API."""

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

API_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
WAIT_SECONDS = 6      # GDELT allows 1 request every 5 seconds
MAX_RETRIES = 3

# ISO3 country code -> GDELT search query (later this moves to a seed file)
COUNTRIES = {
    "SDN": 'sudan -"south sudan"',
    "SSD": '"south sudan"',
    "UKR": "ukraine",
    "HTI": "haiti",
    "MMR": "myanmar",
}


def fetch_timeline(query):
    """Ask GDELT for the daily article count of one query (last 30 days)."""
    params = {
        "query": query,
        "mode": "timelinevolraw",
        "format": "json",
        "timespan": "30d",
    }
    for attempt in range(1, MAX_RETRIES + 1):
        response = requests.get(API_URL, params=params, timeout=60)
        try:
            return response.json()
        except ValueError:
            # Not JSON = usually the rate-limit message. Wait and try again.
            print(f"  attempt {attempt} failed: {response.text[:80]}")
            time.sleep(WAIT_SECONDS * attempt)
    raise RuntimeError(f"GDELT failed {MAX_RETRIES} times for query: {query}")


def save_raw(iso3, query, payload, run_date):
    """Save the response exactly as received, plus where/when it came from."""
    folder = Path("data/raw/gdelt") / run_date
    folder.mkdir(parents=True, exist_ok=True)
    record = {
        "country_iso3": iso3,
        "query": query,
        "ingested_at": datetime.now(timezone.utc).isoformat(),
        "source": API_URL,
        "payload": payload,
    }
    file_path = folder / f"{iso3}.json"
    file_path.write_text(json.dumps(record, indent=2))
    return file_path


if __name__ == "__main__":
    run_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    for iso3, query in COUNTRIES.items():
        print(f"Fetching {iso3}: {query}")
        payload = fetch_timeline(query)
        days = payload["timeline"][0]["data"] if payload.get("timeline") else []
        path = save_raw(iso3, query, payload, run_date)
        print(f"  saved {len(days)} days -> {path}")
        time.sleep(WAIT_SECONDS)
    print("Done.")