import sqlite3
from pathlib import Path


database_file = Path(__file__).resolve().parent / "calls.db"
connection = sqlite3.connect(database_file)

try:
        # Retrieve recent executions and their final measurements
    rows = connection.execute("""
        SELECT run_id, status, started_at, finished_at,
               total_records, valid_records, inserted_records
        FROM pipeline_runs
        ORDER BY rowid DESC
        LIMIT 5
    """).fetchall()

    for row in rows:
        (
            run_id,
            status,
            started_at,
            finished_at,
            total,
            valid,
            inserted,
        ) = row

        print(f"\nRun: {run_id}")
        print(f"Status: {status}")
        print(f"Started: {started_at}")
        print(f"Finished: {finished_at}")
        print(f"Input: {total} | Valid: {valid} | Inserted: {inserted}")
finally:
    connection.close()

