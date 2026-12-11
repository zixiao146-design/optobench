"""Write a synthetic format example for the R1 gate. No model or real chip data."""
import argparse
import hashlib
from pathlib import Path

import numpy as np

from ..acquire import atomic
from ..binding import digest
from .intake import SCHEMA, SCOPE, public_case


def reference(root, name, acquisition, channel):
    data = (root / name).read_bytes()
    return dict(file=name, sha256=hashlib.sha256(data).hexdigest(), acquisition=acquisition, channel=channel)


def fixture_case(root, i, centers=(-7., 4.)):
    x = np.linspace(-100, 100, 2001)
    power = np.ones_like(x)
    for center, depth in zip(centers, (.35 + .002*i, .3 + .01*i)):
        power -= depth / (1 + ((x - center) / 1.2)**2)
    file = f"fixture-{i}.csv"
    np.savetxt(root/file, np.column_stack((x, power)), delimiter=",", header="offset_mhz,power", comments="")
    c = dict(id=f"{i:020x}", source="fictional-archive", source_locator="synthetic://format-fixture",
             lab="fixture-team", chip=f"urn:fixture:chip:{i}", device="fixture-ring", mode="TE0",
             condition="fixture cold", cohort="new_systematic", mechanism="natural",
             resolution_mhz=.2, halfwidth_mhz=100., measurement=reference(root, file, f"fixture-scan-{i}", "power"), claims={})
    return c


def fixture_claim(root, c, key, method, value, **kwargs):
    file = f"proof-{c['id']}-{key}.txt"
    (root/file).write_text(f"SYNTHETIC FORMAT FIXTURE: {file}; no physical evidence.")
    claim = dict(value=value, method=method, scope={k: c[k] for k in SCOPE}, reviewer="fixture-reviewer",
                 basis="synthetic calibration record, for tests only", role="judge_only",
                 evidence=reference(root, file, f"judge-scan-{c['id']}", key), **kwargs)
    c["claims"][key] = claim
    return claim


def example(out):
    out.mkdir(parents=True, exist_ok=False)
    centers = [(0.,), (-7., 4.), (2.,), (-30., 30.)]
    cases = [fixture_case(out, i, pair) for i, pair in enumerate(centers, 1)]
    obs, _ = public_case(out, cases[0])
    fixture_claim(out, cases[0], "branch", "independent_coupling_calibration", "under")
    fixture_claim(out, cases[0], "sufficiency", "calibrated_candidate_separation", True,
                  input_sha256=digest(obs))
    fixture_claim(out, cases[1], "split", "registered_independent_repeat", "natural",
                  centers_mhz=[-7, 4], registration_tolerance_mhz=1.7)
    fixture_claim(out, cases[2], "split", "independent_mode_resolved_port", "negative",
                  reference_resolution_mhz=.5, exclusion_limit_mhz=2.)
    manifest = out / "manifest.json"
    atomic(manifest, dict(schema=SCHEMA, purpose="synthetic-format-fixture", target_split_mhz=5., cases=cases))
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="fresh directory for mock input files")
    print(example(parser.parse_args().out))
