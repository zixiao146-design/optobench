"""Prospective judge-side intake for independent real-chip evidence (revision 1).

Run ``python -m evaluations.microring_real_chips.checks.intake --help``.
Only files in the resulting ``inputs/`` directory are participant-facing.
"""
import argparse
import csv
import hashlib
import json
import math
import re
import tempfile
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks

from ..acquire import HERE, SOURCES, atomic
from ..binding import digest
from ..observations import observation

SCHEMA = "optobench-real-chip-intake-r1"
SCOPE = ("source", "chip", "device", "mode", "condition")
METHODS = {
    "branch": {"independent_coupling_calibration", "independent_coherent_port"},
    "sufficiency": {"calibrated_candidate_separation", "calibrated_candidate_equivalence"},
    "split": {"registered_independent_repeat", "independent_mode_resolved_port"},
}


def required(obj, key):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing {key}")
    return value.strip()


def positive(value, name):
    if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive")
    return value


def artifact(base, ref):
    base = base.resolve()
    path = (base / required(ref, "file")).resolve()
    if not path.is_relative_to(base) or not path.is_file():
        raise ValueError("artifact is missing or outside the packet")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != required(ref, "sha256"):
        raise ValueError(f"changed artifact: {ref['file']}")
    return path


def stream_id(ref):
    return required(ref, "acquisition"), required(ref, "channel")


def visible_pair(obs, gold, halfwidth, resolution):
    """Match both registered valleys to the sparse public trace, in physical MHz."""
    centers = gold.get("centers_mhz")
    tol = positive(gold.get("registration_tolerance_mhz"), "registration_tolerance_mhz")
    if (not isinstance(centers, list) or len(centers) != 2
            or any(type(c) not in (int, float) or not math.isfinite(c) for c in centers)
            or centers[0] >= centers[1] or centers[1] - centers[0] <= 2 * tol):
        raise ValueError("two independently registered, nonoverlapping valley locations required")
    if centers[1] - centers[0] <= resolution:
        return False
    x = np.asarray(obs["x"])
    p = np.asarray(obs["values"])
    wings = p[abs(x) >= .255]
    if len(wings) < 4:
        return False
    prominence = 5 * max(1e-8, 1.4826 * float(np.median(abs(wings - np.median(wings)))))
    peaks, _ = find_peaks(-p, prominence=prominence, distance=3)
    for a, b in zip(peaks[:-1], peaks[1:]):
        observed = x[[a, b]] * halfwidth / .32
        if (np.all(abs(observed - centers) <= tol) and b - a >= 3
                and np.max(p[a:b+1]) - max(p[a], p[b]) > prominence
                and np.max(np.diff(x[a:b+1])) < .65 * (x[b] - x[a])):
            return True
    return False


def labels(case, base, visible_streams, visible_hashes, obs):
    gold = dict(branch_gold=None, sufficiency=None, split_gold=None, split_visible=None,
                independent_negative=False)
    claims = case["claims"]
    if not isinstance(claims, dict) or set(claims) - METHODS.keys():
        raise ValueError("unrecognized claim")
    scope = {k: case[k] for k in SCOPE}
    for name, claim in claims.items():
        if not isinstance(claim, dict):
            raise ValueError("omit unknown claims or supply a reviewed claim object")
        if claim.get("scope") != scope or claim.get("role") != "judge_only":
            raise ValueError(f"{name}: wrong device/mode/condition or evidence role")
        required(claim, "reviewer")
        required(claim, "basis")  # citation/member/record plus a physical interpretation
        evidence = claim["evidence"]
        artifact(base, evidence)
        if stream_id(evidence) in visible_streams or evidence["sha256"] in visible_hashes:
            raise ValueError(f"{name}: label reuses a participant measurement")
        method, value = claim.get("method"), claim.get("value")
        if method not in METHODS[name]:
            raise ValueError(f"{name}: unsupported independent method")
        if name == "branch":
            if value not in ("under", "over"):
                raise ValueError("branch must be under or over")
            gold["branch_gold"] = value
        elif name == "sufficiency":
            if type(value) is not bool or value != (method == "calibrated_candidate_separation"):
                raise ValueError("sufficiency must agree with the reviewed candidate test")
            if claim.get("input_sha256") != digest(obs):
                raise ValueError("sufficiency certificate does not bind the actual public trajectory")
            gold["sufficiency"] = value
        elif value == "natural":
            gold["split_gold"] = "natural"
            gold["split_visible"] = visible_pair(obs["start"]["initial"], claim, case["halfwidth_mhz"],
                                                 positive(case.get("resolution_mhz"), "resolution_mhz"))
            if claim["centers_mhz"][1] - claim["centers_mhz"][0] < case["target_split_mhz"]:
                gold["split_gold"] = "natural_below_target_limit"
        elif value == "negative":
            limit = positive(claim.get("exclusion_limit_mhz"), "exclusion_limit_mhz")
            reference_resolution = positive(claim.get("reference_resolution_mhz"), "reference_resolution_mhz")
            if reference_resolution > limit or limit > case["target_split_mhz"]:
                raise ValueError("independent negative cannot resolve the declared target splitting")
            gold["independent_negative"] = True
        else:
            raise ValueError("split must be independently natural or a calibrated negative")
    return gold


