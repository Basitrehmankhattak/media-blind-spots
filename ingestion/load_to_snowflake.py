"""Upload one day of GDELT event files to a Snowflake stage and COPY them into RAW."""

import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import snowflake.connector
from dotenv import load_dotenv

load_dotenv()  # reads the .env file

STAGE = "MBS_DB.RAW.GDELT_EVENTS_STAGE"
TABLE = "MBS_DB.RAW.GDELT_EVENTS"
LOCAL_ROOT = Path("data/raw/gdelt_events")

# $N = column number N in the GDELT file (1-based). See the GDELT 2.0 Events codebook.
COPY_SQL = f"""
COPY INTO {TABLE} (
    global_event_id, event_date, event_code, event_root_code, quad_class,
    goldstein_scale, num_mentions, num_sources, num_articles, avg_tone,
    action_geo_type, action_geo_name, action_geo_country_fips,
    date_added, source_url, source_file, loaded_at
)
FROM (
    SELECT $1, $2, $27, $29, $30,
           $31, $32, $33, $34, $35,
           $52, $53, $54,
           $60, $61, METADATA$FILENAME, CURRENT_TIMESTAMP()
    FROM @{STAGE}/{{day}}/
)
ON_ERROR = 'ABORT_STATEMENT'
"""


def connect():
    """Log in as the MBS_LOADER service user with its private key."""
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        private_key_file=os.path.expanduser(os.environ["SNOWFLAKE_PRIVATE_KEY_FILE"]),
        role="JMT_DEVELOPER",
        warehouse="JMT_WH",
        database="MBS_DB",
        schema="RAW",
    )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        day = sys.argv[1]
    else:
        day = (datetime.now(timezone.utc) - timedelta(days=1)).date().isoformat()

    local_folder = LOCAL_ROOT / day
    if not local_folder.exists():
        sys.exit(f"No local files for {day}. Run gdelt_events.py first.")

    conn = connect()
    cur = conn.cursor()
    try:
        # 1. Upload: local files -> stage (Snowflake gzips them automatically)
        print(f"Uploading files for {day} to @{STAGE}/{day}/ ...")
        cur.execute(
            f"PUT 'file://{local_folder.resolve()}/*.CSV' @{STAGE}/{day}/ "
            "AUTO_COMPRESS = TRUE OVERWRITE = FALSE PARALLEL = 8"
        )
        print(f"  {len(cur.fetchall())} files on stage")

        # 2. Load: stage -> RAW table (files already loaded are skipped automatically)
        print("Running COPY INTO ...")
        cur.execute(COPY_SQL.format(day=day))
        results = cur.fetchall()
        loaded = sum(row[3] for row in results if len(row) > 3 and isinstance(row[3], int))
        print(f"  {len(results)} file results, {loaded} rows loaded")

        # 3. Check: count what is in the table for that day's files
        cur.execute(f"SELECT COUNT(*) FROM {TABLE} WHERE source_file LIKE '{day}/%'")
        print(f"  rows in {TABLE} from {day}: {cur.fetchone()[0]}")
    finally:
        cur.close()
        conn.close()
    print("Done.")