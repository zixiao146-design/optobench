"""Offline entry points for the published PIC Core R2 data."""

import argparse
from pathlib import Path
import time
from .source import inspect, other_sources, obj, save, digest, DATA


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True, dest="mode")
    for i in ("inspect", "demo", "study", "fresh"):
        p = sub.add_parser(i)
        p.add_argument("--out", type=Path, required=True)
        if i == "inspect":
            p.add_argument("--spec", type=Path, required=True)
    args = parser.parse_args()
    start = time.perf_counter()
    out = args.out
    out.mkdir(parents=True)
    if args.mode == "inspect":
        record = inspect(obj(args.spec), out)
        print(record["shape"], record["refusals"])
        return
    if args.mode in ("demo", "fresh"):
        from .leaf import demonstrate
        from .ambiguity import exercise

        for name in ("instruments", "external", "synthetic"):
            (out / name).mkdir()
        inspect(
            dict(dataset="rmicanek_MRR01", unit="nm", channel_unit="dB", request="raw"),
            out / "instruments",
        )
        other_sources(out / "instruments")
        demonstrate(out / "external")
        exercise(out / "synthetic")
        print("SiEPIC → SAX MZI · synthetic two-branch check")
    if args.mode in ("study", "fresh"):
        from .study import calibrate, score

        folder = out / "measured"
        folder.mkdir()
        pred, reference = calibrate(folder)
        print("Committed predictions", digest(folder / "predictions.json"), flush=True)
        scores = score(folder, pred, reference)
        print(
            "Measured FSR pilot",
            scores["accepted"],
            "/",
            scores["attempted"],
            scores["metrics"],
        )
    save(
        out / "execution.json",
        dict(
            mode=args.mode,
            seconds=time.perf_counter() - start,
            protocol_sha256=digest(DATA / "preregistration.json"),
            version="2.0.0",
        ),
    )


if __name__ == "__main__":
    main()