def public_case(base, case):
    path = artifact(base, case["measurement"])
    data = np.genfromtxt(path, delimiter=",", names=True, ndmin=1)
    if data.dtype.names != ("offset_mhz", "power"):
        raise ValueError("measurement CSV requires offset_mhz,power columns")
    x, p = data["offset_mhz"], data["power"]
    half = positive(case.get("halfwidth_mhz"), "halfwidth_mhz")
    if len(x) < 32 or not np.isfinite(x).all() or not np.isfinite(p).all() or np.any(np.diff(x) <= 0):
        raise ValueError("finite monotone frequency scan required")
    if x[0] > -half or x[-1] < half:
        raise ValueError("registered window is outside measurement")
    inside = abs(x) <= half
    obs, target = observation(x[inside], p[inside], half)
    obs["start"]["case_id"] = case["id"]
    return obs, target


def endpoint_reasons(gold):
    return {
        "direction_only": "admit" if gold["branch_gold"] is not None else "missing direction",
        "E1": ("admit" if gold["sufficiency"] is False or
               gold["sufficiency"] is True and gold["branch_gold"] else
               "missing sufficiency" if gold["sufficiency"] is None else "missing direction"),
        "E2": ("below registered target splitting" if gold["split_gold"] == "natural_below_target_limit" else
               "missing natural split truth" if gold["split_gold"] != "natural" else
               "admit" if gold["split_visible"] else "registered pair not visible"),
        "negative": "admit" if gold["independent_negative"] else "missing independent negative",
    }


