"""Download one day of GDELT 2.0 Events files (one file every 15 minutes)."""

import io
import sys
import time
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

BASE_URL = "http://data.gdeltproject.org/gdeltv2"
OUTPUT_ROOT = Path("data/raw/gdelt_events")
MAX_RETRIES = 3


def file_timestamps(day):
    """All 96 timestamps of one day: 000000, 001500, 003000 ... 234500."""
    start = datetime(day.year, day.month, day.day)
    return [(start + timedelta(minutes=15 * i)).strftime("%Y%m%d%H%M%S") for i in range(96)]


def download_file(timestamp, folder):
    """Download one zip, unzip it, save the CSV. Returns 'ok', 'skipped' or 'missing'."""
    csv_path = folder / f"{timestamp}.export.CSV"
    if csv_path.exists():
        return "skipped"            # already downloaded: safe to re-run

    url = f"{BASE_URL}/{timestamp}.export.CSV.zip"
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.get(url, timeout=60)
        except requests.RequestException as error:
            print(f"  {timestamp}: network error ({error}), retry {attempt}")
            time.sleep(5 * attempt)
            continue
        if response.status_code == 404:
            return "missing"        # GDELT sometimes skips an interval
        response.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            csv_path.write_bytes(archive.read(archive.namelist()[0]))
        return "ok"
    raise RuntimeError(f"Failed to download {url} after {MAX_RETRIES} attempts")


if __name__ == "__main__":
    # Default = yesterday (a complete day). Or pass a date: python gdelt_events.py 2026-12-20
    if len(sys.argv) > 1:
        day = datetime.strptime(sys.argv[1], "%Y-%m-%d").date()
    else:
        day = (datetime.now(timezone.utc) - timedelta(days=1)).date()

    folder = OUTPUT_ROOT / day.isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    print(f"Downloading GDELT events for {day} into {folder}")

    counts = {"ok": 0, "skipped": 0, "missing": 0}
    for timestamp in file_timestamps(day):
        result = download_file(timestamp, folder)
        counts[result] += 1
        if result == "missing":
            print(f"  {timestamp}: not published by GDELT")

    print(f"Done: {counts['ok']} downloaded, {counts['skipped']} already there, "
          f"{counts['missing']} missing")