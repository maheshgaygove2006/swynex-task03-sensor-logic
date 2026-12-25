# Task 03: Test sensor logic

All data is synthetic. This is a simulated sensor monitor.

## Tools and setup
Python 3.8 or newer, standard library only. Run from this folder:

    python sensor_logic.py     # input -> output/sensor-results.csv
    python run_tests.py        # creates tests/, output/test-results.csv, output/test-log.txt

## Workflow
input/practice-data.csv -> field checks -> alarm logic -> missing-sample check -> output/sensor-results.csv

## Baseline
The preceding task's output was not used. A small baseline was rebuilt from the supplied input.

## Assumptions (not given in the brief)
- value and threshold must be 0 to 100 inclusive. Units are not specified in the data dictionary.
- ALARM when value > threshold; equal is NORMAL.
- IDs SAMPLE-0001 to SAMPLE-0024 are expected, one record per hour across all sensors.
- Allowed sensors: voltage, current, temperature. Allowed statuses: open, pending, closed.
- status does not affect the alarm result.
- Missing or bad data is reported as INVALID and never replaced.

## Changes to data
Original files are unchanged. The output adds `result` and `errors`. Test files in tests/ are edited synthetic copies.

## Limitations
- The expected ID range is fixed for this data set.
- Time gaps are only found between records, not before the first or after the last (the ID check covers those here).
- One range applies to all sensor types; real sensors need separate limits.
- Tested as a software simulation only, with no hardware or real-time behaviour.
