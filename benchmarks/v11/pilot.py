"""Common preflight on a single prespecified development subset."""

from pathlib import Path
from collections import Counter
from optobench.v11.ledger import Journal, home
from optobench.v11 import runner, adapter
from optobench.v1.common import require, strict, read, write, digest, dumps
from optobench.v1.runner import stable, exclusive
from optobench.v1.model import transport, HOST

HERE = Path("benchmarks/v11")


def metadata(key):
    name = adapter.MODELS[key]
    cfg = dict(kind="ollama", **adapter.inventory(name))
    require(
        cfg["digest"] == read("benchmarks/v1/freeze.json")["models"][key]["digest"],
        "weight changed",
    )
    return cfg


def resident(out, cfg):
    if not (out / "loaded.json").exists():
        seen = strict(transport(HOST + "/api/ps"))["models"]
        write(
            out / "loaded.json",
            [{k: r[k] for k in ("name", "digest", "context_length")} for r in seen],
            once=True,
        )
    models = read(out / "loaded.json")
    return any(
        v["digest"] == cfg["digest"] and v["context_length"] == adapter.OPTIONS["num_ctx"]
        for v in models
    )


def main():
    require(not (HERE / "freeze.json").exists(), "frozen")
    with exclusive(home()):
        db = Journal()
        for key in adapter.MODELS:
            cfg = metadata(key)
            prefix = home() / "confirm" / key
            stable(prefix / "config.json", cfg)
            for track in ("tools", "direct"):
                folder = prefix / track

                def ongoing(i, n, r):
                    if i == 1:
                        require(resident(folder, cfg), "loading")
                    if i % 6 == 0:
                        print(key, track, i, n, db.counts(), flush=True)

                runner.run(
                    folder,
                    "dev",
                    track,
                    key,
                    cfg,
                    {"subset": True, "task": "predict"},
                    phase="pilot",
                    db=db,
                    namespace=f"confirm/{key}/{track}",
                    release=track == "direct",
                    callback=ongoing,
                )
                rows = runner.replay(folder)
                require(len(rows) == 8, "pilot")
                result = dict(
                    n=len(rows),
                    calls=sum(r["calls"] for r in rows),
                    valid=sum(r["valid"] for r in rows),
                    seconds=round(sum(r["seconds"] for r in rows), 6),
                    max_output=max(
                        s["output"]
                        for f in folder.glob("sessions/*/first.json")
                        for s in read(f)["steps"]
                    ),
                    reasons=dict(Counter(r["reason"] for r in rows)),
                    score_hash=digest(rows),
                )
                stable(folder / "pilot.json", result)
                print(dumps(result), flush=True)
        db.close()


if __name__ == "__main__":
    main()
