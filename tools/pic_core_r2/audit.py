"""R2 records auditor. Does not import pic_models, pic_core, SAX or JAX."""

from pathlib import Path
import hashlib
import json
import math
import re
import numpy as np
from scipy.io import loadmat
from scipy.signal import find_peaks

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "packages/pic_models/src/pic_models/data"
PROTOCOL = DATA / "preregistration.json"
C = 299792458.0
PORTS = ["in0", "in1", "out0", "out1"]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text())


def demand(condition, why):
    if not condition:
        raise ValueError(why)


def close(x, y, label, atol=1e-12, rtol=1e-10):
    a, b = np.asarray(x), np.asarray(y)
    demand(
        a.shape == b.shape
        and np.isfinite(a).all()
        and np.isfinite(b).all()
        and np.all(np.abs(a - b) <= atol + rtol * np.abs(b)),
        label,
    )


def field(block):
    a = np.array(block["real"])
    b = np.array(block["imag"])
    demand(a.shape == b.shape, "complex axes")
    z = a + 1j * b
    close(block["power"], a * a + b * b, "field-power inconsistency", 1e-14, 1e-13)
    return z


def check_inspection(d):
    demand(
        d["reference"] == "unknown"
        and d["phase"] == "missing"
        and d["chip"] == "unknown",
        "false reference",
    )
    demand(
        d["quantity"] == "instrument_dB"
        and d["axes"] == ["instrument_channel", "wavelength_nm"],
        "observable",
    )
    demand(
        d["file"] == read(DATA / "files.json")["files"]["ebl/open.mat"]
        and d["dataset"] == "rmicanek_MRR01"
        and d["role"] == "DEVELOPMENT_ONLY"
        and d["shape"] == [4, 20000]
        and d["valid_points"] == 80000,
        "sample identity",
    )
    demand(
        d["refusals"]
        == dict(
            complex_field="NO_PHASE",
            deembedded_power="NO_REFERENCE_PLANE",
            chip_test="NO_INDEPENDENT_CHIP",
        ),
        "limits",
    )


def mat(name):
    record = loadmat(DATA / "ebl" / (name + ".mat"), simplify_cells=True)["testResult"]
    return record["header"]["wavelength"], np.array(
        [record["rows"]["channel_" + str(i)] for i in range(1, 5)]
    )


def sources(root):
    d = read(root / "inspection.json")
    check_inspection(d)
    x, y = mat("open")
    close(d["domain_nm"], [min(x), max(x)], "sample range")
    with np.load(root / "observation.npz") as b:
        demand(
            np.array_equal(b["wavelength_nm"], x)
            and np.array_equal(b["transmission_db"], y)
            and np.array_equal(b["valid"], np.isfinite(y)),
            "raw channels",
        )
    other = read(root / "other_sources.json")
    for n, fields in {
        "ime/chip10.mat": ["wavelengths", "power_matrix"],
        "zen/undercouple.mat": ["freq", "tx", "phi"],
        "zen/overcouple.mat": ["freq", "tx", "phi"],
    }.items():
        arrays = loadmat(DATA / n)
        for k in fields:
            v = arrays[k]
            demand(
                other[n][k]
                == dict(
                    shape=list(v.shape), minimum=float(v.min()), maximum=float(v.max())
                ),
                "secondary source",
            )
    return {
        "rows": len(read(DATA / "eligibility.json")["rows"]),
        "shape": list(y.shape),
        "missing": d["refusals"],
    }


def direct(w, coefs, l1, l2, loss):
    # Independently expand at spatial frequency 1/lambda. Use power 10**(dB/10).
    l0, ne, _, ng, _, nd, _ = coefs
    u = 1 / w - 1 / l0
    k = math.pi * (2 * ne / l0 + u * (2 * ng - nd * l0 * l0 * C * u))
    length = np.asarray([l1, l2])
    a = np.sqrt(10 ** (-100 * loss * length / 10)) * np.exp(-1j * length * k)
    h = np.array([[1, 1], [1, -1]]) / math.sqrt(2)
    v = h @ np.diag(a) @ h
    z = np.zeros_like(v)
    return np.block([[z, v.T], [v, z]])


