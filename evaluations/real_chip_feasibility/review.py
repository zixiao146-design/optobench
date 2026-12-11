"""Offline replay of the source data, fixed openings and both R1 intake commands."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from evaluations.microring_real_chips.binding import digest
from evaluations.microring_real_chips.checks.intake import public_case
from .resources import DEFAULT_CACHE

RESULTS = Path(__file__).with_name("results")
INTAKE = "evaluations.microring_real_chips.checks.intake"


def without_ids(manifest):
    packet = json.loads(manifest.read_bytes())
    values = []
    for case in packet["cases"]:
        obs, _ = public_case(manifest.parent, case)
        del obs["start"]["case_id"]
        values.append(digest(obs))
    return digest(values)


def run_module(module, *args, stdout=None):
    subprocess.run(
        [sys.executable, "-m", module, *map(str, args)], stdout=stdout, check=True
    )


def check(condition, details):
    if not condition:
        raise ValueError(details)


def replay(cache, run, ids):
    selected_ids = ids if ids is not None else cache / "private-ids.json"
    exact = selected_ids.is_file()
    if ids is not None and not exact:
        raise FileNotFoundError(ids)
    if not exact:
        selected_ids = run / "new-private-ids.json"
    output = run / "screen"
    run_module(
        "evaluations.real_chip_feasibility.screen",
        "--cache",
        cache,
        "--out",
        output,
        "--ids",
        selected_ids,
    )
    manifest = output / "packet/manifest.json"
    with (output / "input-hashes.json").open("wb") as stream:
        run_module(INTAKE, "--manifest", manifest, "--input-hashes", stdout=stream)
    with (output / "receipt.json").open("wb") as stream:
        run_module(
            INTAKE, "--manifest", manifest, "--out", output / "intake", stdout=stream
        )
    for name in (
        "screen.json",
        "wang-windows.csv",
        "published-openings.csv",
        "chen-visible-points.csv",
        "xu-visible-points.csv",
        "example-opening.csv",
    ):
        check((output / name).read_bytes() == (RESULTS / name).read_bytes(), name)
    audit = json.loads((RESULTS / "audit.json").read_bytes())
    check(
        without_ids(manifest) == audit["ordered_public_payloads_without_case_id"],
        "public observations changed",
    )
    report = json.loads((output / "intake/intake-report.json").read_bytes())
    cases = report["cases"]
    hashes = json.loads((output / "input-hashes.json").read_bytes())
    check(
        {c["id"]: c["input_sha256"] for c in cases} == hashes,
        "receipts disagree on public inputs",
    )
    reasons = {
        ep: dict(Counter(c["endpoints"][ep] for c in cases))
        for ep in report["endpoint_counts"]
    }
    check(reasons == audit["endpoint_reasons"], "exclusions changed")
    clusters = {k: len({c[k] for c in cases}) for k in audit["presented_clusters"]}
    check(clusters == audit["presented_clusters"], "chip/source/team count changed")
    receipt = json.loads((output / "receipt.json").read_bytes())
    reference = json.loads((RESULTS / "receipt.json").read_bytes())
    check(
        {k: v for k, v in receipt.items() if k != "binding_sha256"}
        == {k: v for k, v in reference.items() if k != "binding_sha256"},
        "endpoint counts changed",
    )
    if exact:
        for name, sha in audit["private_file_sha256"].items():
            check(hashlib.sha256((output / name).read_bytes()).hexdigest() == sha, name)
        check(
            sorted(hashes.values()) == audit["anonymous_inputs_sha256"],
            "anonymous input digests changed",
        )
        check(
            (output / "intake/binding.json").read_bytes()
            == (RESULTS / "binding.json").read_bytes(),
            "original binding changed",
        )
    print(
        json.dumps(
            dict(
                presented=len(cases),
                admitted=report["admitted"],
                endpoints=report["endpoint_counts"],
                source_chip_team=clusters,
                id_roster="original" if exact else "fresh",
                binding_sha256=receipt["binding_sha256"],
                model_requests=0,
            )
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--ids", type=Path, help="original local anonymous roster")
    parser.add_argument(
        "--out", type=Path, help="optional new directory in which to retain the review"
    )
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        replay(args.cache, args.out, args.ids)
    else:
        with tempfile.TemporaryDirectory() as folder:
            replay(args.cache, Path(folder), args.ids)


if __name__ == "__main__":
    main()
