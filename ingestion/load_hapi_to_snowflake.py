"""Upload one day of HDX HAPI .jsonl files to a Snowflake stage and COPY them into RAW."""

import sys
from datetime import datetime, timezone
from pathlib import Path

from load_to_snowflake import connect   # reuse the same login function

STAGE = "MBS_DB.RAW.HAPI_STAGE"
TABLE = "MBS_DB.RAW.HAPI_RECORDS"
LOCAL_ROOT = Path("data/raw/hapi")

COPY_SQL = f"""
COPY INTO {TABLE} (theme, record, source_file, loaded_at)
FROM (
    SELECT SPLIT_PART(SPLIT_PART(METADATA$FILENAME, '/', -1), '.', 1),  -- 'idps.jsonl.gz' -> 'idps'
           $1,
           METADATA$FILENAME,
           CURRENT_TIMESTAMP()
    FROM @{STAGE}/{{day}}/
)
ON_ERROR = 'ABORT_STATEMENT'
"""

if __name__ == "__main__":
    day = sys.argv[1] if len(sys.argv) > 1 else datetime.now(timezone.utc).strftime("%Y-%m-%d")
    local_folder = LOCAL_ROOT / day
    if not local_folder.exists():
        sys.exit(f"No local files for {day}. Run hapi.py first.")

    conn = connect()
    cur = conn.cursor()
    try:
        print(f"Uploading HAPI files for {day} ...")
        cur.execute(
            f"PUT 'file://{local_folder.resolve()}/*.jsonl' @{STAGE}/{day}/ "
            "AUTO_COMPRESS = TRUE OVERWRITE = FALSE"
        )
        print(f"  {len(cur.fetchall())} files on stage")

        print("Running COPY INTO ...")
        cur.execute(COPY_SQL.format(day=day))
        for row in cur.fetchall():
            print("  ", row[:4])

        cur.execute(
            f"SELECT theme, COUNT(*) FROM {TABLE} "
            f"WHERE source_file LIKE '{day}/%' GROUP BY theme ORDER BY theme"
        )
        for theme, count in cur.fetchall():
            print(f"  {theme}: {count} rows")
    finally:
        cur.close()
        conn.close()
    print("Done.")