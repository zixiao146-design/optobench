"""Cross-check browser datasets against released CSV tables, without plotting libraries."""

import argparse
import base64
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
CACHE = HERE.parents[1] / ".optobench-real-chips" / "r2"


def records(path):
    """Do not execute the local HTML or scripts when replaying records."""
    html = path.read_text(encoding="utf-8")
    index = json.loads(html.split('id="index">', 1)[1].split("</script>", 1)[0])
    if index["pages"]:
        for name in index["pages"]:
            page = path.parent / name
            raw = page.read_bytes()
            if hashlib.sha256(raw).hexdigest() != page.stem:
                raise ValueError(f"Corrupt page {name}")
            data = raw.removeprefix(b"document.currentScript.records=").removesuffix(
                b";\n"
            )
            yield from json.loads(data).values()
    else:
        for m in re.finditer(
            r'<script type="application/octet-stream" id="w\d+">([^<]*)</script>', html
        ):
            yield m[1]


def csv_rows(name):
    with (RESULTS / "real" / (name + ".csv")).open(
        encoding="utf-8", newline=""
    ) as file:
        yield from csv.DictReader(file)


def verify(path, portable=None):
    checked = Counter()
    ids, plans, tests, flips = {}, {}, {}, {}
    for encoded in records(path):
        data = gzip.decompress(base64.b64decode(encoded, validate=True))
        window = json.loads(data)
        key = window["id"]
        if key in ids:
            raise ValueError(f"Duplicate {key}")
        ids[key] = hashlib.sha256(data).hexdigest()
        for plan in window["plans"]:
            plan.pop("indices")
            plans[key, plan["method"], str(plan["budget"])] = plan
        for test, counts in window["sensitivity"].items():
            tests[key, test] = counts
        flips[key] = set(window["flip_indices"])
    if portable and not portable.items() <= ids.items():
        raise ValueError("Shared windows disagree")
    for row in csv_rows("inventory"):
        key = row["id"]
        if key in ids:
            checked["windows"] += 1
        elif portable or row["cohort"] not in ("reserve", "AB-scan"):
            raise ValueError(f"Missing {key}")
    for row in csv_rows("metrics"):
        key = row["id"], row["method"], row["budget"]
        if key[0] not in ids or key[1] == "pool" or row["status"] == "short":
            continue
        for field, value in plans.pop(key).items():
            if row[field] != ("" if value is None else str(value)):
                raise ValueError(f"Displayed metric differs {key} {field}")
        checked["plans"] += 1
    for row in csv_rows("sensitivity"):
        key = row["id"], row["test"]
        if key[0] not in ids:
            continue
        if tests.pop(key) != [int(row[k]) for k in ("flips", "valid", "n")]:
            raise ValueError(f"Displayed sensitivity differs {key}")
        checked["sensitivity_rows"] += 1
    for row in csv_rows("loocv"):
        key = row["id"]
        if key in ids:
            if row["flip"] == "1":
                flips[key].remove(int(row["index"]))
                checked["flip_markers"] += 1
            checked["point_deletions"] += 1
    if checked["windows"] != len(ids) or plans or tests or any(flips.values()):
        raise ValueError("Unmatched browser records")
    return ids, {"file": path.name, **checked}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all-windows", action="store_true")
    args = parser.parse_args()
    common, report = verify(RESULTS / "index.html")
    reports = [report]
    if args.all_windows:
        _, full = verify(CACHE / "all-windows.html", common)
        reports.append(dict(**full, identical_shared_windows=len(common)))
    print(json.dumps(reports, indent=2))