def axis(d):
    ports = ["z", "a", "m"]
    demand(
        d["source"] == ports
        and d["order"] == ["a", "m", "z"]
        and d["sample_key"] == ["z", "a"],
        "port identity",
    )
    x = np.array([[0, 0.13 + 0.2j, 0.31], [0.7j, 0, 0.2], [0.06, 0.04j, 0]])
    close(field(d["input"]), x, "fixture")
    close(
        field(d["permuted"]),
        x[np.ix_([1, 2, 0], [1, 2, 0])],
        "transpose or permutation",
    )
    close(field(d["roundtrip"]), x, "round trip")
    close(field(d["sample"]), x[1, 0], "SAX key direction")


def matrix(rec, kind):
    loss = 0.0 if kind == "lossless" else 2.0
    spec = dict(
        mode="TE",
        width_nm=500,
        height_nm=220,
        unit="nm",
        wl=[1525.0, 1538.0, 1549.37, 1550.0, 1556.0, 1575.0],
        lengths_um=[83.0, 192.3],
        loss_db_cm=loss,
        ports=PORTS,
    )
    demand(
        rec["spec"] == spec
        and rec["ports"] == PORTS
        and rec["axes"] == ["wavelength", "out", "in"],
        "axis or inputs",
    )
    demand(
        rec["state"] == "COMPLETED"
        and rec["scope"] == "IN_DOMAIN"
        and rec["valid"] is True
        and rec["valid_mask"] == [True] * 6,
        "matrix status",
    )
    demand(
        rec["level"] == "COMPOSITION_ONLY"
        and rec["calibration"] == "none"
        and rec["physical_validation"] == "NOT_VALIDATED",
        "evidence level",
    )
    demand(
        rec["backend"] == "filipsson_gunnar"
        and rec["leaf_paths"] == ["upper", "lower"]
        and rec["backend_calls"] == (6 if kind == "mzi" else 1)
        and rec["leaf_calls"] == 2 * rec["backend_calls"],
        "leaf dispatch",
    )
    demand(
        rec["netlist"]["instances"]
        == dict(split="equal", join="equal", upper="guide", lower="guide")
        and rec["netlist"]["ports"]
        == dict(in0="split,l0", in1="split,l1", out0="join,r0", out1="join,r1")
        and rec["netlist"]["connections"]
        == {
            "split,r0": "upper,a",
            "split,r1": "lower,a",
            "upper,b": "join,l0",
            "lower,b": "join,l1",
        },
        "netlist",
    )
    coeff = np.loadtxt(DATA / "pdk/pdk.txt")
    if kind == "probe":
        coeff[1] += 1e-4
    demand(
        rec["coefficients"] == coeff.tolist()
        and rec["id"] == ("PROBE" if kind == "probe" else "SiEPIC_TE"),
        "coefficient selection",
    )
    demand(rec["adapter_sha256"] == sha(DATA.parent / "leaf.py"), "adapter source")
    w = np.array([float(f"{k}e-9") for k in spec["wl"]])
    demand(np.array_equal(rec["grid_m"], w), "unit")
    l0, n, _, g, _, d, _ = coeff
    budget = (
        32
        * math.ulp(1.0)
        * (1 + 2 * math.pi * (n / l0 + g * 2e4 + abs(d) * l0 * l0 * C * 2e8) * 192.3e-6)
    )
    close(rec["field_budget"], budget, "risk", 1e-24)
    demand(0 < rec["field_budget"] < 1e-9, "numerical domain")
    z = field(rec["matrix"])
    ref = np.stack([direct(x, coeff, 83e-6, 192.3e-6, loss) for x in w])
    for left, right in [
        (z.real, ref.real),
        (z.imag, ref.imag),
        (z, ref),
        (rec["matrix"]["power"], abs(ref) ** 2),
    ]:
        close(left, right, "pointwise complex transfer")
    peak = float(np.linalg.svd(z, compute_uv=False).max())
    sym = float(np.max(abs(z - z.swapaxes(-1, -2))))
    unity = float(np.max(abs(z.conj().swapaxes(-1, -2) @ z - np.eye(4))))
    close(
        [rec["peak_singular"], rec["reciprocity"], rec["unity_residual"]],
        [peak, sym, unity],
        "physical summary",
    )
    demand(
        peak <= 1 + 1e-12
        and sym < 1e-12
        and (unity < 1e-12 if loss == 0 else unity > 1e-6),
        "passivity and loss",
    )
    return z, dict(
        elements=z.size,
        max_complex=float(np.max(abs(z - ref))),
        max_power=float(np.max(abs(abs(z) ** 2 - abs(ref) ** 2))),
        peak_singular=peak,
        reciprocity=sym,
        unity_residual=unity,
    )


