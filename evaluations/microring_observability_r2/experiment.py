"""Paired R2 protocol. No powers from the validation frame are passed to a selector or fitter."""

from functools import lru_cache
import hashlib
import numpy as np
from evaluations.microring_real_chips.checks.intake import visible_pair
from evaluations.microring_real_chips.observations import observation
from .sampling import BUDGETS, select
from .simulation import X, TEST, generate
from .refit import diagnostic
from .reader import predict, shape, frozen_reader, deletion, direction

# M5 at 49 and M6 share other arms' first-scan readings. Reuse their computations exactly.
ARMS = (
    [("M0", 49)]
    + [
        (m, n)
        for m in ("M1", "M2", "M3", "M4", "M5")
        for n in BUDGETS
        if (m, n) != ("M5", 49)
    ]
    + [("M7", 1025)]
)


@lru_cache(None)
def fixed(m, n):
    return select(X, None, m, None if m == "M7" else n)


def registered(x, y, centers, resolution):
    if centers is None:
        return 0
    lo, hi = centers
    certificate = dict(
        centers_mhz=[lo, hi], registration_tolerance_mhz=min(0.012, 0.21 * (hi - lo))
    )
    # All dimensions use the same conversion (1 rad = 1 MHz for this numerical call).
    return int(visible_pair(dict(x=x, values=y), certificate, 0.32, resolution))


def controls(info):
    if "locked_amplitude" not in info:
        return {}
    h = info["locked_amplitude"]
    z = complex(info["relative_readout_real"], info["relative_readout_imag"])
    phase = info["reference_phase"] + info["ref_error"]
    paired = {}
    for kind in ("power", "known", "unknown", "shared", "independent"):
        outcomes = []
        for sign in (1, -1):
            value = 0.0
            if kind == "known":
                value = sign * h + info["in_phase_error"]
            if kind == "shared":
                value = sign * (z * np.exp(-1j * phase)).real
            verdict, p = direction(value, kind in ("known", "shared"))
            outcomes.append(
                [
                    verdict != 0,
                    verdict == sign,
                    verdict == -sign,
                    (p - (sign == 1)) ** 2,
                ]
            )
        for k, v in zip(
            ("cover", "correct", "wrong", "brier"),
            np.mean(outcomes, axis=0),
            strict=True,
        ):
            paired[kind + "_" + k] = v
    return paired


def group(seed, i):
    data = generate(seed, i)
    meta = data.metadata
    paired = controls(meta)
    y = data.observed
    res = meta["resolution"]
    targets = data.centers
    noise = np.hypot(meta["sigma"], meta["lsb"] / np.sqrt(12))
    opening, _ = observation(X, y, 0.32)
    legacy = frozen_reader(opening)
    raw_indices = fixed("M0", 49)
    monitor = np.asarray(opening["start"]["normalization_monitor"]["x"])
    if not np.allclose(
        opening["start"]["initial"]["x"], X[raw_indices], rtol=0, atol=1e-15
    ):
        raise ValueError("R1 aperture changed")
    legacy["r1_actual_cost"] = len(
        np.unique(np.r_[monitor, opening["start"]["initial"]["x"]])
    )
    rows = []
    for m, n in ARMS:
        idx = select(X, y, m, n) if m == "M4" else fixed(m, n)
        xx, powers = X[idx], y[idx]
        if len(idx) != n or (np.diff(idx) <= 0).any():
            raise ValueError("invalid billed set")
        morph = shape(xx, powers)
        visible = registered(xx, powers, targets, res) if morph == 1 else 0
        clean = registered(xx, data.clean[idx], targets, res)
        continuous = registered(xx, np.maximum(data.noisy[idx], 0.0), targets, res)
        fit, pred, candidates = predict(xx, powers, noise, TEST)
        rmse = 2.0 if pred is None else np.sqrt(np.mean((pred - data.validation) ** 2))
        record = dict(
            group=meta["group"],
            kind=meta["kind"],
            method=m,
            budget=n,
            cost=n,
            span=meta["span"],
            resolution=res,
            step=np.median(np.diff(xx)),
            eligible=meta["eligible"],
            morph=morph,
            visible=visible,
            clean=clean,
            unrounded=continuous,
            rmse=rmse,
            **fit,
        )
        if n == 49:
            try:
                if candidates is None:
                    raise ValueError("base fit failed")
                extra, calibrated = diagnostic(xx, powers, noise, res, candidates, TEST)
                record.update(
                    extra,
                    corrected_rmse=np.sqrt(
                        np.mean((calibrated - data.validation) ** 2)
                    ),
                )
            except (
                ValueError,
                RuntimeError,
                FloatingPointError,
                np.linalg.LinAlgError,
            ) as exc:
                record.update(
                    corrected_alarm=-1, refit_error=str(exc), corrected_rmse=2.0
                )
            record["stable_n"] = deletion(xx, powers, morph)
            record["deletions"] = n
        if m == "M0":
            same_mask = dict(record, method="M5")
            record.update(meta, **paired, **legacy)
            record["input_hash"] = hashlib.sha256(
                xx.tobytes() + powers.tobytes()
            ).hexdigest()
        rows.append(record)
        if m == "M1":
            # Registration is known in this simulation. An independent frame can also
            # check repeatability at the already chosen frequencies. It is judge-only.
            rows.append(
                {
                    **record,
                    "method": "M6",
                    "replicate_morph": shape(xx, data.repeat[idx]),
                    "replicate_visible": registered(xx, data.repeat[idx], targets, res),
                    "validation_cost": n,
                }
            )
    base = rows[0]
    if meta["span"] > 0 and not base["visible"]:
        uniform = next(r for r in rows if (r["method"], r["budget"]) == ("M1", 49))
        if not meta["intrinsic"]:
            cause = "intrinsic"
        elif not meta["eligible"]:
            cause = "resolution"
        elif base["unrounded"]:
            cause = "quantization"
        elif base["clean"]:
            cause = "noise"
        elif uniform["clean"]:
            cause = "mask"
        elif rows[-1]["clean"]:
            cause = "sampling"
        else:
            cause = "residual"
        base["cause"] = cause
    rows.append(same_mask)
    return rows
