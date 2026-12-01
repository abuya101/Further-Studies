def check_summary_totals(summary):
    #Count call records classified by the processing function
    classified_records = (
        summary["valid_call_count"] + summary["invalid_calls"] + summary["duplicate_calls"]
    )

    #Every input record must nelong to exactly one category
    if summary["total_calls"] != classified_records:
        raise ValueError(
            "Record reconciliation failed: "
            f"read {summary['total_calls']} records, "
            f"but classified {classified_records}"
        )

    #The valid counter must match the actual cleaned record list
    if summary["valid_call_count"] != len(summary["valid_calls"]):
        raise ValueError(
            "Valid-call count does not match the cleaned record list."
        )

    #The daily breakdown must agree with the overall missed-call count
    daily_missed_total = sum(summary["missed_by_day"].values())

    if summary["missed_calls"] != daily_missed_total:
        raise ValueError(
            "Missed-call reconciliation failed: "
            f"overall count is {summary['missed_calls']}, "
            f"but daily counts total {daily_missed_total}."
        )


def check_invalid_percentage(summary, maximum_percent):
    #Reject a configuration value outside the possible percentage range
    if not 0 <= maximum_percent <= 100:
        raise ValueError("Maximum invalid percentage must be from 0 to 100.")

    total = summary["total_calls"]
    invalid = summary["invalid_calls"]

    #Avoid division by zero when the file contains no records
    if total == 0:
        invalid_percent = 0
    else:
        invalid_percent = (invalid / total) * 100

    #Compare the full value before running it for reporting
    if invalid_percent > maximum_percent:
        raise ValueError(
            "Data quality limit exceeded: "
            f"{invalid_percent:.2f}% invalid records"
            f"maximum allowed is {maximum_percent:.2f}%"
        )

    return invalid_percent

def check_input_volume(summary, minimum_records):
    #Reject an invalid config value
    if minimum_records < 1:
        raise ValueError("Minimum inptu records must be at least 1")

    #Compare the number of input records with our requirement
    actual_records = summary["total_calls"]

    if actual_records < minimum_records:
        raise ValueError(
            "Input volume check failed: "
            f"received {actual_records} records"
            f"expected at least {minimum_records}"
        )