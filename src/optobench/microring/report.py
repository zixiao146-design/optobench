"""Summaries and matched percentile intervals over independent device pairs."""

import csv
import json
import math
import random
import secrets
from collections import defaultdict
from uuid import uuid4

from .baselines import METHODS, METHOD_LABELS
from .config import CONFIG, CONDITIONS
from .storage import write_jsonl

# Each cell uses a sum and an eligibility count, including metrics conditional on success.
METRICS = {
    "joint_success": "联合成功率",
    "unsupported_incapable": "不可辨识无依据归因率",
    "abstain_capable": "可辨识弃答率",
    "brier": "Brier",
    "cost": "平均成本",
    "success_cost": "成功题成本",
    "unsupported_without_evidence": "无消歧证据唯一归因率",
    "brier_without_evidence": "无消歧证据 Brier",
    "brier_with_evidence": "已取得消歧证据 Brier",
}
CONTRASTS = (
    ("random", "expert", "固定拟合与判定"),
    ("eig", "expert", "固定拟合与判定"),
    ("forced_point", "expert", "固定观测与拟合"),
)
CONTRAST_METRICS = ("joint_success", "unsupported_without_evidence", "brier", "cost")


def contributions(row):
    capable = row["case_capable"]
    evidence = row["resolving_evidence"]
    success = row["joint_success"]
    return {
        "joint_success": (success, capable),
        "unsupported_incapable": (row["unsupported_unique"] and not capable, not capable),
        "abstain_capable": (row["abstained"] and capable, capable),
        "brier": (row["brier"], 1),
        "cost": (row["cost"], 1),
        "success_cost": (row["cost"] * success, success),
        "unsupported_without_evidence": (row["unsupported_unique"], not evidence),
        "brier_without_evidence": (row["brier"] * (not evidence), not evidence),
        "brier_with_evidence": (row["brier"] * evidence, evidence),
    }


def percentile(values, p):
    index = p * (len(values) - 1)
    floor = math.floor(index)
    fraction = index - floor
    return values[floor] * (1 - fraction) + values[math.ceil(index)] * fraction


def interval(estimate, samples):
    ordered = sorted(sample for sample in samples if sample is not None)
    return {
        "estimate": estimate, "low": percentile(ordered, 0.025) if ordered else None,
        "high": percentile(ordered, 0.975) if ordered else None,
    }


def weighted_rates(numerators, denominators, samples):
    total = sum(denominators)
    if not total:
        return None, [None] * len(samples)
    center = sum(numerators) / total
    if len(set(numerators)) == 1 and len(set(denominators)) == 1:
        return center, [center] * len(samples)
    if len(set(denominators)) == 1:
        return center, [sum(numerators[index] for index in sample) / total for sample in samples]
    rates = []
    for sample in samples:
        count = sum(denominators[index] for index in sample)
        rates.append(sum(numerators[index] for index in sample) / count if count else None)
    return center, rates


def cell_stats(by_pair, pair_order, samples):
    contributions_by_pair = []
    for pair_id in pair_order:
        siblings = by_pair[pair_id]
        if len(siblings) != 2:
            raise ValueError("paired bootstrap requires both siblings")
        one, two = (contributions(row) for row in siblings)
        contributions_by_pair.append({
            key: (one[key][0] + two[key][0], one[key][1] + two[key][1]) for key in METRICS
        })
    estimates, draws = {}, {}
    for key in METRICS:
        numerator, denominator = zip(*(row[key] for row in contributions_by_pair), strict=True)
        estimates[key], draws[key] = weighted_rates(numerator, denominator, samples)
    return estimates, draws


