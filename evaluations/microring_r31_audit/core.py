"""输入承诺、表格和器件配对推断。"""

import csv
import gzip
from hashlib import sha256
import itertools
import json
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

HERE = Path(__file__).resolve().parent
R3 = HERE.parent / "microring_physical_reasoning_r3"
RESULTS = R3 / "results"
PRIMARY = "M1-49"
PLANS = (PRIMARY, "M0-49", "M3-25", "M4-49", "M1-97", "M7-1025")
DOMAINS = ("parameter", "instrument", "external", "equivalent")
FAMILIES = ("single", "split", "neighbor")
LEGACY = ("Qold", "B2")
SEED, DRAWS = 310031, 20000


def check(test, what):
    if not test:
        raise ValueError(str(what))


def compact(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def digest(obj):
    return sha256(compact(obj).encode()).hexdigest()


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, obj):
    path.write_text(
        json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    )


def inventory(state):
    check(
        sha(HERE / "inputs.json") == "03d538b0f7024f9d2385415ea9df9c9c60ec32dfc6ca3a7de728e23de7dd1644",
        "输入承诺",
    )
    expected = read(HERE / "inputs.json")
    published = read(R3 / "verification.json")["hashes"]
    for name, h in list(expected["public"].items()) + list(published.items()):
        p = R3 / name
        check(p.resolve().is_relative_to(R3) and sha(p) == h, name)
    if state is not None:
        for k, record in expected["private"].items():
            if k == "pilot-optional.py":
                check(
                    (state / k).resolve().is_relative_to(state) and sha(state / k) == record["sha256"], k
                )
                continue
            if k in ("sealed", "development"):
                (base,) = (state / "matrix").glob(k + "-*")
                paths = [p for p in base.rglob("*") if p.is_file() and p.suffix in (".gz", ".sha")]
            else:
                base = state / k
                paths = [
                    p
                    for p in base.rglob("*.json")
                    if p.name
                    in ("completed.json", "development.json", "intent.json", "first.json", "tool.json")
                ]
            check(len(paths) == record["files"], (k, len(paths), "缺档或多档"))
            h = sha256()
            for p in sorted(paths):
                check(not p.is_symlink() and p.resolve().is_relative_to(state), k)
                h.update((p.relative_to(base).as_posix() + "\t" + sha(p) + "\n").encode())
            check(h.hexdigest() == record["sha256"], k)
    return len(published)


def rows(name):
    with gzip.open(RESULTS / (name + ".csv.gz"), "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def table(out, name, data):
    data = list(data)
    check(data, name)
    with (out / (name + ".csv")).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(data)


def canon(names):
    a = names.split("|") if isinstance(names, str) and names else list(names)
    check(len(set(a)) == len(a) and set(a) <= set(FAMILIES), a)
    return "|".join(sorted(a))


SETS = tuple(canon(c) for n in (1, 2, 3) for c in itertools.combinations(FAMILIES, n))


def rate(k, n):
    return k / n if n else None


def pair(a, b):
    """每个器件贡献一个联合结果。差的分布只需保留 +1、-1 和 0 频数。"""
    check(len(a) == len(b) and len(a) > 0, "配对分母")
    counts = np.bincount([2 * int(x) + int(y) for x, y in zip(a, b)], minlength=4)
    neither, right, left, both = map(int, counts)
    n = len(a)
    # 每组比较重置种子，避免因增删其他表格而改变区间。
    boot = np.random.default_rng(SEED).multinomial(n, [left / n, right / n, (both + neither) / n], DRAWS)
    lo, hi = np.quantile((boot[:, 0] - boot[:, 1]) / n, [0.025, 0.975])
    p = binomtest(left, left + right, 0.5).pvalue if left + right else 1.0
    return dict(
        n=n,
        left_only=left,
        right_only=right,
        both=both,
        neither=neither,
        net=left - right,
        delta=(left - right) / n,
        lo=float(lo),
        hi=float(hi),
        p_exact=p,
    )


def holm(records):
    floor = 0.0
    for j, r in enumerate(sorted(records, key=lambda v: v["p_exact"])):
        floor = max(floor, r["p_exact"] * (len(records) - j))
        r["p_holm"] = min(1.0, floor)
