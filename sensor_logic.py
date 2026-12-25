"""Sensor monitor logic (simulated, synthetic data). Standard library only."""
import csv, math, re, sys
from datetime import datetime, timedelta

FIELDS = ["sample_id", "timestamp", "sensor", "value", "threshold", "status"]
SENSORS = {"voltage", "current", "temperature"}
STATUSES = {"open", "pending", "closed"}
LOW, HIGH = 0, 100                  # assumed valid range (inclusive)
INTERVAL = timedelta(hours=1)       # assumed sampling interval
EXPECTED_IDS = range(1, 25)         # SAMPLE-0001 .. SAMPLE-0024


def check_row(row, seen):
    """Return a list of errors for one record. Never fills in missing data."""
    errors = []
    if None in row:
        errors.append("EXTRA_FIELDS")
    v = {f: (row.get(f) or "").strip() for f in FIELDS}
    errors += [f"MISSING:{f}" for f in FIELDS if not v[f]]
    sid = v["sample_id"]
    if sid:
        if not re.fullmatch(r"SAMPLE-[0-9]{4}", sid):
            errors.append("BAD_ID")
        elif sid in seen:
            errors.append("DUPLICATE_ID")
        seen.add(sid)
    if v["timestamp"]:
        try:
            datetime.strptime(v["timestamp"], "%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            errors.append("BAD_TIMESTAMP")
    if v["sensor"] and v["sensor"] not in SENSORS:
        errors.append("UNKNOWN_SENSOR")
    if v["status"] and v["status"] not in STATUSES:
        errors.append("UNKNOWN_STATUS")
    for f in ("value", "threshold"):
        if v[f]:
            try:
                n = float(v[f])
            except ValueError:
                errors.append(f"NOT_NUMBER:{f}")
                continue
            if not math.isfinite(n):
                errors.append(f"NOT_NUMBER:{f}")
            elif not LOW <= n <= HIGH:
                errors.append(f"OUT_OF_RANGE:{f}")
    return errors


def find_gaps(rows):
    """Missing sample IDs, and time gaps between consecutive records."""
    ids = {(r.get("sample_id") or "").strip() for r in rows}
    missing = [f"SAMPLE-{i:04d}" for i in EXPECTED_IDS if f"SAMPLE-{i:04d}" not in ids]
    times = []
    for r in rows:
        try:
            times.append(datetime.strptime((r.get("timestamp") or "").strip(), "%Y-%m-%dT%H:%M:%SZ"))
        except ValueError:
            pass
    times.sort()
    gaps = sum(b - a > INTERVAL for a, b in zip(times, times[1:]))
    return missing, gaps


def process(path):
    """Return (file_status, record_results, missing_ids, time_gap_count)."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            header, rows = reader.fieldnames, list(reader)
    except FileNotFoundError:
        return "FILE_NOT_FOUND", [], [], 0
    if header is None:
        return "EMPTY_FILE", [], [], 0
    if sorted(header) != sorted(FIELDS):
        return "BAD_HEADER", [], [], 0
    if not rows:
        return "NO_DATA", [], [], 0
    seen, results = set(), []
    for row in rows:
        errors = check_row(row, seen)
        if errors:
            result = "INVALID"
        else:
            result = "ALARM" if float(row["value"]) > float(row["threshold"]) else "NORMAL"
        results.append({**{f: row.get(f) for f in FIELDS}, "result": result, "errors": ";".join(errors)})
    missing, gaps = find_gaps(rows)
    return "OK", results, missing, gaps


def summary(path):
    status, res, missing, gaps = process(path)
    count = lambda k: sum(r["result"] == k for r in res)
    errs = "|".join(f'{r["sample_id"]}:{r["errors"]}' for r in res if r["errors"])
    return (f"file={status}; records={len(res)}; alarm={count('ALARM')}; normal={count('NORMAL')}; "
            f"invalid={count('INVALID')}; missing={','.join(missing) or 'none'}; gaps={gaps}; errors={errs or 'none'}")


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "input/practice-data.csv"
    status, res, missing, gaps = process(src)
    print(summary(src))
    if status != "OK":
        sys.exit(1)
    with open("output/sensor-results.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, FIELDS + ["result", "errors"])
        w.writeheader()
        w.writerows(res)