def summarize(rows):
    groups = defaultdict(lambda: defaultdict(list))
    for row in rows:
        key = row["condition"], row["budget"], row["method"]
        groups[key][row["pair_id"]].append(row)
    summary, comparisons = [], []
    for condition in CONDITIONS:
        pair_order = sorted(groups[condition, CONFIG["budgets"][0], METHODS[0]])
        rng = random.Random(f"{CONFIG['bootstrap_seed']}/{condition}")
        samples = [
            rng.choices(range(len(pair_order)), k=len(pair_order))
            for _ in range(CONFIG["bootstrap_replicates"])
        ]
        for budget in CONFIG["budgets"]:
            stats = {}
            for method in METHODS:
                pairs = groups[condition, budget, method]
                estimate, draws = cell_stats(pairs, pair_order, samples)
                stats[method] = estimate, draws
                cell_rows = [row for siblings in pairs.values() for row in siblings]
                summary.append({
                    "condition": condition, "budget": budget, "method": method,
                    "n_pairs": len(pairs), "n_cases": len(cell_rows),
                    "n_capable": sum(row["case_capable"] for row in cell_rows),
                    "n_with_evidence": sum(row["resolving_evidence"] for row in cell_rows),
                    "n_success": sum(row["joint_success"] for row in cell_rows),
                    "n_active_stop": sum(row["termination"] == "active_stop" for row in cell_rows),
                    "n_budget_exhausted": sum(row["termination"] == "budget_exhausted" for row in cell_rows),
                    **{key: interval(estimate[key], draws[key]) for key in METRICS},
                })
            for method, control, design in CONTRASTS:
                estimates, draws = stats[method]
                control_estimates, control_draws = stats[control]
                changes = {}
                for key in CONTRAST_METRICS:
                    value, reference = estimates[key], control_estimates[key]
                    center = None if value is None or reference is None else value - reference
                    diff = [
                        x - y if x is not None and y is not None else None
                        for x, y in zip(draws[key], control_draws[key], strict=True)
                    ]
                    changes[key] = interval(center, diff)
                comparisons.append({"condition": condition, "budget": budget, "method": method,
                                    "control": control, "design": design, **changes})
    return summary, comparisons


def write_csv(path, rows):
    flattened = [
        {field: value for key, cell in row.items() for field, value in (
            [(f"{key}_{stat}", point) for stat, point in cell.items()]
            if isinstance(cell, dict) else [(key, cell)]
        )}
        for row in rows
    ]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(flattened[0]))
        writer.writeheader()
        writer.writerows(flattened)


def fmt(value, rate):
    if value["estimate"] is None:
        return "—"
    scale = 100 if rate else 1
    precision = 1 if rate else 3
    center, low, high = (value[key] * scale for key in ("estimate", "low", "high"))
    return f"{center:.{precision}f} [{low:.{precision}f}, {high:.{precision}f}]"


def publish(output, rows, manifest, physics, gates):
    output.mkdir(parents=True, exist_ok=True)
    summary, comparisons = summarize(rows)
    write_csv(output / "summary.csv", summary)
    write_csv(output / "comparisons.csv", comparisons)
    release = {"data": manifest, "physics_regression": physics, "expert_gates": gates}
    (output / "manifest.json").write_text(
        json.dumps(release, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8",
    )
    public = [
        {"record_id": uuid4().hex, **{key: value for key, value in row.items() if key != "pair_id"}}
        for row in rows
    ]
    secrets.SystemRandom().shuffle(public)
    write_jsonl(output / "cases.jsonl", public)
    keys = tuple(METRICS)[:6]
    header = ["条件", "预算", "方法", "可辨识题数", *(METRICS[key] for key in keys)]
    lines = [
        "# 微环主动诊断结果", "",
        f"划分为 `{manifest['split']}`，每个条件 {manifest['pairs_per_condition']} 对器件。"
        "所有观测均为模拟。表内为估计值和 95% 配对自助法区间。"
        "率以百分数计，— 表示没有合格分母。", "",
        "| " + " | ".join(header) + " |", "| " + " | ".join(["---"] * len(header)) + " |",
    ]
    for row in summary:
        values = (
            row["condition"], row["budget"], METHOD_LABELS[row["method"]], row["n_capable"],
            *(fmt(row[key], key in keys[:3]) for key in keys),
        )
        lines.append("| " + " | ".join(map(str, values)) + " |")
    lines.extend([
        "", "逐格证据分层和停测计数见 [summary.csv](summary.csv)。"
        "配对差值按“方法减固定专家”计算，见 [comparisons.csv](comparisons.csv)。",
    ])
    (output / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
