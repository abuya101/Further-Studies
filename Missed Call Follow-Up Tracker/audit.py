import sqlite3
from datetime import datetime, timezone
from uuid import uuid4

def start_run(filename, source_file):
    # Give this execution its own unique identifier
    run_id = str(uuid4())

    # Record the start time in UTC
    started_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    connection = sqlite3.connect(filename)

    try:
        # Create a separate table for pipeline execution history.
        # Counts stay NULL until we have measured them.
        connection.execute(
         """
            CREATE TABLE IF NOT EXISTS pipeline_runs (
                run_id TEXT PRIMARY KEY NOT NULL,
                source_file TEXT NOT NULL,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                status TEXT NOT NULL
                    CHECK (status IN ('running', 'succeeded', 'failed')),
                total_records INTEGER,
                valid_records INTEGER,
                invalid_records INTEGER,
                duplicate_records INTEGER,
                inserted_records INTEGER,
                error_message TEXT
            )
        """
        )
        # Insert one audit record before processing the CSV.
        # Unspecified columns receive NULL.
        connection.execute("""
            INSERT INTO pipeline_runs (
                run_id,
                source_file,
                started_at,
                status
            )
            VALUES (?, ?, ?, ?)
        """, (
            run_id,
            str(source_file),
            started_at,
            "running",
        ))
        # Save the starting record immediately
        connection.commit()

    except sqlite3.Error:
        connection.rollback()
        raise
    finally:
        connection.close()

    return run_id

def finish_successful_run(filename, run_id, summary):
    #Record when processing finished
    finished_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    connection = sqlite3.connect(filename)

    try:
        # Update the existing row for this execution.
        # The WHERE clause prevents changing other runs.
        cursor = connection.execute("""
            UPDATE pipeline_runs
            SET finished_at = ?,
                status = 'succeeded',
                total_records = ?,
                valid_records = ?,
                invalid_records = ?,
                duplicate_records = ?,
                inserted_records = ?
            WHERE run_id = ? AND status = 'running'
        """, (
            finished_at,
            summary["total_calls"],
            summary["valid_call_count"],
            summary["invalid_calls"],
            summary["duplicate_calls"],
            summary["inserted_calls"],
            run_id,
        ))
        #Only one running audit record should be updated
        if cursor.rowcount != 1:
            raise ValueError(
                f"Exected one running audit record for run {run_id}"
            )
        connection.commit()

    except (sqlite3.Error, ValueError):
        #Undo the udate if it cannot be completed correctly
        connection.rollback()
        raise
    finally:
        connection.close()

def finish_failed_run(filename, run_id, error_message, summary=None):
    #Record when the failure was handled
    finished_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    # If processing never returned a summary, counts remain unknown.
    # Python None becomes SQL NULL.
    connection = sqlite3.connect(filename)
    counts = summary if summary is not None else {}

    try:
                # Update this execution only, leaving other audit rows unchanged
        cursor = connection.execute("""
            UPDATE pipeline_runs
            SET finished_at = ?,
                status = 'failed',
                total_records = ?,
                valid_records = ?,
                invalid_records = ?,
                duplicate_records = ?,
                inserted_records = ?,
                error_message = ?
            WHERE run_id = ? AND status = 'running'
        """, (
            finished_at,
            counts.get("total_calls"),
            counts.get("valid_call_count"),
            counts.get("invalid_calls"),
            counts.get("duplicate_calls"),
            counts.get("inserted_calls"),
            str(error_message),
            run_id,
        ))

        # Confirm that we updated exactly one running execution
        if cursor.rowcount != 1:
            raise ValueError(
                f"Expected one running audit record for run {run_id}."
            )

        connection.commit()

    except (sqlite3.Error, ValueError):
        connection.rollback()
        raise

    finally:
        connection.close()