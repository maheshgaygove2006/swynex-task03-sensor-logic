"""Creates synthetic test inputs, runs them, and records expected vs observed."""
import csv, json, sys
from pathlib import Path
from sensor_logic import FIELDS, process, summary

base = list(csv.DictReader(open("input/practice-data.csv", newline="", encoding="utf-8-sig")))

def make(name, rows):
    p = Path("tests") / f"{name}.csv"
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        w.writerows(rows)
    return str(p)

def edit(i, **changes):
    rows = [dict(r) for r in base]
    rows[i].update(changes)
    return rows

def exp(records=24, alarm=13, normal=11, invalid=0, missing="none", gaps=0, errors="none", file="OK"):
    return (f"file={file}; records={records}; alarm={alarm}; normal={normal}; invalid={invalid}; "
            f"missing={missing}; gaps={gaps}; errors={errors}")

def nodata(file):
    return exp(0, 0, 0, file=file)

# SAMPLE-0001 is normally NORMAL (42 <= 60), so one bad edit gives normal=10.
def bad(error):
    return exp(normal=10, invalid=1, errors=f"SAMPLE-0001:{error}")

Path("tests/empty-file.csv").write_text("")
cases = [
  ("T01", "Normal input", "input/practice-data.csv", exp()),
  ("T02", "Missing or empty input: header only", make("header-only", []), nodata("NO_DATA")),
  ("T03", "Constraint violation: value 150", make("value-high", edit(0, value="150")), bad("OUT_OF_RANGE:value")),
  ("T04", "Value below range: -1", make("value-low", edit(0, value="-1")), bad("OUT_OF_RANGE:value")),
  ("T05", "Threshold out of range: 101", make("threshold-high", edit(0, threshold="101")), bad("OUT_OF_RANGE:threshold")),
  ("T06", "Blank value field", make("blank-value", edit(0, value="")), bad("MISSING:value")),
  ("T07", "Missing middle sample 0005 (NORMAL)", make("missing-middle", base[:4] + base[5:]),
      exp(23, 13, 10, missing="SAMPLE-0005", gaps=1)),
  ("T08", "Missing last sample 0024 (ALARM)", make("missing-last", base[:-1]),
      exp(23, 12, 11, missing="SAMPLE-0024")),
  ("T09", "Non-numeric value", make("text-value", edit(0, value="abc")), bad("NOT_NUMBER:value")),
  ("T10", "NaN value", make("nan-value", edit(0, value="nan")), bad("NOT_NUMBER:value")),
  ("T11", "Boundary: value 0", make("boundary-0", edit(0, value="0")), exp()),
  ("T12", "Boundary: value 100 (alarm)", make("boundary-100", edit(0, value="100")), exp(alarm=14, normal=10)),
  ("T13", "Value equals threshold", make("equal", edit(0, value="60")), exp()),
  ("T14", "Duplicate sample", make("duplicate", base + [base[0]]),
      exp(25, 13, 11, 1, errors="SAMPLE-0001:DUPLICATE_ID")),
  ("T15", "Zero-byte file", "tests/empty-file.csv", nodata("EMPTY_FILE")),
  ("T16", "File does not exist", "tests/no-such-file.csv", nodata("FILE_NOT_FOUND")),
]

rows = []
for tid, name, path, expected in cases:
    observed = summary(path)
    rows.append({"test_id": tid, "test_case": name, "expected": expected, "observed": observed,
                 "pass_fail": "PASS" if observed == expected else "FAIL",
                 "evidence": f"{path}; output/test-log.txt"})

# T17: JSON mock input holds the same records as the CSV
j = [{k: str(v) for k, v in r.items()} for r in json.load(open("input/mock-input.json"))]
rows.append({"test_id": "T17", "test_case": "mock-input.json matches practice CSV", "expected": "identical",
             "observed": "identical" if j == base else "different",
             "pass_fail": "PASS" if j == base else "FAIL", "evidence": "input/mock-input.json; output/test-log.txt"})

with open("output/test-results.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, rows[0].keys()); w.writeheader(); w.writerows(rows)
passed = sum(r["pass_fail"] == "PASS" for r in rows)
log = "".join(f'{r["test_id"]} {r["pass_fail"]} {r["test_case"]}\n  expected: {r["expected"]}\n  observed: {r["observed"]}\n' for r in rows)
log = "SYNTHETIC DATA TEST LOG\n" + log + f"TOTAL: {passed}/{len(rows)} passed\n"
Path("output/test-log.txt").write_text(log, encoding="utf-8")
print(log)
sys.exit(passed != len(rows))
