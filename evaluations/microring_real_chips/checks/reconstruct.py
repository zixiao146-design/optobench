"""Recover the registered judge binding from verified original data and the original local key."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from ..__main__ import checks, sha
from ..acquire import HERE, STATE
from ..binding import build, digest


def reconstruct(destination):
    freeze = json.loads((HERE / "freeze.json").read_text())
    key = STATE / "binding-key.bin"
    if not key.is_file() or sha(key) != freeze["hmac_key_commitment"]:
        raise ValueError("the registered judge key is required in OPTO_REAL_STATE/binding-key.bin")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as scratch:
        work = Path(scratch) / "blind"
        binding = build(work)
        if digest(binding) != freeze["binding"] or binding["mapping"] != freeze["mapping"]:
            raise ValueError("reconstructed blind binding does not match the registration")
        if destination.exists():
            if checks(destination) != checks(work):
                raise ValueError("existing blind directory differs; kept original")
        else:
            work.rename(destination)
    return {"samples": len(binding["inputs"]), "candidate_rows": binding["windows"], "binding": digest(binding)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=STATE / "blind", help="judge-only destination")
    args = parser.parse_args()
    print(json.dumps(reconstruct(args.out), sort_keys=True))
