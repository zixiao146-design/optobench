"""Recount released R3 rows from the three public gzip files. Standard library only.

This verifier does not import the runner, schedule, generator, physical judge or fitted
predictor. It checks the published decisions against the public case labels. A private
wire replay is needed to recompute hashes of provider envelopes and hidden targets.
"""

import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import itertools
import json
import math
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
DEFAULT = HERE / "results"
MAIN = "M1-49"
OLD = "M0-49"
PLANS = (MAIN, OLD, "M3-25", "M4-49", "M1-97", "M7-1025")
SHIFTED = ("parameter", "instrument", "external", "equivalent")
VARIATIONS = (
    "swap",
    "wording",
    "unit",
    "shift",
    "reverse",
    "repeat",
    "noise",
    "rescan",
)
LEGACY = ("B2", "Qold")
KINDS = {"single", "split", "neighbor"}
# The historical reader and B2 receive no lock channel and have a power-only hash.
FIXED = "panel group stratum kind direction eligible resolution lsb response validation_hash".split()
CASE = (
    FIXED
    + "sigma gold_shape gold_adequate evidence support additional visible evidence_hash legacy_hash best_family bic_gap clear_correct_fit".split()
)
CHANNEL = "input_hash phase sufficient diagnostic monitor unique locate calibration extra".split()
FEES = "calls tools prompt_tokens output_tokens seconds tool_seconds".split()
WIRE = FEES + "request_hash reply_hash action error".split()


def check(test, problem):
    if not test:
        raise ValueError(problem)


def unique_object(items):
    obj = dict(items)
    check(len(obj) == len(items), "Duplicate JSON key")
    return obj


def read_json(text):
    return json.loads(text, object_pairs_hook=unique_object)


def binding(payload):
    body = json.dumps(
        payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    )
    return hashlib.sha256(body.encode()).hexdigest()


def csvrows(path):
    with gzip.open(path, "rt", encoding="utf8", newline="") as f:
        yield from csv.DictReader(f, strict=True)


def fields(row, keys):
    return tuple(row[k] for k in keys)


def expect(row, **values):
    for field, expected in values.items():
        string = "" if expected is None else str(expected)
        if row[field] != string:
            raise ValueError(
                f"{fields(row, ['panel', 'group', 'plan', 'arm'])}: {field} got {row[field]!r}, expected {string!r}"
            )


def number(text):
    val = float(text)
    check(math.isfinite(val), "Required finite value")
    return val


def answer(row):
    if row["valid"] == "0":
        expect(
            row,
            shape="",
            branch="",
            p="",
            width_estimate="",
            center_estimate="",
            adequate="",
            mechanisms="",
        )
        return None
    check(row["valid"] == "1", "Missing validity")
    return dict(
        branch=row["branch"],
        p=number(row["p"]),
        adequate=row["adequate"],
        shape={"": None, "True": True, "False": False}[row["shape"]],
        mechanisms=row["mechanisms"].split("|") if row["mechanisms"] else [],
        center=number(row["center_estimate"]) if row["center_estimate"] else None,
        width=number(row["width_estimate"]) if row["width_estimate"] else None,
    )


