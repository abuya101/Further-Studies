import csv
import logging
import sqlite3
from pathlib import Path

from validation import (
    is_valid_status,
    is_valid_duration,
    is_valid_date,
    is_valid_call_id,
    validate_columns,
    has_complete_row,
)

from reporting import save_summary, export_callback_candidates

from database import (
    initialize_database,
    save_calls,
    count_stored_calls,
    get_missed_calls_by_day,
    get_callback_candidates,
)

from config import (
    CALLBACK_THRESHOLD,
    MAX_INVALID_PERCENT,
    MIN_INPUT_RECORDS,
)

# The function name is finish_failed_run, not finished_failed_run.
from audit import (
    start_run,
    finish_successful_run,
    finish_failed_run,
)

from quality import (
    check_summary_totals,
    check_invalid_percentage,
    check_input_volume,
)


def summarize_calls(filename):
    """Read the CSV, validate records and collect cleaned calls."""

    # Start fresh counters for this input file.
    total_calls = 0
    missed_calls = 0
    invalid_calls = 0
    duplicate_calls = 0

    # Track IDs encountered during this run.
    # Our current policy keeps the first occurrence of each ID.
    seen_call_ids = set()

    # Collect cleaned records and daily missed-call counts.
    valid_calls = []
    missed_by_day = {}

    # The file closes automatically when this block finishes.
    with open(filename, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        # Stop processing if required columns are missing.
        validate_columns(reader.fieldnames)

        for call in reader:
            # Count every input record, including rejected records.
            total_calls += 1

            # Check row structure before accessing individual values.
            if not has_complete_row(call):
                invalid_calls += 1
                logging.warning(
                    "CSV line %s: missing or extra fields",
                    reader.line_num,
                )
                continue

            # Clean and validate the identifier.
            call_id = call["call_id"].strip()

            if not is_valid_call_id(call_id):
                invalid_calls += 1
                logging.warning(
                    "CSV line %s: missing call ID",
                    reader.line_num,
                )
                continue

            # Skip repeated IDs within this CSV.
            if call_id in seen_call_ids:
                duplicate_calls += 1
                logging.warning(
                    "CSV line %s: duplicate call skipped: %s",
                    reader.line_num,
                    call_id,
                )
                continue

            seen_call_ids.add(call_id)

            # Standardise status before validating it.
            status = call["status"].strip().lower()

            if not is_valid_status(status):
                invalid_calls += 1
                logging.warning(
                    "CSV line %s: invalid status in call %s: %r",
                    reader.line_num,
                    call_id,
                    call["status"],
                )
                continue

            # Reject durations that are not non-negative whole numbers.
            if not is_valid_duration(call["duration_seconds"]):
                invalid_calls += 1
                logging.warning(
                    "CSV line %s: invalid duration in call %s: %r",
                    reader.line_num,
                    call_id,
                    call["duration_seconds"],
                )
                continue

            # Validate and store the same cleaned date.
            call_date = call["date"].strip()

            if not is_valid_date(call_date):
                invalid_calls += 1
                logging.warning(
                    "CSV line %s: invalid date in call %s: %r",
                    reader.line_num,
                    call_id,
                    call["date"],
                )
                continue

            # Build a consistently formatted record.
            # Phone numbers stay as text to preserve leading zeros.
            cleaned_call = {
                "call_id": call_id,
                "date": call_date,
                "customer": call["customer"].strip(),
                "phone": call["phone"].strip(),
                "status": status,
                "duration_seconds": int(call["duration_seconds"]),
            }

            # Both answered and missed calls belong in the valid list.
            valid_calls.append(cleaned_call)

            # Only missed calls increase these counters.
            if status == "missed":
                missed_calls += 1

                if call_date not in missed_by_day:
                    missed_by_day[call_date] = 0

                missed_by_day[call_date] += 1

    return {
        "total_calls": total_calls,
        "missed_calls": missed_calls,
        "invalid_calls": invalid_calls,
        "duplicate_calls": duplicate_calls,
        "valid_call_count": len(valid_calls),
        "valid_calls": valid_calls,
        "missed_by_day": missed_by_day,
    }


if __name__ == "__main__":
    # Build all paths relative to this script.
    project_folder = Path(__file__).resolve().parent
    data_file = project_folder / "calls.csv"
    database_file = project_folder / "calls.db"
    report_file = project_folder / "summary.json"
    callback_file = project_folder / "callback_candidates.csv"
    log_file = project_folder / "tracker.log"

    # Append progress and error details to the log.
    logging.basicConfig(
        filename=log_file,
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        encoding="utf-8",
    )

    logging.info("Import started")

    # Create the audit record before reading the input.
    try:
        run_id = start_run(database_file, data_file)

    except sqlite3.Error:
        logging.exception("Could not create the pipeline audit record")
        print("Could not start run auditing. Check tracker.log.")
        raise SystemExit(1)

    logging.info("Run %s started", run_id)
    print("Audit run created:", run_id)

    # Counts remain unknown until CSV processing returns a summary.
    summary = None

    try:
        summary = summarize_calls(data_file)

        # Quality gate 1: require enough input records.
        check_input_volume(summary, MIN_INPUT_RECORDS)

        # Quality gate 2: confirm the counts agree.
        check_summary_totals(summary)
        logging.info("Run %s: reconciliation checks passed", run_id)

        # Quality gate 3: limit the proportion of invalid records.
        invalid_percent = check_invalid_percentage(
            summary,
            MAX_INVALID_PERCENT,
        )

        summary["invalid_percent"] = round(invalid_percent, 2)
        summary["max_invalid_percent"] = MAX_INVALID_PERCENT

        logging.info(
            "Run %s: quality checks passed | invalid=%.2f%% | limit=%.2f%%",
            run_id,
            invalid_percent,
            MAX_INVALID_PERCENT,
        )

    except FileNotFoundError:
        logging.error(
            "Run %s: input file missing: %s",
            run_id,
            data_file,
        )

        try:
            # No summary is available if opening the input failed.
            finish_failed_run(
                database_file,
                run_id,
                f"Input file not found: {data_file}",
                summary,
            )

        except (sqlite3.Error, ValueError):
            # An audit failure must not hide the original input problem.
            logging.exception(
                "Run %s: failure audit update failed",
                run_id,
            )

        print(f"Input file not found: {data_file}")
        raise SystemExit(1)

    except ValueError as error:
        logging.error(
            "Run %s: input or quality check failed: %s",
            run_id,
            error,
        )

        try:
            # Preserve measured counts if a quality check rejected the batch.
            finish_failed_run(
                database_file,
                run_id,
                error,
                summary,
            )

        except (sqlite3.Error, ValueError):
            logging.exception(
                "Run %s: failure audit update failed",
                run_id,
            )

        print(f"Input or quality check failed: {error}")
        raise SystemExit(1)

    else:
        # Load data only after the input and quality checks succeed.
        try:
            initialize_database(database_file)

            inserted_calls = save_calls(
                database_file,
                summary["valid_calls"],
            )

            # Retain the committed insert count before further queries.
            summary["inserted_calls"] = inserted_calls
            summary["existing_calls"] = (
                summary["valid_call_count"] - inserted_calls
            )

            summary["stored_calls"] = count_stored_calls(database_file)

            summary["database_missed_by_day"] = (
                get_missed_calls_by_day(database_file)
            )

            summary["callback_candidates"] = get_callback_candidates(
                database_file,
                threshold=CALLBACK_THRESHOLD,
            )

            summary["callback_threshold"] = CALLBACK_THRESHOLD

        except sqlite3.Error:
            # Database failure auditing will be added in our next lesson.
            logging.exception(
                "Run %s: database operations failed",
                run_id,
            )
            print("Database operation failed. Check tracker.log.")
            raise SystemExit(1)

        # Generate both reports after database operations succeed.
        try:
            save_summary(summary, report_file)

            export_callback_candidates(
                summary["callback_candidates"],
                callback_file,
            )

        except OSError:
            # Report failure auditing will also be added next.
            logging.exception(
                "Run %s: report writing failed",
                run_id,
            )
            print("Could not save a report. Check tracker.log.")
            raise SystemExit(1)

        # Mark success only after loading and both exports finish.
        try:
            finish_successful_run(database_file, run_id, summary)

        except (sqlite3.Error, ValueError):
            logging.exception(
                "Run %s: processing finished, but audit update failed",
                run_id,
            )
            print(
                "Data and reports were saved, "
                "but the audit update failed. Check tracker.log."
            )
            raise SystemExit(1)

        logging.info(
            "Run %s completed | total=%s valid=%s invalid=%s duplicate=%s",
            run_id,
            summary["total_calls"],
            summary["valid_call_count"],
            summary["invalid_calls"],
            summary["duplicate_calls"],
        )

        # Display the final import counters.
        print("Total calls:", summary["total_calls"])
        print("Missed calls:", summary["missed_calls"])
        print("Invalid calls:", summary["invalid_calls"])
        print("Duplicate calls:", summary["duplicate_calls"])
        print("Valid calls:", summary["valid_call_count"])
        print("New calls saved:", summary["inserted_calls"])
        print("Calls already stored:", summary["existing_calls"])
        print("Total calls in database:", summary["stored_calls"])

        print("\nMissed calls by day — current CSV:")

        for call_date, count in summary["missed_by_day"].items():
            print(f"{call_date}: {count}")

        print("\nMissed calls by day — database:")

        for call_date, count in summary["database_missed_by_day"].items():
            print(f"{call_date}: {count}")

        print("\nCallback candidates — database:")
        candidates = summary["callback_candidates"]

        if not candidates:
            print("No callback candidates found.")
        else:
            for candidate in candidates:
                phone = candidate["phone"]
                count = candidate["missed_count"]
                priority = candidate["priority"]

                print(
                    f"{phone}: {count} missed calls | Priority: {priority}"
                )