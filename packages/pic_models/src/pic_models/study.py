"""OpenEBL public pilot. Only score() opens held device responses."""

import time
import numpy as np
from scipy.signal import find_peaks
from .source import PR, DATA, INDEX, checked, digest, layout, require, save, trace

C = 299792458.0


def spacing(group, ref, out):
    x, raw = trace(group)
    y = raw[PR["channel"] - 1]
    require(np.array_equal(x, ref[0]), "unaligned reference")
    signal = y - ref[1][PR["channel"] - 1]
    n = PR["box_points"]
    smooth = np.convolve(signal, np.ones(n) / n, mode="same")
    mask = (x >= PR["band_nm"][0]) & (x <= PR["band_nm"][1])
    index = find_peaks(
        -smooth[mask], distance=PR["distance_points"], prominence=PR["prominence_db"]
    )[0]
    ix = np.flatnonzero(mask)[index]
    intervals = -np.diff(C / x[ix])
    reason = None
    if max(y[mask]) < PR["min_peak_db"]:
        reason = "LOW_SIGNAL"
    elif len(ix) < PR["min_dips"]:
        reason = "TOO_FEW_DIPS"
    elif intervals.max() / intervals.min() > PR["max_spacing_ratio"]:
        reason = "IRREGULAR"
    np.savez_compressed(
        out / (group + ".npz"),
        wavelength_nm=x[mask],
        instrument_db=y[mask],
        relative_db=signal[mask],
        smooth_db=smooth[mask],
        valid=np.isfinite(signal[mask]),
        dip_index=index,
    )
    return dict(
        id=group,
        accepted=not reason,
        reason=reason,
        dips_nm=x[ix].tolist(),
        intervals_GHz=intervals.tolist(),
        target_GHz=float(intervals.mean()) if not reason else None,
    )


def groups():
    gds = layout()
    mapped = {role: ["MZIa" + str(n) for n in ns] for role, ns in PR["groups"].items()}
    all_ids = sum(mapped.values(), [])
    require(
        len(all_ids) == len(set(all_ids)) == len(gds) and set(gds) == set(all_ids),
        "overlapping group",
    )
    require(
        not set(PR["opened"]).intersection(mapped["calibration"] + mapped["holdout"]),
        "seen",
    )
    for name in all_ids:
        file = INDEX["ebl/" + name + ".mat"]
        require("/AnandaMajid_" + name + "/" in file["url"], "group path")
    return mapped, gds


def calibrate(out):
    import pic_core.physics as r1
    import jax
    import jax.numpy as jnp

    start = time.perf_counter()
    mapping, gds = groups()
    ref = trace(PR["reference"])
    observed = []
    for role in ("development", "calibration"):
        for name in mapping[role]:
            item = spacing(name, ref, out)
            item["role"] = role
            if item["accepted"]:
                item["q"] = C / (gds[name]["delta_m"] * 1e9 * item["target_GHz"])
            observed.append(item)
    save(out / "calibration.json", observed)
    train = [r for r in observed if r["role"] == "calibration" and r["accepted"]]
    require(len(train) >= 2, "INSUFFICIENT_CALIBRATION")
    q = np.array([r["q"] for r in train])
    lo, hi = PR["bounds"]
    fit_start = time.perf_counter()
    ng = float(np.clip(q.mean(), lo, hi))
    residual = q - ng
    fit = dict(
        parameter="effective_ng",
        bounds=[lo, hi],
        value=ng,
        ids=[r["id"] for r in train],
        q=q.tolist(),
        residual_q=residual.tolist(),
        sse=float(residual @ residual),
        optimizer="EXACT_BOUNDED_MEAN",
        solves=1,
        seconds=time.perf_counter() - fit_start,
        objective_evaluations=1,
        initial=None,
        seed=None,
        at_bound=ng in (lo, hi),
        sensitivity_dng_dq=1 / len(q) if lo < ng < hi else None,
        leave_one_out=[
            float(np.clip(np.delete(q, i).mean(), lo, hi)) for i in range(len(q))
        ],
        identified="CONDITIONAL_ON_LAYOUT",
        not_identified=[
            "loss",
            "absolute_neff",
            "phase",
            "fabricated_delta_L",
            "splitter_delay",
        ],
        equivalence="ng * delta_L invariant under (k ng, delta_L / k)",
        state="FIT_COMPLETE",
    )
    l0, ne, _, nominal, _, _, _ = np.loadtxt(checked("pdk/pdk.txt"))
    rates = {}
    for method, value in [("A0", nominal), ("B0", ng)]:
        # The R1 linear n(lambda) law makes beta affine in frequency.
        slope = jax.grad(lambda nu: r1.beta(C / nu, l0, ne, value) / (2 * jnp.pi))(
            C / l0
        )
        rates[method] = float(slope)
        require(abs(rates[method] * C - value) < 1e-12, "R1 group slope")
    preds = {
        n: {k: 1e-9 / (gds[n]["delta_m"] * v) for k, v in rates.items()} for n in gds
    }
    result = dict(
        dataset="openEBL_MZIa",
        unit="GHz",
        protocol_sha256=digest(DATA / "preregistration.json"),
        roles=mapping,
        geometry=gds,
        fit=fit,
        rate_s_per_m=rates,
        nominal_ng=float(nominal),
        predictions=preds,
        holdout_responses_read=0,
        r1_beta_derivatives=2,
        seconds=time.perf_counter() - start,
    )
    save(out / "predictions.json", result)
    return result, ref


def score(out, pred, ref):
    start = time.perf_counter()
    h = digest(out / "predictions.json")
    test = []
    for name in pred["roles"]["holdout"]:
        item = spacing(name, ref, out)
        if item["accepted"]:
            item["error_GHz"] = {
                k: v - item["target_GHz"] for k, v in pred["predictions"][name].items()
            }
            item["ape_pct"] = {
                k: 100 * abs(v / item["target_GHz"])
                for k, v in item["error_GHz"].items()
            }
        test.append(item)
    accept = [r for r in test if r["accepted"]]
    metrics = {}
    if accept:
        for k in ["A0", "B0"]:
            metrics[k] = dict(
                mae_GHz=float(np.mean([abs(r["error_GHz"][k]) for r in accept])),
                mape_pct=float(np.mean([r["ape_pct"][k] for r in accept])),
            )
        metrics["B0_minus_A0_pp"] = (
            metrics["B0"]["mape_pct"] - metrics["A0"]["mape_pct"]
        )
    result = dict(
        predictions_sha256=h,
        rows=test,
        attempted=len(test),
        accepted=len(accept),
        metrics=metrics,
        level="MEASURED_MZI_FSR_PILOT" if accept else "NO_ACCEPTED_GROUPS",
        independent_chips=0,
        physical_threshold="UNDETERMINED",
        seconds=time.perf_counter() - start,
    )
    save(out / "score.json", result)
    return result
