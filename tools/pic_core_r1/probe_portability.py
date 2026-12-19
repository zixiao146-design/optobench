"""回读两地原始记录，并直接检查摘要预算边界。不执行后端求值。"""

import argparse
from copy import deepcopy
import csv
import json
import math
from pathlib import Path
import platform
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_records
import record_checks
import verify_r1
from frozen import ROOT, require, sha

MAC = ROOT / "artifacts/pic_core_r1_1/fresh"
FIXTURES = verify_r1.EVIDENCE / "fixtures"


def replay(base):
    summary = verify_r1.check_compat(base)
    counts = {}
    for name in ("demo", "dev"):
        lines = (base / name / "sidecar.jsonl").read_text().splitlines()
        pairs = power_changed = scaled_changed = either = 0
        max_diff = 0.0
        for line in lines:
            t = json.loads(line)
            pairs += len(t["fields"])
            power = max(
                abs(abs(complex(x, y)) ** 2 - abs(complex(a, b)) ** 2)
                for _, x, y, a, b in t["fields"]
            )
            gap = abs(power - t["max_abs"]["power"])
            changed = record_checks.comparisons(t) != t["max_scaled_error"]
            max_diff = max(max_diff, gap)
            power_changed += gap > 0
            scaled_changed += changed
            either += gap > 0 or changed
        counts[name] = dict(
            passed=summary[name]["passed"],
            traces=len(lines),
            pairs=pairs,
            physical_comparisons=4 * pairs,
            power_changed=power_changed,
            scaled_changed=scaled_changed,
            either_changed=either,
            max_power_summary_difference=max_diff,
        )
    require(sum(x["pairs"] for x in counts.values()) == 2153, "端口对数量")
    return counts


def expect_rejection(fn, obj, reason):
    try:
        fn(obj)
    except ValueError as exc:
        require(reason in str(exc), str(exc))
        return str(exc)
    raise AssertionError("未拒绝 " + reason)


def controls():
    # Same exact fields as the audit's first demo. Mutations stay in memory or a copy.
    trace = json.loads((MAC / "demo/sidecar.jsonl").read_text().splitlines()[0])
    budget = max(
        8 * math.ulp(1.0) * (abs(complex(x, y)) ** 2 + abs(complex(a, b)) ** 2)
        for _, x, y, a, b in trace["fields"]
    )
    require(budget > 0 and trace["max_abs"]["power"] == 0, "基准案例")
    within = deepcopy(trace)
    within["max_abs"]["power"] += budget / 2
    record_checks.comparisons(within)
    bad = deepcopy(trace)
    bad["max_abs"]["power"] += 5 * budget
    reason = expect_rejection(
        record_checks.comparisons, bad, "V1 最大绝对差与逐点场不一致: power"
    )
    ratio = deepcopy(trace)
    # Still in [0,1], but much larger than any propagated rounding on this trace.
    ratio["max_scaled_error"] = 0.01
    ratio_reason = expect_rejection(
        record_checks.comparisons, ratio, "V1 最大归一化误差"
    )
    with tempfile.TemporaryDirectory() as folder:
        dst = Path(folder)
        shutil.copytree(MAC / "demo", dst / "demo")
        table = dst / "demo/questions.csv"
        rows = verify_r1.rows(table)
        require(rows[0]["id"] == trace["id"], "原顺序")
        rows[0]["power"] = str(budget / 2)
        with table.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        copy_reason = expect_rejection(verify_r1.check_compat, dst, "trace metric")
    return dict(
        id=trace["id"],
        power_budget=budget,
        half_budget_accepted=True,
        shift=5 * budget,
        five_budgets_rejected=reason,
        ratio_rejected=ratio_reason,
        half_budget_csv_mismatch_rejected=copy_reason,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    require(not args.out.exists(), "请选择新目录")
    origin = verify_r1.read(FIXTURES / "origin.json")
    require(sha(MAC / "manifest.sha256") == origin["mac_manifest"], "原 Mac 清单")
    for line in (MAC / "manifest.sha256").read_text().splitlines():
        checksum, name = line.split("  ", 1)
        require(sha(MAC / name) == checksum, name)
    linux = FIXTURES / "linux"
    require(len(origin["linux_files"]) == 6, "Linux G2 文件数")
    for name, checksum in origin["linux_files"].items():
        require(sha(linux / name) == checksum, name)
    report = dict(
        host=platform.platform(),
        python=platform.python_version(),
        helper_sha256=sha(Path(record_checks.__file__)),
        scope="saved records only",
        mac=replay(MAC),
        linux=replay(linux),
        mac_preflight=probe_records.audit(MAC),
        controls=controls(),
    )
    require(report["mac_preflight"]["checks"] == 17, "变异数")
    args.out.mkdir(parents=True)
    verify_r1.save(args.out / "portability.json", report)
    print(
        "两份记录各通过 2153 个端口对，原 17 次变异及预算越界、保存副本不一致均拒绝。"
    )


if __name__ == "__main__":
    main()
