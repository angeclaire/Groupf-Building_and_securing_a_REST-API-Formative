"""
Task 5 - Data Structures & Algorithms (DSA) Integration
-------------------------------------------------------
Compares three ways of finding a transaction by ID:
  1. Linear search      -> O(n)
  2. Dictionary lookup  -> O(1) average
  3. Binary search      -> O(log n)  (bonus: the "another algorithm" for the reflection)

Usage (from the repo root):
    python dsa/dsa_comparision.py
    python dsa/dsa_comparision.py path/to/modified_sms_v2.xml
"""

import os
import sys
import time
import bisect
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dsa.parse_xml import parse_sms_xml

# ----------------------------------------------------------------------
# 1. Loading data (same idea as Task 1: XML -> list of dictionaries)
# ----------------------------------------------------------------------
DEFAULT_XML_CANDIDATES = [
    os.path.join("data", "modified_sms_v2.xml"),
    os.path.join(os.path.dirname(__file__), "..", "data", "modified_sms_v2.xml"),
    "modified_sms_v2.xml",
]


def parse_xml(path):
    """Parse every <sms> element into a dict. Gives each record an integer id."""
    return parse_sms_xml(path)


def load_transactions(path=None):
    """Load from XML if found; otherwise fall back to generated demo records."""
    candidates = [path] if path else DEFAULT_XML_CANDIDATES
    for p in candidates:
        if p and os.path.exists(p):
            records = parse_xml(p)
            if records:
                print(f"[info] Loaded {len(records)} records from {os.path.normpath(p)}")
                return records
    print("[warn] XML file not found - using generated demo records.")
    return [
        {"id": i, "type": "payment", "amount": 1000 + i, "sender": f"user{i}",
         "receiver": f"shop{i}", "timestamp": "2024-01-01 10:00:00"}
        for i in range(1, 101)
    ]


def scale_up(records, target):
    """Repeat records with fresh unique ids so we can test bigger datasets."""
    if len(records) >= target:
        return records[:target]
    out = list(records)
    next_id = max(r["id"] for r in records) + 1
    while len(out) < target:
        clone = dict(records[len(out) % len(records)])
        clone["id"] = next_id
        next_id += 1
        out.append(clone)
    return out


# ----------------------------------------------------------------------
# 2. The search methods
# ----------------------------------------------------------------------
def linear_search(transactions, target_id):
    """Scan the list one by one until the id matches. O(n)."""
    for t in transactions:
        if t["id"] == target_id:
            return t
    return None


def build_dict(transactions):
    """id -> transaction. Built once (O(n)), then each lookup is O(1)."""
    return {t["id"]: t for t in transactions}


def dict_lookup(tx_dict, target_id):
    """Hash-table lookup by key. O(1) on average."""
    return tx_dict.get(target_id)


def build_sorted(transactions):
    """Sorted ids + matching records, for binary search."""
    ordered = sorted(transactions, key=lambda t: t["id"])
    return [t["id"] for t in ordered], ordered


def binary_search(sorted_ids, ordered, target_id):
    """Halve the search range each step. O(log n), needs sorted data."""
    i = bisect.bisect_left(sorted_ids, target_id)
    if i < len(sorted_ids) and sorted_ids[i] == target_id:
        return ordered[i]
    return None


# ----------------------------------------------------------------------
# 3. Benchmarking
# ----------------------------------------------------------------------
def time_it(func, ids, repeats):
    """Average time (microseconds) for one lookup, over `repeats` passes of `ids`."""
    start = time.perf_counter()
    for _ in range(repeats):
        for target in ids:
            func(target)
    elapsed = time.perf_counter() - start
    return elapsed / (repeats * len(ids)) * 1_000_000


def benchmark(transactions, repeats=200):
    all_ids = [t["id"] for t in transactions]
    # sample at most 200 ids evenly so big datasets stay fast
    step = max(1, len(all_ids) // 200)
    ids = all_ids[::step]
    if all_ids[-1] not in ids:
        ids.append(all_ids[-1])
    tx_dict = build_dict(transactions)
    sorted_ids, ordered = build_sorted(transactions)

    # sanity check: all methods must agree
    for i in ids:
        a = linear_search(transactions, i)
        b = dict_lookup(tx_dict, i)
        c = binary_search(sorted_ids, ordered, i)
        assert a is b is c, f"Methods disagree for id {i}"

    worst = [ids[-1]]  # last item = worst case for linear search
    results = {}
    for label, targets in (("average (all ids)", ids), ("worst case (last id)", worst)):
        reps = repeats if len(targets) > 1 else repeats * 50
        results[label] = {
            "Linear search": time_it(lambda x: linear_search(transactions, x), targets, reps),
            "Dictionary lookup": time_it(lambda x: dict_lookup(tx_dict, x), targets, reps),
            "Binary search": time_it(lambda x: binary_search(sorted_ids, ordered, x), targets, reps),
        }
    return results


def print_table(n, results, out):
    lines = [f"\n=== {n} records ==="]
    for label, row in results.items():
        lines.append(f"\n  Case: {label}")
        lines.append(f"  {'Method':<20}{'Time/lookup (us)':>20}{'Speed vs linear':>20}")
        base = row["Linear search"]
        for method, t in row.items():
            speed = f"{base / t:,.1f}x" if method != "Linear search" else "1.0x"
            lines.append(f"  {method:<20}{t:>20.4f}{speed:>20}")
    text = "\n".join(lines)
    print(text)
    out.append(text)


def main():
    xml_path = sys.argv[1] if len(sys.argv) > 1 else None
    base = load_transactions(xml_path)

    sizes = [20, len(base), 1_000, 10_000, 100_000]
    sizes = sorted(set(sizes))
    out = []
    for n in sizes:
        data = scale_up(base, n) if n > len(base) else base[:n]
        repeats = 200 if n <= 1_000 else (20 if n <= 10_000 else 2)
        print_table(len(data), benchmark(data, repeats), out)

    result_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.txt")
    with open(result_path, "w") as f:
        f.write("\n".join(out))
    print(f"\n[info] Results saved to {result_path}")


if __name__ == "__main__":
    main()