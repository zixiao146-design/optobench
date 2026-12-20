"""Cover a three-dimensional nuisance box. No hidden state or participant solver.
Interval images include analytic roundoff pads. See docs/pic_core_r3_rev1/bounds.md.
"""

from functools import lru_cache
from itertools import product
import math
import numpy as np
from scipy.optimize import least_squares
from ..r3.judge import wave
from ..r3.io import need, digest
from ..r3.protocol import SIG, LABELS, coordinates, legal, price
from .public import threshold

CAP = 262145
BITS = np.array(list(product((0, 1), repeat=3)), bool)
UN = "JUDGE_UNRESOLVED"
PAD = 2.0e-11
TAIL = 3.0e-8
COS = [(-1.0) ** j / math.factorial(2 * j) for j in range(11)]
SIN = [(-1.0) ** j / math.factorial(2 * j + 1) for j in range(11)]


def trig(a):
    # |a| <= 14. Scale, evaluate degree 20/21, then four doublings.
    v = a / 16
    x = v * v
    c, s = COS[-1], SIN[-1]
    for i in range(9, -1, -1):
        c, s = COS[i] + x * c, SIN[i] + x * s
    s = v * s
    for i in range(4):
        c, s = c * c - s * s, 2 * c * s
    return c, s


def frac(a, b, l, h):
    return np.where(a >= 0, a / h, a / l), np.where(b <= 0, b / h, b / l)


class Image:
    def __init__(self, p, label, ids, y):
        self.p = p
        self.label = label
        self.sign = 1 if label.endswith("+") else -1
        self.extra = label.startswith("extra")
        self.x = coordinates(ids)
        self.m = np.asarray(ids) < 0
        self.y = np.asarray(y)
        self.freq = 2 * np.pi * self.x / p["ng0"]
        self.shift = 0.5 * p["slope_per_THz"] * p["FSR_THz"] * self.x
        e = p["extra_strength"] if self.extra else 0.0
        self.h = e
        c, s = trig(5 * np.pi * self.x + 0.6)
        self.A = (1 + e * c) / (1 + e)
        self.B = e * s / (1 + e)
        self.ch, self.sh = trig(e)

    def center(self, z):
        f = wave(self.p, z, self.label, self.x, stress=False)
        v = np.abs(f) ** 2
        if self.m.any():
            iq = wave(self.p, z, self.label, self.x[self.m], cross=True, stress=False)
            v[self.m] = iq.real
            v = np.r_[v, iq.imag]
        return (v - self.y) / SIG

    def bounds(self, lo, hi):
        theta, n, b = ((lo + hi) * 0.5).T[:, :, None]
        dt, dn, db = ((hi - lo) * 0.5).T[:, :, None]
        u = theta + self.freq * (n + self.shift)
        r = dt + np.abs(self.freq) * dn
        c, s = trig(u)
        m = self.m
        if self.p["kind"] == "mzi":
            x = self.A * c - self.B * s
            y = self.A * s + self.B * c
            xr = np.abs(y) * r + 0.5 * r * r + PAD
            yr = np.abs(x) * r + 0.5 * r * r + PAD
            re, im = b * x, b * y
            dr, di = db * np.abs(x) + (b + db) * xr, db * np.abs(y) + (b + db) * yr
            mid = 0.25 * (1 + 2 * re + b * b * (self.A * self.A + self.B * self.B))
            spread = 0.25 * (
                2 * dr + db * (2 * b + db) * (self.A * self.A + self.B * self.B)
            )
            low, high = mid - spread, mid + spread
            if m.any():
                mid = self.sign * (1 - re[:, m]) * 0.5
                low[:, m] = mid - dr[:, m] / 2
                high[:, m] = mid + dr[:, m] / 2
                low = np.c_[low, (self.sign * im[:, m] - di[:, m]) / 2]
                high = np.c_[high, (self.sign * im[:, m] + di[:, m]) / 2]
        else:
            g = self.p["gap"]
            d = self.sign * g
            al = b - db + d
            ah = b + db + d
            tl = b - db - d
            th = b + db - d
            ql, qu = al * tl, ah * th
            lossl = (1 - ah * ah) * (1 - th * th)
            lossh = (1 - al * al) * (1 - tl * tl)
            a2l = al * (1 - th * th)
            a2h = ah * (1 - tl * tl)
            ds = []
            ii = []
            for sign in [1, -1] if self.extra else [1]:
                cv = c * self.ch - sign * s * self.sh
                sv = s * self.ch + sign * c * self.sh
                spread = np.abs(sv) * r + 0.5 * r * r + PAD
                cl = np.maximum(0, 1 - cv - spread)
                cu = 1 - cv + spread
                dl = (1 - qu) ** 2 + 2 * ql * cl - PAD
                dh = (1 - ql) ** 2 + 2 * qu * cu + PAD
                ds.append((dl, dh))
                if m.any():
                    # (t-a)(1-at)+a(1+t^2)(1-cos), a(1-t^2)sin.
                    dl = dl[:, m]
                    dh = dh[:, m]
                    k = -2 * d
                    rl = (
                        k * (1 - (qu if k >= 0 else ql))
                        + al * (1 + tl * tl) * cl[:, m]
                        - PAD
                    )
                    rh = (
                        k * (1 - (ql if k >= 0 else qu))
                        + ah * (1 + th * th) * cu[:, m]
                        + PAD
                    )
                    se = (abs(cv) * r + 0.5 * r * r + PAD)[:, m]
                    sl = sv[:, m] - se
                    su = sv[:, m] + se
                    il = np.where(sl < 0, a2h, a2l) * sl - PAD
                    ih = np.where(su > 0, a2h, a2l) * su + PAD
                    ii.append((*frac(rl, rh, dl, dh), *frac(il, ih, dl, dh)))
            low = 1 - lossh * sum(1 / dl for dl, dh in ds) / len(ds)
            high = 1 - lossl * sum(1 / dh for dl, dh in ds) / len(ds)
            if self.extra:
                low -= (a2h * self.sh) ** 2 / (ds[0][0] * ds[1][0])
                high -= (a2l * self.sh) ** 2 / (ds[0][1] * ds[1][1])
            if m.any():
                rl, rh, il, ih = [sum(t) / len(ii) for t in zip(*ii)]
                low[:, m] = rl
                high[:, m] = rh
                low = np.c_[low, il]
                high = np.c_[high, ih]
        return low - TAIL, high + TAIL

    def costs(self, lo, hi):
        l, h = self.bounds(lo, hi)
        delta = np.maximum(np.maximum(l - self.y, self.y - h), 0)
        lb = np.maximum(0, np.sum((delta / SIG) ** 2, axis=1) * (1 - 1e-12) - 1e-9)
        ub = (
            np.sum((np.maximum(abs(h - self.y), abs(l - self.y)) / SIG) ** 2, axis=1)
            * (1 + 1e-12)
            + 1e-9
        )
        return lb, ub