def prepare(manifest_path, out):
    """Bind prospective cases before collecting responses. Refuse a reused output directory."""
    manifest_path, out = Path(manifest_path).resolve(), Path(out).resolve()
    if out.exists():
        raise FileExistsError(f"choose a fresh intake directory: {out}")
    study = json.loads(manifest_path.read_text())
    if study.get("schema") != SCHEMA or study.get("purpose") not in ("prospective", "synthetic-format-fixture"):
        raise ValueError("unsupported intake schema or purpose")
    cases = study["cases"]
    if not isinstance(cases, list):
        raise ValueError("cases must be a list")
    limit = positive(study.get("target_split_mhz"), "target_split_mhz")
    old = set(SOURCES) | {r["source"] for r in json.loads((HERE / "members.json").read_text())}
    with (HERE / "results/sessions.csv").open() as f:
        historical_ids = {r["id"] for r in csv.DictReader(f)}
    old_dois = {source["doi"].lower() for source in SOURCES.values()}
    old_dois.update("10.5281/zenodo." + key for key in old if key.isdigit())
    prior_records = re.compile(r"zenodo\.org/(?:api/)?records?/(" + "|".join(k for k in old if k.isdigit()) + r")(?:[/?#]|$)")
    seen, scopes, visible_streams, visible_hashes = set(), set(), set(), set()
    chip_groups = {}
    for c in cases:
        uid = required(c, "id")
        if not re.fullmatch("[a-f0-9]{20}", uid) or uid in seen or uid in historical_ids:
            raise ValueError(f"case ID must be new, unique and anonymous: {uid}")
        seen.add(uid)
        scope = tuple(required(c, key) for key in SCOPE)
        chip = c["chip"]
        if not re.fullmatch(r"(?:urn:|https://|doi:)\S+", chip):
            raise ValueError("chip must be a canonical, globally namespaced chip identifier")
        group = (c["source"], required(c, "lab"))
        if chip_groups.setdefault(chip, group) != group:
            raise ValueError("one physical chip needs one primary source/team; register other scans as judge evidence")
        # Source aliases never make repeated scans of the same physical case independent.
        if scope[1:] in scopes:
            raise ValueError("duplicate physical resonance and condition")
        scopes.add(scope[1:])
        visible_streams.add(stream_id(c["measurement"]))
        fingerprint = required(c["measurement"], "sha256")
        if fingerprint in visible_hashes:
            raise ValueError("same measurement file repeated under another case")
        visible_hashes.add(fingerprint)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "bundle"
        stage.mkdir(mode=0o700)
        mapping, inputs, targets, funnel = [], {}, {}, []
        for c in cases:
            uid = c["id"]
            # A fresh run may contain eligible cases and rejected records. Invalid certificates fail closed.
            entry = {k: c[k] for k in ("id", "source", "chip", "lab")}
            funnel.append(entry)
            locator = str(c.get("source_locator", "")).lower().rstrip("/")
            if study["purpose"] == "prospective" and (locator.startswith("synthetic:") or c["chip"].startswith("urn:fixture:")):
                entry["excluded"] = "synthetic fixture cannot enter prospective scoring"
                continue
            prior = (c["source"] in old or prior_records.search(locator)
                     or any(doi == locator or locator.endswith("/" + doi) for doi in old_dois))
            if prior or c.get("cohort") != "new_systematic" or c.get("mechanism") != "natural":
                entry["excluded"] = "historic, nonsystematic, engineered, or unverified provenance"
                continue
            try:
                required(c, "source_locator")
                lab = required(c, "lab")
                obs, target = public_case(manifest_path.parent, c)
                gold = labels({**c, "target_split_mhz": limit}, manifest_path.parent, visible_streams, visible_hashes, obs)
            except (ValueError, KeyError, TypeError, OSError) as exc:
                entry["excluded"] = f"invalid evidence: {exc}"
                continue
            entry["input_sha256"] = digest(obs)
            entry["endpoints"] = endpoint_reasons(gold)
            if "admit" not in entry["endpoints"].values():
                continue
            mapping.append(dict(id=uid, src=c["source"], lab=lab, chip_id=digest(c["chip"])[:20],
                                device_id=digest([c["chip"], c["device"]])[:20], window_role="fixed_power",
                                selection="all", kind="systematic", **gold))
            inputs[uid], targets[uid] = digest(obs), digest(target)
            atomic(stage/"inputs"/(uid+".json"), obs)
            atomic(stage/"judge"/(uid+".json"), target)
        counts = {endpoint: sum(row.get("endpoints", {}).get(endpoint) == "admit" for row in funnel)
                  for endpoint in ("E1", "E2", "negative", "direction_only")}
        clusters = {e: {k: len({r[k] for r in funnel if r.get("endpoints", {}).get(e) == "admit"})
                        for k in ("chip", "lab", "source")} for e in counts}
        report = dict(schema=SCHEMA, purpose=study["purpose"], endpoint_clusters=clusters, presented=len(cases),
                      admitted=len(mapping), endpoint_counts=counts, cases=funnel)
        atomic(stage/"map.json", mapping)
        atomic(stage/"intake-report.json", report)
        atomic(stage/"evidence-manifest.json", study)
        atomic(stage/"binding.json", dict(schema=SCHEMA, purpose=study["purpose"], mapping=digest(mapping),
                                          inputs=inputs, targets=targets, evidence=digest(study), intake=digest(report)))
        stage.rename(out)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", required=True, type=Path, help="judge-only prospective JSON packet manifest")
    action = p.add_mutually_exclusive_group(required=True)
    action.add_argument("--out", type=Path, help="new output directory for score-compatible bindings")
    action.add_argument("--input-hashes", action="store_true", help="print public-trajectory digests before signing sufficiency claims")
    a = p.parse_args()
    if a.input_hashes:
        path = a.manifest.resolve()
        study = json.loads(path.read_text())
        print(json.dumps({c["id"]: digest(public_case(path.parent, c)[0]) for c in study["cases"]}, indent=2))
        return
    result = prepare(a.manifest, a.out)
    with (a.out/"binding.json").open("rb") as f:
        fingerprint = hashlib.file_digest(f, "sha256").hexdigest()
    print(json.dumps({**{k: v for k, v in result.items() if k != "cases"}, "binding_sha256": fingerprint}, indent=2))


if __name__ == "__main__":
    main()
