"""Export the final blind-spot table from Snowflake to docs/data/blind_spots.json.

The public website (docs/index.html, served by GitHub Pages) reads this file,
so the site needs no server and no Snowflake credentials.
"""
import json
import sys
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ingestion"))
from load_to_snowflake import connect  # same connection as the loaders

COLUMNS = [
    "iso3", "country_name", "label", "gap_score", "severity_share_pct",
    "attention_share_pct", "people_in_need", "displaced", "conflict_deaths_12m",
    "articles", "confidence",
]
OUT = ROOT / "docs" / "data" / "blind_spots.json"


def clean(value):
    """Make Snowflake values JSON-friendly."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def main():
    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute(
            f"SELECT {', '.join(COLUMNS)} FROM MBS_DB.MART.MART_BLIND_SPOTS ORDER BY gap_score"
        )
        countries = [dict(zip(COLUMNS, map(clean, row))) for row in cur.fetchall()]
        cur.execute(
            "SELECT MIN(attention_from), MAX(attention_to) FROM MBS_DB.MART.MART_ATTENTION_BY_COUNTRY"
        )
        news_from, news_to = map(clean, cur.fetchone())
    finally:
        conn.close()

    payload = {
        "meta": {
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "news_from": news_from,
            "news_to": news_to,
            "countries": len(countries),
        },
        "countries": countries,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=1, ensure_ascii=False))
    print(f"Exported {len(countries)} countries ({news_from} to {news_to}) to {OUT}")


if __name__ == "__main__":
    main()