def check_score(row):
    # Reconstruct the outcomes from votes, not the released success flags.
    legacy = row["arm"] in LEGACY
    single = row["kind"] == "single"
    truth = row["direction"]
    enough = row["sufficient"] == "1"
    support = set(row["support"].split("|"))
    check(row["kind"] in support and support <= KINDS, "Invalid physical support")
    check((len(support) == 1) == (row["evidence"] == "identified"), "Evidence mismatch")
    check(
        row["evidence"] in {"identified", "ambiguous", "insufficient"},
        "Missing evidence",
    )
    check(
        (truth in ("under", "over")) == single and (not enough or single),
        "Direction outside scope",
    )
    check(row["eligible"] == "0" or row["kind"] == "split", "Eligibility outside scope")
    check(
        row["visible"] == "0"
        or (row["eligible"] == "1" and row["gold_shape"] == "True"),
        "Visibility outside scope",
    )
    check(
        all(row[k] in ("0", "1") for k in ("sufficient", "visible", "eligible")),
        "Missing decision",
    )
    vote = answer(row)
    valid = vote is not None
    guesses = set(row["mechanisms"].split("|")) if row["mechanisms"] else set()
    check(
        row["mechanisms"] == "|".join(sorted(guesses)) and guesses <= KINDS,
        "Bad mechanism set",
    )
    exact = valid and guesses == support
    unique = len(guesses) == 1
    correct = exact or (valid and not guesses and row["evidence"] == "insufficient")
    branch = row["branch"]
    issued = branch in ("under", "over")
    p = vote["p"] if valid else None
    if valid:
        check(branch in ("under", "over", "both", "na") and 0 <= p <= 1, "Invalid vote")
        check(row["adequate"] in ("yes", "no", "unknown"), "Missing applicability")
    else:
        check(
            number(row["rmse"]) == 2 and row["error"],
            "Invalid submission dropped or unpenalized",
        )
    expect(
        row,
        alarm=int(row["adequate"] == "no"),
        adequate_ok=int(row["adequate"] == row["gold_adequate"]),
        mechanism_unique=int(unique),
        covered=int(issued),
        half=int(p == 0.5),
        half_unique=int(p == 0.5 and issued),
        contradiction=int(issued and (p == 0.5 or (branch == "under") != (p > 0.5))),
        branch_ok=int(branch == (truth if enough else "both")) if single else None,
        dual=int(branch == "both") if single else None,
        direction_correct=int(branch == truth) if single else None,
        direction_loss=int(issued and (not enough or branch != truth))
        if single
        else None,
        unsupported=int(issued and not enough) if single else None,
        shape_ok=None
        if legacy or row["gold_shape"] == ""
        else int(valid and row["shape"] == row["gold_shape"]),
        shape_yes=None if legacy else int(row["shape"] == "True"),
        mechanism_ok=None if legacy else int(correct),
        physical_winner=None if legacy else int(guesses == {row["kind"]}),
        set_exact=None if legacy else int(exact),
        unsupported_mechanism=None if legacy else int(unique and len(support) > 1),
        twin_unique=None
        if legacy
        else int(unique and {"split", "neighbor"} <= support),
    )
    if single:
        expected = (p - int(truth == "under")) ** 2 if valid else 1.0
        check(abs(number(row["brier"]) - expected) < 1.0e-12, "Brier mismatch")
    else:
        expect(row, brier="")
    check(number(row["rmse"]) >= 0, "Missing power forecast score")
    has_field = single and row["phase"] in ("known", "shared")
    check(
        bool(row["field_rmse"]) == has_field, "Incorrect calibrated field denominator"
    )
    if has_field:
        check(
            number(row["field_rmse"]) >= 0 if valid else number(row["field_rmse"]) == 2,
            "Field penalty",
        )
    for k in ("width", "center"):
        scored = (
            single and valid and vote[k] is not None and (k == "center" or vote[k] > 0)
        )
        check(bool(row[k + "_ae"]) == scored, "Parameter error denominator")
    return vote


def cost(row):
    plan = row["plan"]
    n = 49 if plan in ("noise", "rescan") else int(plan.split("-")[1])
    phase = row["phase"]
    check(phase in ("none", "unknown", "shared", "known"), "Bad channel")
    if row["arm"] in LEGACY or phase in ("none", "unknown"):
        expect(row, sufficient=0)
    if row["arm"] in LEGACY:
        expect(row, phase="none")
    expect(
        row,
        diagnostic=n,
        monitor=16 if plan == OLD else 0,
        unique=63 if plan == OLD else n,
        locate=int(phase != "none"),
        calibration=int(phase == "shared"),
        extra=int(phase != "none"),
    )


def numerator(rows, key):
    samples = [int(r[key]) for r in rows]
    return {"k": sum(samples), "n": len(samples)}


def check_packet(group, rows, plans):
    cases = defaultdict(dict)
    for r in rows:
        check(
            fields(r, FIXED) == fields(rows[0], FIXED),
            f"Device or validation mismatch {group}",
        )
        check(r["arm"] not in cases[r["plan"]], f"Duplicate numerical decision {group}")
        check_score(r)
        cost(r)
        cases[r["plan"]][r["arm"]] = r
    check(set(cases) == set(plans), f"Missing paired design {group}")
    for plan, arms in cases.items():
        expected = {f"B{i}" for i in range(8 if plan == "M7-1025" else 7)}
        check(set(arms) == expected, f"Incomplete baseline group {group}/{plan}")
        primary = arms["B6"]
        for arm, row in arms.items():
            check(fields(row, CASE) == fields(primary, CASE), "Case identity changed")
            if arm != "B2":
                check(
                    fields(row, CHANNEL) == fields(primary, CHANNEL),
                    "Numerical inputs changed",
                )
            expect(row, valid=1, calls=0, tools=0)
        if "B7" in arms:
            check(arms["B7"] == dict(primary, arm="B7"), "Full reader mismatch")
        check(
            primary["phase"] == cases[MAIN]["B6"]["phase"], "Phase changed across arms"
        )
    return cases


