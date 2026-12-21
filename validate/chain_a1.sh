#!/bin/sh
# Amendment 1 chain: run-3, its summary and record, then validation and rerun; stops on the first failure.
P=.
T=../../toolkit
PY=$P/environment/.venv/bin/python
cd $T && python3 -m prt heavy -- $PY $P/scripts/receipt_run_a1.py run-3 || { echo "run-3 failed"; exit 1; }
$PY -B $P/scripts/summarize_run.py run-3 > $P/validate/run-3-summary.log 2>&1 || { echo "summarize failed"; exit 1; }
$PY -B $P/scripts/write_run_record_a1.py run-3 > $P/validate/run-3-record.log 2>&1 || { echo "record failed"; exit 1; }
cd $T && python3 -m prt heavy -- $PY -B $P/validate/validate_amendment1.py --run $P/results/run-3 --record $P/results/amendment-1-run.json --out $P/results/amendment-1-validation.json > $P/validate/amendment-1-validation.log 2>&1
echo "validation exit $?"
cd $T && python3 -m prt heavy -- python3 $P/validate/rerun_clean_a1.py run-4 > $P/validate/rerun-run-4.log 2>&1
echo "rerun exit $?"
