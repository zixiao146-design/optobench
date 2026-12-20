"""White-box public tools. The judge never imports this module."""

import time
import numpy as np
from scipy.optimize import least_squares, minimize
from scipy.special import logsumexp, softmax
from .protocol import SIG, POWER, IQ, LABELS, GRID, INIT, coordinates, LEVELS, price
from .io import digest, need


def response(p, z, label, x, u=0.0, grad=False):
    """Reduced through/cross entries and exact continuous partials."""
    w, n, b = z
    r = 1 if label.endswith("+") else -1
    ex = label.startswith("extra")
    f = 2 * np.pi * x / p["ng0"]
    arg = w + f * (n + 0.5 * p["slope_per_THz"] * x * p["FSR_THz"])
    if p["kind"] == "mzi":
        z0 = np.exp(-1j * arg)
        if ex:
            h = p["extra_strength"]
            z0 *= (1 + h * np.exp(-1j * (np.pi * 5 * x + 0.6))) / (1 + h)
        trim = np.exp(-1j * u)
        y = z0 * b
        left, right = (1.0, y) if r == 1 else (y, 1.0)
        bar = (left + right * trim) * 0.5
        cross = (left - right * trim) * 0.5
        if grad:
            base = z0 * (trim if r == 1 else 1.0) * 0.5
            a = -1j * b * base
            j = np.array([a, a * f, base]).T
            return bar, cross, j, -r * j, -0.5j * right * trim + 0.0 * y
        return bar, cross
    a = b + r * p["gap"]
    t = b - r * p["gap"]

    def single(shift):
        z0 = np.exp(-1j * (arg + u + shift))
        v = a * z0
        den = 1 - t * v
        val = (t - v) / den
        if not grad:
            return val
        d = 1 / den**2
        jz = d * (t * t - 1)
        return np.stack([val, -1j * v * jz, d * (1 - v * v) + z0 * jz])

    h = p["extra_strength"]
    y = (single(h) + single(-h)) * 0.5 if ex else single(0.0)
    if not grad:
        return y, y
    v, d, db = y
    j = np.stack([d, d * f, db], axis=1)
    return v, v, j, j, d


def fixed_plan(p, budget, coherent=True):
    field = [-1] if coherent and p["coherent"] else []
    n = budget - price(field) - len(INIT)
    remaining = list(set(range(len(POWER))) - set(INIT))
    ans = field.copy()
    for val in np.linspace(-0.805, 0.805, n):
        j = min(remaining, key=lambda i: (abs(POWER[i] - val), i))
        ans.append(j)
        remaining.remove(j)
    return ans