def gradient(g):
    coeff = np.loadtxt(DATA / "pdk/pdk.txt")
    demand(
        (g["objective"], g["parameter"], g["wavelength_m"], g["length_m"])
        == ("power[out0,in0]", "length2_m", 1549.37e-9, 192.3e-6),
        "gradient identity",
    )

    def power(length):
        return abs(direct(1549.37e-9, coeff, 83e-6, length, 2.0)[2, 0]) ** 2

    length = g["length_m"]
    close(g["value"], power(length), "gradient value")
    demand(abs(g["ad"]) > 1e4 and len(g["checks"]) == 2, "gradient not resolved")
    for row, h in zip(g["checks"], [1e-9, 5e-10], strict=True):
        demand(row["step_m"] == h, "step")
        close(
            [row["plus"], row["minus"]],
            [power(length + h), power(length - h)],
            "gradient endpoints",
        )
        v = (row["plus"] - row["minus"]) / (2 * h)
        e = abs(g["ad"] - v) / abs(g["ad"])
        close([row["central"], row["rel"]], [v, e], "gradient summary")
        demand(e <= 2e-4, "gradient tolerance")
    return g["ad"]


def external(root):
    axis(read(root / "axis.json"))
    stats = {}
    mat = {}
    for k in ["mzi", "probe", "lossless"]:
        d = read(root / (k + ".json"))
        source = root / "perturbed.txt" if k == "probe" else DATA / "pdk/pdk.txt"
        demand(
            d["model_sha256"] == sha(source)
            and np.array_equal(np.loadtxt(source), d["coefficients"]),
            "model provenance",
        )
        mat[k], stats[k] = matrix(d, k)
    shift = float(np.max(abs(mat["mzi"] - mat["probe"])))
    demand(
        shift > 1e-4 and sha(root / "perturbed.txt") != sha(DATA / "pdk/pdk.txt"),
        "leaf intervention",
    )
    return dict(
        matrix=stats,
        probe_change=shift,
        ad=gradient(read(root / "mzi.json")["gradient"]),
    )


def ring(d):
    demand(
        d["dataset"] == "SYNTHETIC_SAME_MODEL"
        and d["level"] == "SELF_CHECK"
        and d["known_at"] == [0.96, 0.98],
        "simulation level",
    )
    phi = np.linspace(-0.2, 0.2, 101)
    close(d["phi_rad"], phi, "phase")
    obs = (0.96**2 + 0.98**2 - 2 * 0.96 * 0.98 * np.cos(phi)) / (
        1 + (0.96 * 0.98) ** 2 - 2 * 0.96 * 0.98 * np.cos(phi)
    )
    close(d["power_observed"], obs, "synthetic observation")
    z0 = (0.98 - 0.96) / (1 - 0.98 * 0.96)
    close(d["coherent_zero"], [z0, 0], "coherent")
    keep = []
    for r, init in zip(d["fits"], [[0.947, 0.986], [0.986, 0.947]], strict=True):
        a, t = r["fitted_at"]
        demand(
            r["initial"] == init
            and r["bounds"] == [0.9, 0.995]
            and r["success"]
            and r["status"] > 0
            and 0.9 <= a <= 0.995
            and 0.9 <= t <= 0.995
            and 0 < r["actual_calls"] <= 500,
            "fit status",
        )
        den = 1 + (a * t) ** 2 - 2 * a * t * np.cos(phi)
        h = (
            t * (1 + a * a)
            - a * (1 + t * t) * np.cos(phi)
            + 1j * a * (1 - t * t) * np.sin(phi)
        ) / den
        close(field(r), h, "branch response")
        close(
            r["residual"],
            np.asarray(r["power"]) - d["power_observed"],
            "branch residual",
        )
        close(r["sse"], np.dot(r["residual"], r["residual"]), "branch objective")
        good = bool(abs(h[50] - z0) <= 1e-8)
        demand(
            r["power_compatible"]
            and np.max(abs(abs(h) ** 2 - obs)) <= 1e-8
            and good == r["coherent_compatible"],
            "compatibility",
        )
        keep.append((a < t, good))
    demand(sorted(keep) == [(False, False), (True, True)], "branch collapse")
    return dict(power_branches=2, known_coherent_branches=1)


