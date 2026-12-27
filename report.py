"""Reproduce the published aggregates in SQLite without network access."""

import csv
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMAS = {
    "daily": "month TEXT PRIMARY KEY, warm INTEGER, hot INTEGER",
    "funnel": "segment TEXT PRIMARY KEY, entered INTEGER, dialogue INTEGER, "
              "ordered INTEGER, paid_14d INTEGER",
    "scenario": "launch_average INTEGER, launch_peak INTEGER, hot_peak INTEGER, "
                "hours_per_day INTEGER, hours_per_person INTEGER, reserve_percent INTEGER",
}


def load(db):
    for table, schema in SCHEMAS.items():
        db.execute(f"CREATE TABLE {table} ({schema})")
        columns = [row[1] for row in db.execute(f"PRAGMA table_info({table})")]
        with (ROOT / "data" / f"{table}.csv").open(encoding="utf-8-sig", newline="") as src:
            rows = csv.reader(src)
            if next(rows) != columns:
                raise ValueError(f"{table}.csv does not match the SQL schema")
            params = ", ".join("?" for _ in columns)
            db.executemany(f"INSERT INTO {table} VALUES ({params})", rows)
    db.executescript((ROOT / "metrics.sql").read_text(encoding="utf-8"))


def main():
    with closing(sqlite3.connect(":memory:")) as db:
        load(db)
        for view in ("traffic", "conversion", "peak", "staffing"):
            cursor = db.execute(f"SELECT * FROM {view} ORDER BY 1")
            print(f"\n{view}")
            print(" | ".join(field[0] for field in cursor.description))
            for row in cursor:
                print(" | ".join(map(str, row)))


if __name__ == "__main__":
    main()