class Bench:
    def __init__(self, p, level):
        self.p = p
        self.limit = LEVELS[level]
        self.c = [0] * 4
        self.tr = []
        self.fits = []
        self.fallback = 0
        self.ids = []
        self.calls = []

    def pay(self, mode, label, x, z, u=0.0, grad=False):
        n = len(x)
        self.c[1] += 1
        self.c[2] += int(grad)
        self.c[3] += n
        need(all(i <= j for i, j in zip(self.c, self.limit)), "BUDGET")
        t = time.perf_counter()
        y = response(self.p, z, label, x, u, grad)
        self.tr.append([mode, label, list(z), u, n, int(grad), time.perf_counter() - t])
        return y

    def acquire(self, request, ids):
        if not ids:
            return
        self.c[0] += price(ids)
        need(self.c[0] <= self.limit[0], "BUDGET")
        data = request(ids)
        self.ids += ids
        self.calls.append((ids, data))

    def fit(self, labels, steps, multi=True):
        ids = self.ids
        x = coordinates(ids)
        obs = []
        im = []
        for j, d in self.calls:
            obs += d[: len(j)]
            im += d[len(j) :]
        y = np.array(obs + im)
        m = np.array(ids) < 0
        p = self.p
        starts = [0.0, -0.168, 0.168] if multi else [0.0]
        out = []
        for label in labels:

            def fun(z, jac=False):
                resp = self.pay("jac" if jac else "residual", label, x, z, grad=jac)
                a, c = resp[:2]
                if jac:
                    j = 2 * np.real(a.conj()[:, None] * resp[2])
                    j[m] = resp[3][m].real
                    return np.vstack([j, resp[3][m].imag]) / SIG
                v = abs(a) ** 2
                v[m] = c[m].real
                return (np.r_[v, c[m].imag] - y) / SIG

            seeds = []
            for w in starts:
                z0 = np.array([w, p["ng0"], p["base"]])
                seeds.append((np.linalg.norm(fun(z0)), z0))
            fits = []
            for _, z in sorted(seeds, key=lambda t: t[0])[
                : 2 if multi and steps >= 10 else 1
            ]:
                r = least_squares(
                    fun,
                    z,
                    jac=lambda q: fun(q, True),
                    bounds=p["box"],
                    max_nfev=steps // 2 if multi and steps >= 10 else steps,
                    x_scale=[0.15, 0.06, 0.03],
                    ftol=1e-7,
                    gtol=1e-6,
                )
                fits.append(
                    dict(
                        label=label,
                        z=r.x,
                        chi2=2 * r.cost,
                        red=2 * r.cost / (len(y) - 3),
                        nfev=r.nfev,
                        status=r.status,
                        init=z,
                    )
                )
            self.fits.append(dict(ids=ids.copy(), starts=fits))
            out.append(min(fits, key=lambda t: t["chi2"]))
        return sorted(out, key=lambda t: t["chi2"])

    def disagreement(self, models, n):
        # Phase cost is two scalar channels. Spread is a finite unweighted proxy.
        options = [i for i in range(len(POWER)) if i not in self.ids]
        if self.p["coherent"]:
            options += list(range(-len(IQ), 0))
        x = coordinates(options)
        values = []
        for d in models:
            a, b = self.pay("spread", d["label"], x, d["z"])
            values.append(np.where(np.array(options) < 0, b, abs(a) ** 2))
        var = np.var(values, axis=0) / np.where(np.array(options) < 0, 2, 1)
        self.selection = dict(options=options, variance=var)
        if np.max(var) < 1e-14:
            self.fallback += 1
            return fixed_plan(self.p, n + len(INIT))
        bids = []
        # keep one third for broad context, avoid buying the same resonance shoulder repeatedly
        for i in np.argsort(-var, kind="stable"):
            j = options[i]
            if j < 0 and any(k < 0 for k in bids):
                continue
            if j >= 0 and any(
                k >= 0 and abs(POWER[j] - POWER[k]) < 0.006 for k in bids
            ):
                continue
            if price(bids + [j]) <= n * 2 // 3:
                bids.append(j)
        for v in np.linspace(-0.8, 0.8, n - price(bids)):
            bids.append(
                min(
                    (j for j in options if j >= 0 and j not in bids),
                    key=lambda j: abs(POWER[j] - v),
                )
            )
        return bids

    def forecast(self, selected):
        predictions = []
        for c in selected:
            a, _ = self.pay("forecast", c["label"], GRID, c["z"])
            predictions.append(abs(a) ** 2)
        return dict(
            power=np.mean(predictions, axis=0),
            bounds=[np.min(predictions, axis=0), np.max(predictions, axis=0)],
            curves=predictions,
        )

    def design(self, selected):
        p = self.p
        ring = p["kind"] == "ring"
        s = p["specification"]
        x0 = s["x0"]
        d = 0.0021 if ring else 0.0141
        x = (
            x0
            + np.r_[
                np.linspace(-d, d, 7),
                -0.5 + np.linspace(-0.014, 0.014, 5),
                0.5 + np.linspace(-0.014, 0.014, 5),
            ]
        )
        trace = []

        def objective(v):
            losses = []
            grads = []
            for c in selected:
                y, _, _, _, g = self.pay("opt", c["label"], x, c["z"], v[0], True)
                h = abs(y) ** 2
                dh = 2 * np.real(y.conj() * g)
                loss = h[:7].mean() + 1 - h[7:].mean()
                losses.append(loss if ring else 2 - loss)
                grads.append((1 if ring else -1) * (dh[:7].mean() - dh[7:].mean()))
            trace.append(dict(trim=v[0], loss=losses, derivative=grads))
            r = np.array(losses) * 24
            return logsumexp(r) / 24, np.array([softmax(r) @ grads])

        candidates = []
        for c in selected:
            z = c["z"]
            u = -z[0] - 2 * np.pi * x0 * z[1] / p["ng0"]
            candidates.append(u if ring or c["label"].endswith("+") else -u)
        initial = float(np.mean(candidates))
        candidates.append(initial)
        room = (self.limit[2] - self.c[2]) // len(selected)

        def limit(v):
            if len(trace) >= room:
                raise StopIteration
            return objective(v)

        status = "ANALYTIC_START"
        if room:
            try:
                res = minimize(
                    limit,
                    [initial],
                    jac=True,
                    method="L-BFGS-B",
                    bounds=[(-np.pi, np.pi)],
                    options={"maxiter": min(18, room)},
                )
                status = int(res.status)
                candidates.append(float(res.x[0]))
            except StopIteration:
                status = "CAP"
        checks = []
        for u in candidates:
            results = []
            # dense local candidate test, independent of grader grids
            local = x0 + np.linspace(-0.205, 0.205, 301)
            for c in selected:
                y = (
                    abs(
                        self.pay("candidate", c["label"], np.r_[x, local], c["z"], u)[0]
                    )
                    ** 2
                )
                passband, stop = (y[7:17], y[:7]) if ring else (y[:7], y[7:17])
                half = (min(y[17:]) + np.median(passband)) / 2
                width = np.count_nonzero(y[17:] < half) * 0.41 / 300 if ring else None
                ratio = p["ng0"] / c["z"][1]
                slacks = dict(
                    passed=min(passband) - s["pass_min"],
                    stopped=s["stop_max"] - max(stop),
                    fsr=min(ratio - s["fsr_ratio"][0], s["fsr_ratio"][1] - ratio),
                    length=s["max_um"] - p["length_um"],
                    trim=np.pi - abs(u),
                    floor=max(stop) - s["same_channel_floor"],
                )
                if ring:
                    slacks["width"] = min(
                        width - s["width_FSR"][0], s["width_FSR"][1] - width
                    )
                results.append(
                    dict(
                        label=c["label"],
                        margin=slacks,
                        power=y,
                        width=width,
                        loss=1 - min(passband) + max(stop),
                    )
                )
            checks.append(
                dict(
                    trim=u,
                    profiles=results,
                    feasible=all(min(q["margin"].values()) >= 0 for q in results),
                    worst=max(q["loss"] for q in results),
                )
            )
        best = min(checks, key=lambda b: (not b["feasible"], b["worst"]))
        return dict(
            trim=best["trim"],
            feasible=best["feasible"],
            initial=initial,
            checks=checks,
            trace=trace,
            optimizer=status,
        )
