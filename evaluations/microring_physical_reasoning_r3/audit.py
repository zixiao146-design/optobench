"""Read-only laboratory audit. Report actual preprocessing cost and anonymous input checks."""

from collections import defaultdict, Counter
from statistics import fmean, median
from pathlib import Path
import argparse
from .common import STATE, RESULTS, digest, read, report, require, sha, compact
from .matrix import cohort, location, group_path, checked, key
from .schedule import roster, key as path
from .lock import config


def main(out):
    summary = {}
    for stage in ("development", "sealed"):
        data = location(STATE, stage, key(stage))
        timing = defaultdict(list)
        groups = []
        for panel, i in cohort(stage):
            p = group_path(data, panel, i)
            sample = checked(p)
            groups.append((panel, i, sha(p)))
            for plan, t in sample["times"].items():
                timing[plan].append(t)
        summary[stage] = dict(
            groups=len(groups),
            archive_commitment=digest(groups),
            shared_public_preparation_seconds={
                k: dict(n=len(v), total=sum(v), median=median(v), mean=fmean(v))
                for k, v in timing.items()
            },
        )
    prefixes = Counter()
    counts = Counter()
    lengths = {}
    groups = defaultdict(set)
    units = set()
    for rec in roster(config()["main"]):
        panel, i, plan, arm, variant, order = rec
        root = STATE / "wire" / path(rec)
        logged = read(root / "completed.json")
        req = read(root / "first/intent.json")
        require(len(req["messages"]) == 2, "unexpected previous history")
        prompt = req["messages"][-1]["content"]
        groups[panel].add(logged["group"])
        require(
            logged["group"] not in prompt and str(STATE) not in prompt, "id in prompt"
        )
        require(
            all(
                '"' + k + '":' not in prompt
                for k in (
                    "seed",
                    "panel",
                    "stratum",
                    "group",
                    "validation",
                    "held",
                    "kind",
                    "direction",
                    "support",
                    "sufficient",
                    "eligible",
                    "visible",
                    "gold",
                    "ood",
                    "distance",
                    "log_odds",
                    "metadata",
                    "filename",
                    "target",
                )
            ),
            "non-public field",
        )
        if arm == "Qold":
            require(
                '"field":' not in prompt and '"field_sigma"' not in prompt,
                "lock point in bridge",
            )
        if (
            arm in ("Q-C", "Q-E")
            and panel == "sealed"
            and plan == "M1-49"
            and not variant
        ):
            lengths[i, arm] = len(prompt.encode())
        if (root / "final").is_dir():
            last = read(root / "final/intent.json")
            require(
                arm == "Q-D"
                and last["messages"][:2] == req["messages"]
                and len(last["messages"]) == 4,
                "tool history",
            )
            require(logged["group"] not in compact(last), "id in tool return")
        for label in ("first", "final"):
            if (root / label).is_dir():
                body = read(root / label / "intent.json")
                file = read(root / label / "first.json")
                require(
                    digest(body) == file["request_sha256"]
                    and digest(file["raw"]) == file["raw_sha256"],
                    "wire content",
                )
                prefixes[body["messages"][0]["content"]] += 1
                counts[arm + "." + label] += 1
                units.add(
                    (
                        str(body["think"]),
                        body["options"]["num_ctx"],
                        body["options"]["num_predict"],
                    )
                )
    n = config()["main"]
    require(
        all(lengths[i, "Q-C"] == lengths[i, "Q-E"] for i in range(n)),
        "echo length mismatch",
    )
    report(
        out / "audit.json",
        dict(
            fitting=summary,
            requests=sum(counts.values()),
            sent_units=counts,
            paired_equal_message_bytes=n,
            system_messages={digest(k): v for k, v in prefixes.items()},
            modes=sorted(units),
            groups={k: len(v) for k, v in groups.items()},
        ),
    )
    print("Checked", sum(counts.values()), "model exchanges and", n, "equal byte pairs")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=RESULTS)
    main(p.parse_args().out)