def resolve(p, label, ids, y, cap=CAP):
    n = len(y)
    low, high = threshold(n)
    dom = np.array(p["box"], float)
    seed = dom.mean(axis=0)
    stats = dict(boxes=0, point_checks=0, search_evals=0, rounds=[], local=[], cap=cap)

    def end(state, why, lower=0.0):
        need(lower <= best, "CONSISTENCY")
        return dict(
            state=state,
            why=why,
            L=float(lower),
            U=float(best),
            witness=point,
            work=stats,
        )

    point = seed
    best = 0.0
    if n == 0:
        return end("COMPATIBLE", "NO_OBSERVATION")
    f = Image(p, label, ids, y)
    best = 1e100

    def proposal(z):
        nonlocal best, point
        need(np.all((dom[0] <= z) & (z <= dom[1])), "WITNESS_DOMAIN")
        stats["point_checks"] += 1
        v = f.costs(z[None], z[None])[1][0]
        if v < best:
            best, point = v, z.copy()

    def search(z):
        def residual(v):
            stats["search_evals"] += 1
            return f.center(v)

        try:
            sol = least_squares(
                residual, z, bounds=dom, x_scale=[0.15, 0.06, 0.03], max_nfev=28
            )
            stats["local"].append([int(sol.status), int(sol.nfev)])
            proposal(sol.x)
        except (ValueError, FloatingPointError, np.linalg.LinAlgError) as err:
            stats["local"].append(str(err))

    search(seed)
    if best == 1e100:
        proposal(seed)
    if best <= low:
        return end("COMPATIBLE", "POINT")
    l, h = dom[0:1], dom[1:2]
    pruned = np.inf
    for depth in range(24):
        if stats["boxes"] + len(l) > cap:
            return end(UN, "BOX_LIMIT")
        batches = [
            f.costs(l[i : i + 2048], h[i : i + 2048]) for i in range(0, len(l), 2048)
        ]
        bound, upper = [np.concatenate(q) for q in zip(*batches)]
        stats["boxes"] += len(l)
        keep = bound <= high
        stats["rounds"].append([len(l), int(keep.sum())])
        if (~keep).any():
            pruned = min(pruned, float(min(bound[~keep])))
        if not keep.any():
            return end("EXCLUDED", "FULL_COVER", pruned)
        if depth in (2, 4, 6, 9):
            j = np.argmin(upper)
            search((l[j] + h[j]) * 0.5)
            if best <= low:
                return end("COMPATIBLE", "POINT")
        l, h = l[keep], h[keep]
        if stats["boxes"] + 8 * len(l) > cap:
            return end(UN, "BOX_LIMIT")
        middle = (l + h) * 0.5
        l, h = (
            np.where(BITS, middle[:, None], l[:, None]).reshape(-1, 3),
            np.where(BITS, h[:, None], middle[:, None]).reshape(-1, 3),
        )
    return end(UN, "DEPTH")


def assess(p, ids, y, cap=CAP):
    n = price(ids)
    need(
        legal(ids, [], p)
        and n == len(y)
        and p["sigma"] == SIG
        and np.isfinite(y).all(),
        "PAID",
    )
    dom = np.array(p["box"])
    need(
        dom.shape == (2, 3)
        and np.all(dom[1] > dom[0])
        and np.all(dom[0] >= [-0.36, 4, 0.84])
        and np.all(dom[1] <= [0.36, 4.4, 0.97])
        and 0.0 < p["gap"] <= 0.033
        and dom[1, 2] + p["gap"] < 1
        and p["ng0"] >= 4.1
        and abs(p["FSR_THz"] * p["slope_per_THz"]) < 0.02
        and 0 <= p["extra_strength"] <= 0.1
        and p["kind"] in ("mzi", "ring"),
        "CERTIFIED_RANGE",
    )
    refs = {k: resolve(p, k, ids, y, cap) for k in LABELS}
    inside = sorted(k for k, v in refs.items() if v["state"] == "COMPATIBLE")
    outside = sorted(k for k, v in refs.items() if v["state"] != "EXCLUDED")
    return dict(
        confirmed=inside,
        outer=outside,
        resolved=inside == outside,
        refs=refs,
        binding=digest([p, ids, y]),
        coordinates=coordinates(ids),
        sigma=SIG,
        n=n,
        threshold=threshold(n),
        domain=p["box"],
        family="public-3.1/no cubic",
    )