def split(r):
    roles = r["roles"]
    target = {
        role: ["MZIa" + str(i) for i in val]
        for role, val in read(PROTOCOL)["groups"].items()
    }
    flat = sum(roles.values(), [])
    demand(len(set(flat)) == len(flat), "group overlap")
    demand(
        not set(roles["holdout"]).intersection(read(PROTOCOL)["opened"]),
        "development reuse",
    )
    demand(
        roles == target and set(flat) == set(r["geometry"]) == set(r["predictions"]),
        "group manifest",
    )
    demand(
        r["holdout_responses_read"] == 0
        and r["protocol_sha256"] == sha(PROTOCOL)
        and r["dataset"] == "openEBL_MZIa"
        and r["unit"] == "GHz",
        "prediction provenance",
    )


def geometry(records):
    # Independently locate the two SNAME entries per cell and their waveguide metadata.
    gds = (DATA / "ebl/layout.gds").read_bytes()
    blocks = {}
    for blob in gds.split(b"\x00\x04\x07\x00"):
        m = re.search(rb"\x06\x06((?:Waveguide|MZIa)[\x24\d]*)\x00?", blob)
        if m:
            blocks[m[1].decode()] = blob
    for key, item in records.items():
        label = "opt_in_TE_1550_device_AnandaMajid_" + key
        b = blocks[key]
        demand(
            label.encode() in b
            and item["label"] == label
            and b.count(b"ebeam_y_1550") == 2,
            "layout label",
        )
        refs = re.findall(rb"\x12\x06(Waveguide\$\d+)", b)
        arms = {
            s.decode(): float(
                re.search(
                    rb"Spice_param:wg_length=(\S+) wg_width=5e-07", blocks[s.decode()]
                )[1]
            )
            for s in refs
        }
        demand(len(arms) == 2 and arms == item["arms_m"], "arm map")
        close(
            item["delta_m"],
            max(arms.values()) - min(arms.values()),
            "geometry length",
            1e-18,
        )


def extract(root, item, ref):
    key = item["id"]
    x, y = mat(key)
    demand(np.array_equal(x, ref[0]) and np.all(np.isfinite(y)), "measured grid")
    signal = y[1] - ref[1][1]
    # Same pre-registered discrete filter and tie rule, no calls into model code.
    filtered = np.correlate(signal, np.full(41, 1 / 41), "valid")
    sel = (x >= 1522) & (x <= 1578)
    s = filtered[sel[20:-20]]
    dips = find_peaks(-s, distance=125, prominence=6.0)[0]
    with np.load(root / (key + ".npz")) as arrays:
        for column, v in [
            ("wavelength_nm", x[sel]),
            ("instrument_db", y[1, sel]),
            ("relative_db", signal[sel]),
            ("smooth_db", s),
            ("valid", np.isfinite(s)),
            ("dip_index", dips),
        ]:
            demand(
                np.array_equal(arrays[column], v)
                if column != "smooth_db"
                else np.allclose(arrays[column], v, atol=1e-12, rtol=1e-12),
                "trace " + column,
            )
    wave = x[sel][dips]
    spacings = C * np.diff(wave) / (wave[1:] * wave[:-1])
    close(item["dips_nm"], wave, "minima")
    close(item["intervals_GHz"], spacings, "intervals")
    reason = None
    if y[1, sel].max() < -45:
        reason = "LOW_SIGNAL"
    elif len(dips) < 3:
        reason = "TOO_FEW_DIPS"
    elif max(spacings) / min(spacings) > 1.35:
        reason = "IRREGULAR"
    demand(item["accepted"] == (reason is None) and item["reason"] == reason, "support")
    if reason:
        demand(item["target_GHz"] is None and "error_GHz" not in item, "rejected data")
        return None
    obs = C * (1 / wave[0] - 1 / wave[-1]) / (len(wave) - 1)
    close(item["target_GHz"], obs, "FSR")
    # Subtract the already verified archived target to avoid cancellation of summary errors.
    return item["target_GHz"]