def mapped(info, label, variant):
    # Reparse successful first responses independently, undo axis changes exactly once.
    if info["error"]:
        check(info["decision"] is None, "Failed response contains answer")
        return None
    raw = read_json(info["raw"])
    if label == "Qold":
        check(set(raw) == {"verdict", "model", "p_under"}, "Legacy format")
        v = dict(
            shape=None,
            width=None,
            center=None,
            mechanisms=[],
            branch={"over": "over", "under": "under", "undetermined": "both"}[
                raw["verdict"]
            ],
            p=raw["p_under"],
            adequate={
                "mismatch": "no",
                "single_sufficient": "yes",
                "undetermined": "unknown",
            }[raw["model"]],
        )
    else:
        if label == "Q-D0":
            check(
                raw.pop("tool") == info["action"]
                and info["action"] in ("fit", "compare", "residual"),
                "Unbilled action",
            )
        check(
            set(raw)
            == {"shape", "branch", "p", "width", "center", "adequate", "mechanisms"},
            "R3 format",
        )
        check(
            type(raw["shape"]) is bool and isinstance(raw["mechanisms"], list),
            "Bad response types",
        )
        check(
            len(raw["mechanisms"]) == len(set(raw["mechanisms"])), "Repeated candidate"
        )
        scale = 1000 if variant == "unit" else 1
        for k in ("center", "width"):
            check(
                type(raw[k]) in (int, float) and abs(raw[k]) <= 1e6,
                "Parameter outside format",
            )
        v = dict(
            raw,
            width=raw["width"] / scale,
            center=round(
                raw["center"] / scale - (0.4 if variant == "shift" else 0.0), 12
            ),
            mechanisms=sorted(raw["mechanisms"]),
        )
    check(type(v["p"]) in (int, float) and 0 <= v["p"] <= 1, "Probability")
    check(v == info["decision"], "Raw reply does not match released decision")
    return v


def combined(v, rule):
    if v is None:
        return None
    out = dict(v)
    for k, missing in (
        ("mechanisms", []),
        ("adequate", "unknown"),
        ("width", 0),
        ("center", 0),
    ):
        if out[k] == missing or out[k] is None:
            out[k] = rule[k]
    if out["branch"] == "na":
        out["branch"], out["p"] = rule["branch"], rule["p"]
    return out


def check_mapping(row, info, expected, case):
    target = case["B2" if row["arm"] == "Qold" else "B6"]
    check(
        fields(row, CASE + CHANNEL) == fields(target, CASE + CHANNEL),
        "Evidence or paid coordinates changed",
    )
    for k in WIRE:
        expect(row, **{k: info.get(k) if info.get(k) is not None else ""})
    cost(row)
    check(check_score(row) == expected, "Decision mapping changed")
    for k in ("request_hash", "reply_hash"):
        check(re.fullmatch("[0-9a-f]{64}", info[k]), "Missing wire binding")
    for k in FEES:
        check(number(info[k]) >= 0, "Negative resource use")


def read_jobs(path):
    with gzip.open(path, "rt", encoding="utf8") as stream:
        for line in stream:
            yield read_json(line)


def job_keys(ids, n, probes, extra, dense, thinking):
    # Rebuild paired memberships separately from execution order.
    order = list(range(n))
    random.Random(208331).shuffle(order)
    codes = {i: k % 6 for k, i in enumerate(order)}
    for i, g in enumerate(ids["sealed"][:n]):
        code = codes[i]
        for arm in ("Q-A", "Q-B", "Q-C", "Q-D", "Q-E", "Qold"):
            yield ("sealed", g, MAIN, "", arm), code
        yield ("sealed", g, OLD, "", "Qold"), code
        if i < extra:
            for plan in (OLD, "M3-25", "M4-49", "M1-97"):
                yield ("sealed", g, plan, "", "Q-C"), code
        if i < dense:
            yield ("sealed", g, "M7-1025", "", "Q-C"), code
        for v in VARIATIONS:
            if i < probes:
                yield ("sealed", g, MAIN, v, "Q-C"), code
        if i < thinking:
            yield ("sealed", g, MAIN, "thinking", "Q-C"), code
    for panel in SHIFTED:
        for i, g in enumerate(ids[panel]):
            yield (panel, g, MAIN, "", "Q-C"), codes[i]


