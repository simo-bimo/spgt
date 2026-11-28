"""Verify BenchExec correctness-run output against known small-instance results.

Use on all spgt-correctness.*.results.*.xml.bz2 files from one run.
This verifies solver-reported status and policy size, not controller semantics.
"""

import argparse
import bz2
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

EXPECTED = {
    "sas-p01": ("acrobatics_01.yml", 4),
    "sas-p02": ("acrobatics_02.yml", 8),
    "sas-p03": ("acrobatics_03.yml", 16),
    "manual-p03": ("acrobatics_03.yml", 16),
    "since-p01": ("acrobatics_01.yml", 3),
    "negated-since-p01": ("acrobatics_01.yml", 2),
    "nested-since-p01": ("acrobatics_01.yml", 3),
    "yesterday-p01": ("acrobatics_01.yml", 3),
}


def verify(paths):
    seen = {}
    errors = []
    for path in paths:
        path = Path(path)
        with (bz2.open(path, "rb") if path.suffix == ".bz2" else path.open("rb")) as handle:
            root = ET.parse(handle).getroot()
        if root.get("benchmarkname") != "spgt-correctness":
            errors.append(f"{path}: unexpected benchmark name {root.get('benchmarkname')!r}")
            continue
        key = (root.get("name") or "").split(".")[0]
        if key not in EXPECTED:
            errors.append(f"{path}: unexpected run definition {key!r}")
            continue
        if key in seen:
            errors.append(f"{path}: duplicate run definition {key}")
            continue
        runs = root.findall("run")
        if len(runs) != 1:
            errors.append(f"{path}: expected one task for {key}, got {len(runs)}")
            continue
        run = runs[0]
        expected_task, expected_size = EXPECTED[key]
        if Path(run.get("name", "")).name != expected_task:
            errors.append(f"{key}: expected task {expected_task}, found {run.get('name')}")
        columns = {c.get("title"): c.get("value") for c in run.findall("column")}
        status, size = columns.get("status"), columns.get("policy_size")
        if status != "true" or size != str(expected_size):
            errors.append(f"{key}: expected true / {expected_size} nodes, got {status} / {size}")
        seen[key] = (status, size)
    missing = EXPECTED.keys() - seen.keys()
    if missing:
        errors.append("Missing run definitions: " + ", ".join(sorted(missing)))
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result_files", nargs="+", help="All XML or XML.bz2 files from one correctness suite run")
    args = parser.parse_args()
    errors = verify(args.result_files)
    for error in errors:
        print("FAIL:", error, file=sys.stderr)
    if errors:
        return 1
    print(f"PASS: {len(EXPECTED)} expected benchmark results verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
