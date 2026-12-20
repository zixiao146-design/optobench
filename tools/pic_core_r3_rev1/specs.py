"""Generate a private witness file and standalone public specs, never pass the witness to optimization."""

from pic_models.rev1.cascade import *
from pic_models.rev1 import A, OLD
from pic_models.r3.io import table
import sys

d = read(OLD / "circuits/network.json.gz")
cases = d["cases"]
folder = A / "specs"


def problem(
    cards, kind, center, w, minimum, maximum=1.0, port="in0", bounds=(-np.pi, np.pi)
):
    return dict(
        schema=SCHEMA,
        cards=cards,
        cards_sha256=digest(cards),
        spec=dict(
            kind=kind,
            center_nm=center,
            halfwidth_nm=w,
            minimum=minimum,
            maximum=maximum,
            input=port,
            output="out0",
            trim_rad=list(bounds),
        ),
    )


def witnesses(q):
    s = q["spec"]
    cand = []
    for u in np.linspace(-np.pi, np.pi, 89):
        y = abs(entry(ref(s["kind"], q["cards"], axis(s, 513), u), s)) ** 2
        cand.append((min(y), u))
    return max(cand)


if sys.argv[1] == "history":
    fixed = []
    known = []
    for k, (v, orig, wit) in enumerate(
        zip(
            d["spectra"][-8:],
            cases,
            read(A / "audit/known_witness_regression.json"),
            strict=True,
        )
    ):
        q = problem(v["cards"], v["kind"], orig["center"], 0.06, orig["minimum"])
        save(folder / "history" / f"{k}.json", q, True)
        fixed.append(dict(case=orig, trim=v["meta"]["trim"]))
        known.append(certify(q, wit["audit_only_trim"]))
        need(known[-1]["verdict"] == "MEETS", "WITNESS")
        pipeline(q, A / "cascade/history" / str(k))
    save(A / "cascade/fixed_trim_history.json", fixed)
    save(A / "cascade/known_witness_regression.json", known)
elif sys.argv[1] == "new":
    hidden = {}
    for k, kind in enumerate(["double", "hybrid"]):
        for i, center in enumerate(
            [1526.25, 1538.8, 1551.2, 1567.5, 1535.0, 1558.0, 1519.0, 1563.0]
        ):
            cards = d["spectra"][-8 + 4 * k + i % 4]["cards"]
            q = problem(
                cards,
                kind,
                center,
                0.025 + 0.006 * i,
                0.65,
                0.42 if i in [4, 5] else 1.0,
                "in1" if i % 2 else "in0",
            )
            if i == 7:
                q["spec"]["trim_rad"] = [-4.0, 4.0]
            row = dict(state=gate(q))
            if i < 4:
                level, u = witnesses(q)
                q["spec"]["minimum"] = round(max(0.0, level - (0.04 + 0.011 * i)), 5)
                row.update(
                    state="REACHABLE", proof=certify(q, u), grid_search_samples=89 * 513
                )
                need(row["proof"]["verdict"] == "MEETS", "WITNESS")
            tag = kind + str(i)
            hidden[tag] = dict(**row, binding=digest(q))
            save(folder / "new" / (tag + ".json"), q, True)
    save(A / "cascade/judge.json", hidden, True)