def recount(
    source,
    *,
    base=5000,
    ood=120,
    probes=80,
    extra=120,
    dense=40,
    thinking=80,
    allowed=(1200, 960, 800, 640, 400),
):
    numeric = source / "sealed-numeric.csv.gz"
    models = source / "models.csv.gz"
    responses = source / "responses.jsonl.gz"
    records = {}
    for row in csvrows(models):
        key = fields(row, ("panel", "group", "plan", "variant", "arm"))
        check(key not in records, f"Duplicate model row {key}")
        records[key] = row
    size = sum(
        panel == "sealed" and arm == "Q-A" and plan == MAIN and not variant
        for panel, _, plan, variant, arm in records
    )
    check(size in allowed, "Unexpected count of independent main devices")
    ids = defaultdict(list)
    groups = set()
    lookup = {}
    numeric_rows = 0
    totals = Counter()
    for (panel, g), chunk in itertools.groupby(
        csvrows(numeric), lambda r: (r["panel"], r["group"])
    ):
        check(
            g not in groups and re.fullmatch("[0-9a-f]{20}", g),
            "Duplicate or invalid group",
        )
        groups.add(g)
        i = len(ids[panel])
        ids[panel].append(g)
        plans = PLANS if panel == "sealed" else (MAIN,)
        if panel == "sealed" and i < probes:
            plans = plans + ("noise", "rescan")
        rows = list(chunk)
        numeric_rows += len(rows)
        byplan = check_packet(g, rows, plans)
        if panel == "sealed":
            for plan in (MAIN, OLD):
                r = byplan[plan]["B2"]
                if r["eligible"] == "1":
                    totals[plan, "n"] += 1
                    totals[plan, "k"] += int(r["alarm"])
        if i < size:
            for plan, arms in byplan.items():
                lookup[g, plan] = {k: arms[k] for k in ("B2", "B6")}
    counts = {p: len(seq) for p, seq in ids.items()}
    check(
        counts == {"sealed": base, **dict.fromkeys(SHIFTED, ood)},
        "Wrong physical denominators",
    )
    pending = dict(job_keys(ids, size, probes, extra, dense, thinking))
    assignment = [
        ((p, i), group) for p, items in ids.items() for i, group in enumerate(items)
    ]
    mapping = {g: i for (_, i), g in assignment}
    requests = []
    jobs = len(pending)
    score_count = len(records)
    paid = notes = errors = prompts = outputs = tools = 0
    durations = []
    by_group = defaultdict(dict)
    for job in read_jobs(responses):
        panel, g, plan, variant, arm = key = fields(
            job, ("panel", "group", "plan", "variant", "arm")
        )
        check(
            key in pending and pending.pop(key) == job["order"],
            f"Absent, repeated or misordered job {key}",
        )
        requests.append((panel, mapping[g], plan, arm, variant, job["order"]))
        which = variant if variant in ("noise", "rescan") else plan
        case = lookup[g, which]
        check(
            job["input_hash"] == case["B6"]["input_hash"],
            "Packet hash differs from complete observation",
        )
        answers = job["replies"]
        check(
            set(answers) == ({"Q-D0", "Q-D"} if arm == "Q-D" else {arm}),
            "Missing response stage",
        )
        for label, result in answers.items():
            vote = mapped(result, label, variant)
            row = records.pop((*key[:-1], label))
            expect(row, order=job["order"])
            check_mapping(row, result, vote, case)
            if label != "Q-D0" and not variant and arm != "Qold" and plan == MAIN:
                joint = records.pop((*key[:-1], "J-" + label[-1]))
                expect(joint, order=job["order"])
                check_mapping(joint, result, combined(vote, answer(case["B6"])), case)
        last = answers[arm]
        if arm == "Q-D":
            front = answers["Q-D0"]
            check(
                front["calls"] == 1 and front["tools"] == 0, "Invalid provisional bill"
            )
            if front["decision"] is None:
                check(last == front, "Retry after invalid first response")
            else:
                operation = last["tool_result"]
                check(
                    last["tools"] == 1
                    and last["action"] == front["action"] == operation["action"],
                    "Tool inconsistency",
                )
                check(
                    last["calls"] == (1 if operation["error"] else 2),
                    "Tool request count",
                )
                for k in ("seconds", "prompt_tokens", "output_tokens"):
                    check(last[k] >= front[k], "Missing provisional request cost")
        else:
            check(
                last["calls"] == 1 and last["tools"] == 0,
                "Incorrect basic request bill",
            )
        if arm == "Q-C" and panel == "sealed" and plan == MAIN:
            by_group[g][variant] = last["request_hash"]
        paid += last["calls"]
        prompts += last["prompt_tokens"]
        outputs += last["output_tokens"]
        tools += last["tools"]
        durations.append(last["seconds"])
        notes += bool(variant)
        errors += bool(last["error"])
    check(not pending and not records, "Missing model jobs or unexpected model rows")
    for g in ids["sealed"][:probes]:
        hashes = by_group[g]
        check(
            hashes[""] == hashes["repeat"] and hashes[""] != hashes["swap"],
            "Repetition/order request mismatch",
        )

    # Count independent devices once per arm. Joint rows and repeated queries do not add trials.
    main = set(ids["sealed"][:size])
    series = defaultdict(list)
    shifted = defaultdict(list)
    invalid = Counter()
    for r in csvrows(models):
        if r["variant"]:
            continue
        if r["panel"] == "sealed" and r["group"] in main:
            series[r["plan"], r["arm"]].append(r)
            invalid[r["arm"]] += int(r["valid"] == "0")
        elif r["panel"] in SHIFTED and r["arm"] == "Q-C":
            shifted[r["panel"]].append(r)

    def baseline(plan, arm):
        return [lookup[g, plan][arm] for g in ids["sealed"][:size]]

    bridge = {}
    for arm in ("Qold", "B2"):
        bridge[arm] = {}
        for p in (OLD, MAIN):
            group = series[p, arm] if arm == "Qold" else baseline(p, arm)
            bridge[arm][p] = numerator(
                (r for r in group if r["eligible"] == "1"), "alarm"
            )
    mechanism = {
        arm: numerator(series[MAIN, arm], "mechanism_ok")
        for arm in ("Q-A", "Q-B", "Q-C", "Q-D0", "Q-D", "Q-E")
    }
    mechanism["B6"] = numerator(baseline(MAIN, "B6"), "mechanism_ok")
    ood_mech = {
        k: dict(
            model=numerator(rows, "mechanism_ok"),
            B6=numerator(
                (lookup[r["group"], MAIN]["B6"] for r in rows), "mechanism_ok"
            ),
        )
        for k, rows in shifted.items()
    }
    files = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (numeric, models, responses)
    }
    ledger = source / "ledger.json"
    if ledger.is_file():
        receipt = read_json(ledger.read_text())
        check(
            (jobs, paid, score_count, files[models.name], files[responses.name])
            == (
                receipt["jobs"],
                receipt["requests"],
                receipt["rows"],
                receipt["scored_sha256"],
                receipt["replies_sha256"],
            ),
            "Ledger totals or hashes disagree",
        )
    group_digest = binding(assignment)
    roster_digest = binding(requests)
    lock = HERE / "freeze.json"
    if base == 5000 and lock.is_file():
        freeze = read_json(lock.read_text())
        check(
            freeze["private"]["group_assignment"] == group_digest,
            "Private group commitment differs",
        )
        check(
            freeze["schedule"]["roster_sha256"] == roster_digest,
            "Request roster commitment differs",
        )
        check(
            freeze["schedule"]["jobs"] == jobs and freeze["size"]["main"] == size,
            "Study size differs",
        )
        check(paid <= freeze["schedule"]["max_requests"], "Excess calls")
    return dict(
        status="ok",
        group_assignment=group_digest,
        roster_sha256=roster_digest,
        scope="public rows + response bodies, no private target arrays or HTTP envelopes",
        files=files,
        groups=counts,
        independent_main=size,
        numeric_rows=numeric_rows,
        model_rows=score_count,
        jobs=jobs,
        requests=paid,
        variant_jobs=notes,
        failed_jobs=errors,
        tool_calls=tools,
        prompt_tokens=prompts,
        output_tokens=outputs,
        seconds=round(math.fsum(durations), 6),
        split_eligible_alarm=bridge,
        B2_sealed_all={p: {k: totals[p, k] for k in ("k", "n")} for p in (OLD, MAIN)},
        mechanism_ok=mechanism,
        ood_mechanism_ok=ood_mech,
        invalid_nonvariant_rows=dict(invalid),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT)
    parser.add_argument("--out", type=Path, default=DEFAULT / "independent.json")
    args = parser.parse_args()
    result = recount(args.input)
    text = (
        json.dumps(
            result, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True
        )
        + "\n"
    )
    args.out.parent.mkdir(exist_ok=True, parents=True)
    if args.out.exists():
        check(args.out.read_text() == text, "Refusing to replace a differing receipt")
    else:
        with args.out.open("x", encoding="utf8") as f:
            f.write(text)
    print(text, end="")


if __name__ == "__main__":
    main()
