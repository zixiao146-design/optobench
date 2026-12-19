"""python -m pic_core simulate --spec ... --out ..."""

import argparse
from pathlib import Path
import json
from .api import from_document, empty
from .samples import RING, MZI, OUTSIDE


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate JSON key")
    return dict(pairs)


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="op", required=True)
    for op in ("demo", "simulate"):
        cmd = sub.add_parser(op)
        cmd.add_argument("--out", type=Path, required=True)
        if op == "simulate":
            cmd.add_argument("--spec", type=Path, required=True)
    args = parser.parse_args()
    if args.op == "demo":
        for name, doc in (("ring", RING), ("mzi", MZI), ("outside", OUTSIDE)):
            result = from_document(doc)
            save(args.out / (name + ".json"), result.to_dict())
            print(name, result.execution, result.model_scope)
            if name == "outside":
                ok = result.execution == "INPUT_ERROR" and result.model_scope == "OUT_OF_DOMAIN"
            else:
                ok = result.execution == "COMPLETED"
            if not ok:
                return 1
        return 0
    try:
        result = from_document(json.loads(args.spec.read_text(), object_pairs_hook=unique))
    except (ValueError, OSError, RecursionError) as exc:
        result = empty()
        result.diagnostics.append(str(exc))
    save(args.out, result.to_dict())
    print(result.execution, result.model_scope, *result.diagnostics)
    return {"COMPLETED": 0, "INPUT_ERROR": 2, "BACKEND_ERROR": 3, "NUMERICAL_RISK": 4}[
        result.execution
    ]


if __name__ == "__main__":
    raise SystemExit(main())
