"""Explicit development-only throughput trial on disjoint groups, prior to the lock."""

import time
from . import physics, baselines, ledger, trial
from .common import STATE, PRIMARY, BRIDGE, RESULTS, compact, report, digest, save


def main():
    root = STATE / "final-pilot"
    ledger.identify()
    runs = []
    start = time.monotonic()
    for i in range(6):
        frame = physics.generate(6381904, i)
        tasks = [(PRIMARY, "Q-" + arm, "") for arm in "ABCDE"] + [
            (m, "Qold", "") for m in (BRIDGE, PRIMARY)
        ]
        if i in (0, 1):
            tasks += [(PRIMARY, "Q-C", "thinking")]
        for m, a, v in tasks:
            o = physics.observe(frame, m)
            pack = baselines.evaluate(o)
            folder = root / f"{i:03}" / m / (a + v)
            r = trial.run(folder, o, pack, a, v, i % 6)[a]
            rec = dict(i=i, plan=m, arm=a, variant=v, input=digest(o), **r)
            save(folder / "development.json", rec)
            runs.append(rec)
            print(
                i,
                m,
                a,
                v,
                r["seconds"],
                r["prompt_tokens"],
                r["output_tokens"],
                r["action"],
                r["error"],
                flush=True,
            )
    report(
        RESULTS / "final-pilot.json",
        dict(
            groups=6,
            requests=sum(r["calls"] for r in runs),
            wall_seconds=round(time.monotonic() - start, 3),
            runs=runs,
        ),
    )
    print(
        compact(dict(rows=len(runs), errors=sum(r["error"] is not None for r in runs)))
    )


if __name__ == "__main__":
    main()
