"""Public development example. Print one prompt, or use an explicitly selected installed local reader."""

from pathlib import Path
import argparse
import json
from .common import HIST, compact, require, digest
from . import messages, baselines, ledger, trial


def packet(i, arm, model):
    # Use disjoint, published development data only; pass the public dictionary downstream.
    from .physics import generate, observe

    obs = observe(generate(6381904, i))
    pack = baselines.evaluate(obs)
    return (
        obs,
        pack,
        messages.request(
            obs, pack, arm, reverse=bool(i % 2), model=model, rotation=i // 2
        ),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--arm", choices=["Q-" + a for a in "ABCDE"] + ["Qold"], default="Q-C"
    )
    p.add_argument("--index", type=int, choices=range(6), default=0)
    p.add_argument("--model", default=HIST["model"])
    p.add_argument("--digest")
    p.add_argument(
        "--live", type=Path, help="Separate directory for a local development session"
    )
    p.add_argument(
        "--check",
        type=Path,
        help="Compare the request against a stored development intent",
    )
    args = p.parse_args()
    obs, pack, body = packet(args.index, args.arm, args.model)
    if args.check:
        require(
            json.loads(args.check.read_bytes()) == body, "development request differs"
        )
    if args.live is None:
        print(compact(body))
        return
    require(
        args.digest and len(args.digest) == 64,
        "explicit sha256 digest required for live test",
    )
    ledger.identify(args.model, args.digest)
    folder = args.live.resolve() / args.digest / digest(body)
    result = trial.run(folder, obs, pack, args.arm, order=args.index, model=args.model)
    print(compact(result))


if __name__ == "__main__":
    main()