def metrics(scores, diffs):
    demand(
        scores["independent_chips"] == 0
        and scores["physical_threshold"] == "UNDETERMINED"
        and scores["level"]
        == ("MEASURED_MZI_FSR_PILOT" if diffs else "NO_ACCEPTED_GROUPS"),
        "measurement level",
    )
    demand(
        scores["attempted"] == len(scores["rows"]) and scores["accepted"] == len(diffs),
        "denominators",
    )
    if not diffs:
        demand(not scores["metrics"], "empty")
        return {}
    m = scores["metrics"]
    res = {}
    for i, k in enumerate(("A0", "B0")):
        v = [abs(a[i]) for a in diffs]
        e = [100 * abs(a[i] / a[2]) for a in diffs]
        mae = math.fsum(v) / len(v)
        mape = math.fsum(e) / len(e)
        close(m[k]["mae_GHz"], mae, "MAE")
        close(m[k]["mape_pct"], mape, "MAPE")
        res[k] = mape
    close(m["B0_minus_A0_pp"], res["B0"] - res["A0"], "paired difference")
    return res


def study(p):
    r = read(p / "predictions.json")
    scores = read(p / "score.json")
    demand(
        scores["predictions_sha256"] == sha(p / "predictions.json"),
        "prediction binding",
    )
    split(r)
    geometry(r["geometry"])
    ref = mat("MZIcalib")
    before = read(p / "calibration.json")
    roles = r["roles"]
    demand(
        [b["id"] for b in before] == roles["development"] + roles["calibration"]
        and [b["id"] for b in scores["rows"]] == roles["holdout"],
        "exact group order",
    )
    q = []
    ids = []
    for row in before:
        key = row["id"]
        demand(key in roles[row["role"]], "group role")
        v = extract(p, row, ref)
        if v is not None:
            obs = C * 1e-9 / v / r["geometry"][key]["delta_m"]
            close(row["q"], obs, "group ng")
            if row["role"] == "calibration":
                q.append(obs)
                ids.append(key)
    fit = r["fit"]
    demand(
        len(ids) >= 2
        and fit["ids"] == ids
        and fit["bounds"] == [3, 6]
        and fit["state"] == "FIT_COMPLETE"
        and fit["parameter"] == "effective_ng"
        and fit["identified"] == "CONDITIONAL_ON_LAYOUT"
        and fit["optimizer"] == "EXACT_BOUNDED_MEAN"
        and fit["solves"] == fit["objective_evaluations"] == 1,
        "fit contract",
    )
    ng = float(np.clip(math.fsum(q) / len(q), 3, 6))
    close(fit["value"], ng, "bounded solution")
    close(fit["q"], q, "fit targets")
    close(fit["residual_q"], np.array(q) - ng, "fit residuals")
    close(fit["sse"], sum((v - ng) ** 2 for v in q), "fit loss")
    close(
        fit["leave_one_out"],
        [np.clip((sum(q) - v) / (len(q) - 1), 3, 6) for v in q],
        "jackknife",
    )
    demand(
        fit["at_bound"] == (ng in (3.0, 6.0))
        and fit["sensitivity_dng_dq"] == (1 / len(q) if 3 < ng < 6 else None),
        "sensitivity",
    )
    nominal = np.loadtxt(DATA / "pdk/pdk.txt")[3]
    close(r["nominal_ng"], nominal, "public nominal")
    for k, n in [("A0", nominal), ("B0", ng)]:
        close(r["rate_s_per_m"][k], n / C, "phase slope", 1e-20)
        for name, d in r["geometry"].items():
            close(
                r["predictions"][name][k],
                C * 1e-9 / (n * d["delta_m"]),
                "blind prediction",
            )
    diffs = []
    for row in scores["rows"]:
        target = extract(p, row, ref)
        if target is None:
            continue
        pair = []
        for k in ("A0", "B0"):
            err = r["predictions"][row["id"]][k] - target
            close(row["error_GHz"][k], err, "FSR residual")
            close(row["ape_pct"][k], abs(err) * 100 / target, "relative residual")
            pair.append(err)
        diffs.append(pair + [target])
    result = metrics(scores, diffs)
    return dict(
        calibration=len(q),
        effective_ng=ng,
        holdout=len(diffs),
        attempted=len(scores["rows"]),
        mape_pct=result,
        level=scores["level"],
        threshold="UNDETERMINED",
        independent_chips=0,
    )
