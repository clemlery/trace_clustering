"""Compare a results CSV with its committed version (git HEAD), ignoring row order and timing columns.

Usage (from the repository root):
    .venv/bin/python handoff/compare_csv.py results/log_checks.csv log metric
    .venv/bin/python handoff/compare_csv.py results/log_stats.csv log
    .venv/bin/python handoff/compare_csv.py results/table8_validation.csv variant measure pair
    .venv/bin/python handoff/compare_csv.py results/distances_report.csv log measure
"""

import io
import subprocess
import sys

import pandas as pd


def main():
    path, keys = sys.argv[1], sys.argv[2:]
    head = subprocess.run(["git", "show", f"HEAD:{path}"], capture_output=True, text=True, check=True).stdout
    old = pd.read_csv(io.StringIO(head))
    new = pd.read_csv(path)
    ignored = [c for c in new.columns if c.startswith("time_") or c == "runtime_s"]
    old = old.drop(columns=ignored, errors="ignore").set_index(keys).sort_index()
    new = new.drop(columns=ignored, errors="ignore").set_index(keys).sort_index()
    if list(old.columns) != list(new.columns) or not old.index.equals(new.index):
        print(f"DIFFERENT structure in {path}")
        sys.exit(1)
    diff = old.compare(new)
    if diff.empty:
        print(f"OK {path}: identical values (ignoring row order and {ignored or 'no'} timing columns)")
    else:
        print(f"DIFFERENT values in {path}:\n{diff}")
        sys.exit(1)


if __name__ == "__main__":
    main()
