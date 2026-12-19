"""Limited historical cross-check on public v1.0 dev. No model calls."""

from optobench.v1 import judge
from optobench.v1.common import lines, require, dumps
from optobench.v1.physics import forward
from optobench.v11.ledger import Journal


def audit():
    rows = [q for q in lines("benchmarks/v1/dev.jsonl") if q["task"] == "diagnose"]
    hits = solved = 0
    for q in rows:
        target, state = judge.compatible(q)
        est = (
            "insufficient"
            if q["bound"] > 0.004
            else ("equivalent" if q["channel"] == "power" and len(q["x"]) == 2 else "unique")
        )
        hits += est == state
        if est == "equivalent":
            y = [forward(q["device"], p, q["channel"], q["x"], m) for m, p in q["candidates"]]
            mask = [
                int(
                    any(
                        i != j and max(abs(a - b) for a, b in zip(z, w)) < 1e-9
                        for j, w in enumerate(y)
                    )
                )
                for i, z in enumerate(y)
            ]
            solved += mask == target
    q = next(q for q in rows if q["id"] == "0a30151f939304985c7c")
    m, p = q["candidates"][2]
    alt = dict(q, readings=forward(q["device"], p, q["channel"], q["x"], m))
    masks = [judge.compatible(r)[0] for r in (q, alt)]
    require(masks == [[1, 1, 0], [0, 0, 1]], "historical contrast")
    return dict(
        n=len(rows),
        state_correct=hits,
        equivalent_exact=solved,
        readings=[q["readings"], alt["readings"]],
        support=masks,
    )


if __name__ == "__main__":
    j = Journal()
    print(dumps(audit()), j.counts())
    j.close()
