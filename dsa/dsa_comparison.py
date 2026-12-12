"""Task 5 - Data Structures and Algorithms.

Compares two ways of finding a transaction by its ID:

    Linear search      O(n)         check the list one record at a time
    Dictionary lookup  O(1) average jump straight to the record using its key

Binary search, O(log n), is included as the suggested alternative.

Run from the project root:
    python dsa/dsa_comparison.py

The output is printed and also saved to dsa/results.txt.
"""
import sys
import timeit
from pathlib import Path

from parse_xml import parse_sms_xml

DSA_DIR = Path(__file__).resolve().parent
XML_PATH = DSA_DIR.parent / "data" / "modified_sms_v2.xml"
RESULTS_PATH = DSA_DIR / "results.txt"

SAMPLE_SIZE = 20   # the assignment asks for at least 20 records
SAMPLE_LOOKUPS = 10_000  # repeats per search for the 20-record test
FULL_LOOKUPS = 100       # fewer repeats for the full dataset (many more IDs)
ROUNDS = 5         # the fastest round is kept, to reduce background noise


def linear_search(transactions, target_id):
    """Return the record with target_id, checking the list from the start."""
    for transaction in transactions:
        if transaction["id"] == target_id:
            return transaction
    return None


def dictionary_lookup(transactions_by_id, target_id):
    """Return the record with target_id from an id -> transaction dictionary."""
    return transactions_by_id.get(target_id)


def binary_search(sorted_transactions, target_id):
    """Return the record with target_id by halving a list sorted by id."""
    low, high = 0, len(sorted_transactions) - 1
    while low <= high:
        middle = (low + high) // 2
        current_id = sorted_transactions[middle]["id"]
        if current_id == target_id:
            return sorted_transactions[middle]
        if current_id < target_id:
            low = middle + 1
        else:
            high = middle - 1
    return None


def time_search(search, data, target_id, lookups):
    """Return the time of one search in microseconds."""
    timer = timeit.Timer(lambda: search(data, target_id))
    fastest = min(timer.repeat(repeat=ROUNDS, number=lookups))
    return fastest / lookups * 1_000_000


def compare(transactions, lookups):
    """Time all three searches for every ID in the list.

    Returns one (id, linear, dictionary, binary) row per record.
    """
    # Both structures are built once, before timing starts.
    transactions_by_id = {t["id"]: t for t in transactions}
    sorted_transactions = sorted(transactions, key=lambda t: t["id"])

    rows = []
    for transaction in transactions:
        target_id = transaction["id"]

        # All three methods must find the same record.
        found = (
            linear_search(transactions, target_id),
            dictionary_lookup(transactions_by_id, target_id),
            binary_search(sorted_transactions, target_id),
        )
        if any(record is not transaction for record in found):
            raise RuntimeError(f"Search methods failed for ID {target_id}")

        rows.append((
            target_id,
            time_search(linear_search, transactions, target_id, lookups),
            time_search(dictionary_lookup, transactions_by_id, target_id, lookups),
            time_search(binary_search, sorted_transactions, target_id, lookups),
        ))
    return rows


def averages(rows):
    """Return the average linear, dictionary and binary times."""
    return [sum(row[column] for row in rows) / len(rows) for column in (1, 2, 3)]


def summary(title, rows):
    """Build the table of average times for one dataset."""
    linear, dictionary, binary = averages(rows)
    lines = [
        "",
        title,
        f"{'Method':<20}{'Average time (us)':>20}{'Times faster':>15}",
    ]
    for name, time_taken in (
        ("Linear search", linear),
        ("Dictionary lookup", dictionary),
        ("Binary search", binary),
    ):
        lines.append(f"{name:<20}{time_taken:>20.4f}{linear / time_taken:>14.1f}x")
    return lines


def main():
    if not XML_PATH.exists():
        sys.exit(f"Data file not found: {XML_PATH}")
    transactions = parse_sms_xml(XML_PATH)
    if len(transactions) < SAMPLE_SIZE:
        sys.exit(f"Need at least {SAMPLE_SIZE} records, found {len(transactions)}")

    sample_rows = compare(transactions[:SAMPLE_SIZE], SAMPLE_LOOKUPS)

    lines = [
        f"Search time for each of the first {SAMPLE_SIZE} records (microseconds)",
        f"{'ID':>6}{'Linear':>12}{'Dictionary':>12}{'Binary':>12}",
    ]
    for target_id, linear, dictionary, binary in sample_rows:
        lines.append(f"{target_id:>6}{linear:>12.4f}{dictionary:>12.4f}{binary:>12.4f}")
    lines += summary(f"Average over {SAMPLE_SIZE} records", sample_rows)

    # The full dataset shows how each method behaves as the list grows.
    full_rows = compare(transactions, FULL_LOOKUPS)
    lines += summary(f"Average over all {len(transactions)} records", full_rows)

    report = "\n".join(lines)
    print(report)
    RESULTS_PATH.write_text(report + "\n", encoding="utf-8")
    print(f"\nResults saved to {RESULTS_PATH}")


if __name__ == "__main__":
    main()