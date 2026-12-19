"""Post-hoc attribution from frozen tool replies. No additional scoring, trials or IDs."""

from collections import Counter
from optobench.v1.common import lines, read, require, strict
from optobench.v1.report import csv_text
from optobench.v11.metrics import MODELS
from optobench.v11.judge import grade
from .archive import locate
from ..study import HERE


def trace_counts(root):
    keys = read(root / "bank/private.json")
    results = []
    for name in MODELS:
        folder = root / "official" / name / "tools"
        count = Counter()
        for q in lines(folder / "questions.jsonl"):
            first = read(folder / "sessions" / q["id"] / "first.json")
            calls = first["steps"]
            if q["task"] == "design" and q["variant"] == "process":
                count["constrained"] += 1
                setups = [s["config"] for s in calls if s.get("config") is not None]
                if not setups:
                    category = "no_design_setup"
                elif not any(c["profile"] == "process" for c in setups):
                    category = "nominal_only"
                elif not any(c["profile"] == "process" and c["port"] == q["port"] for c in setups):
                    category = "process_other_port"
                else:
                    category = "process_right_port"
                count[category] += 1
                if not grade(q, keys[q["id"]], first["final"])["success"]:
                    count[category + "_failed"] += 1
            if q["task"] == "diagnose":
                count["diagnostics"] += 1
                last = calls[-1]
                if last.get("response", {}).get("error") == "final_binary":
                    count["nonbinary_final"] += 1
                    v = strict(last["text"])["values"]
                    # Equality of parsed numerical arrays. This is not a claim about intent.
                    if any(s.get("response", {}).get("max_ratio") == v for s in calls[:-1]):
                        count["exact_error_ratios"] += 1
        require(count["constrained"] == 64 and count["diagnostics"] == 128, "trace coverage")
        results.append(
            dict(
                model=name,
                **{
                    k: count[k]
                    for k in (
                        "constrained",
                        "no_design_setup",
                        "nominal_only",
                        "process_other_port",
                        "process_right_port",
                        "no_design_setup_failed",
                        "nominal_only_failed",
                        "process_other_port_failed",
                        "process_right_port_failed",
                        "diagnostics",
                        "nonbinary_final",
                        "exact_error_ratios",
                    )
                },
            )
        )
    return results


def verify_traces():
    """Compare a descriptive supplement with original private responses after replay."""
    expected = HERE / "trace-counts.csv"
    require(csv_text(trace_counts(locate())) == expected.read_text(), "trace counts changed")


if __name__ == "__main__":
    print(csv_text(trace_counts(locate())), end="")
