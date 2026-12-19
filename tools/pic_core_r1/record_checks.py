"""R1.1 semantic gates. Manifest verification is separate from these checks."""

import cmath
import csv
import hashlib
import json
import math
import sys

import numpy as np
from frozen import ROOT, require

sys.path.insert(0, str(ROOT / "packages/pic_core/tests"))
import regression  # noqa: E402


def read(path):
    return json.loads(path.read_text())


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def close(actual, expected, atol, what):
    require(math.isfinite(actual) and abs(actual - expected) <= atol, what)


def digest(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    ).hexdigest()


def comparisons(trace):
    """Check point tolerances strictly; allow bounded rounding in derived summaries."""
    maxima = dict(real=0.0, imag=0.0, complex=0.0, power=0.0)
    roundoff = dict.fromkeys(maxima, 0.0)
    scaled = scaled_roundoff = 0.0
    eps = math.ulp(1.0)
    fields = trace["fields"]
    require(len(fields) == trace["measurements"] > 0, "V1 字段数量")
    width = len(trace["calls"][0]["ports"])
    require(len(fields) == trace["work"]["evaluations"] * width, "V1 端口数量")
    for idx, (port, x, y, a, b) in enumerate(fields):
        require(port == idx % width, "V1 端口次序")
        actual, ref = complex(x, y), complex(a, b)
        require(cmath.isfinite(actual) and cmath.isfinite(ref), "V1 非有限复场")
        for key, left, right in [
            ("real", x, a),
            ("imag", y, b),
            ("complex", actual, ref),
            ("power", abs(actual) ** 2, abs(ref) ** 2),
        ]:
            delta = abs(left - right)
            maxima[key] = max(maxima[key], delta)
            denominator = 1e-12 + 1e-10 * abs(right)
            ratio = delta / denominator
            # This is the physical acceptance test. Its threshold is unchanged.
            require(0 <= ratio <= 1, f"V1 {key} 超过逐点混合容差")
            scaled = max(scaled, ratio)
            # Summaries of |z|^2 differences suffer cancellation: use the
            # underlying power scale, not the ulp of the tiny final difference.
            if key == "power":
                delta_roundoff = 8 * eps * (abs(left) + abs(right))
                ref_roundoff = 8 * eps * abs(right)
            elif key == "complex":
                delta_roundoff = 8 * eps * delta
                ref_roundoff = 8 * eps * abs(right)
            else:
                delta_roundoff = ref_roundoff = 0.0
            roundoff[key] = max(roundoff[key], delta_roundoff)
            denominator_roundoff = 1e-10 * ref_roundoff
            require(denominator > denominator_roundoff, "V1 摘要舍入预算")
            ratio_roundoff = (
                (delta_roundoff + ratio * denominator_roundoff)
                / (denominator - denominator_roundoff)
                + 8 * eps * ratio
            )
            scaled_roundoff = max(scaled_roundoff, ratio_roundoff)
    saved = trace["max_abs"]
    require(set(saved) == set(maxima), "V1 最大绝对差字段")
    for key, value in maxima.items():
        require(
            math.isfinite(saved[key])
            and saved[key] >= 0
            and abs(saved[key] - value) <= roundoff[key],
            "V1 最大绝对差与逐点场不一致: " + key,
        )
    saved_scaled = trace["max_scaled_error"]
    require(
        math.isfinite(saved_scaled)
        and 0 <= saved_scaled <= 1
        and abs(saved_scaled - scaled) <= scaled_roundoff,
        "V1 最大归一化误差不符或超限",
    )
    return scaled


def result(r, expected):
    """All accepted stored results carry both complex and power, in named order."""
    from pic_core.accuracy import ring_budget

    p = r["provenance"]
    checks = r["numerical_checks"]
    require(
        r["execution"] == "COMPLETED"
        and r["model_scope"] == "IN_DOMAIN"
        and not r["diagnostics"]
        and checks["finite"] == "PASS"
        and r["physical_validation"] == "NOT_VALIDATED",
        "V3 正常状态",
    )
    require(
        p["versions"]["pic-core"] == "1.0.1"
        and p["model"] == expected
        and p["level"] == "ANALYTIC"
        and p["calibration"] == "none"
        and p["parameter_source"] == "DECLARED"
        and p["jax_x64"] is True
        and p["platform"] == "cpu"
        and p["dtype"] == "float64/complex128",
        "V3 来源",
    )
    norm = p["normalized"]
    require(
        p["input_sha256"] == digest(norm)
        and p["model_sha256"] == digest(norm["model"])
        and norm["model"]["name"] == expected
        and p["version"] == norm["model"]["version"] == "1.0.0",
        "V3 输入或规格摘要",
    )
    if expected in ("ring", "ring_phase"):
        b = checks["field_accuracy"]
        require(b == ring_budget(norm) and b["status"] == "PASS", "V3 使用规则")
    full = expected == "sax_mzi"
    outgoing = ["in0", "in1", "out0", "out1"] if full else ["through"]
    incident = outgoing if full else ["in"]
    require(
        norm["axes"]
        == dict(
            order=["sample", "outgoing", "incident"],
            outgoing=outgoing,
            incident=incident,
        )
        and norm["model"]["outputs"] == outgoing
        and norm["observables"] == ["complex", "power"],
        "V3 命名轴",
    )
    require(
        norm["ports"]
        == [
            dict(name=k, mode="TE0", reference_plane="component boundary")
            for k in (outgoing if full else incident + outgoing)
        ],
        "V3 端口参考面",
    )
    wl = expected != "ring_phase"
    sweep = norm["sweep"]
    require(
        (sweep["kind"], sweep["unit"])
        == (("wavelength", "m") if wl else ("phase", "rad")),
        "V3 采样单位",
    )
    count = len(sweep["values"])
    cost = r["cost"]
    require(
        count > 0
        and all(math.isfinite(x) for x in sweep["values"])
        and cost["api_calls"] == cost["backend_evaluations"] == 1
        and cost["samples"] == count
        and cost["wavelength_samples"] == (count if wl else 0),
        "V3 网格与费用",
    )
    q = r["quantities"]
    c, power = q["complex"], q["power"]
    require(
        set(q) == {"complex", "power"}
        and c["valid"] is True
        and power["valid"] is True
        and c["unit"] == "normalized_field"
        and power["unit"] == "normalized_power",
        "V3 输出有效性或单位",
    )
    arrays = [np.asarray(x) for x in (c["real"], c["imag"], power["values"])]
    for a in arrays:
        require(
            a.shape == (count, len(outgoing), len(incident))
            and a.dtype.kind in "fiu"
            and np.isfinite(a).all(),
            "V3 形状或非有限值",
        )
    z = arrays[0] + 1j * arrays[1]
    require(
        (arrays[2] >= 0).all() and np.max(np.abs(arrays[2] - np.abs(z) ** 2)) <= 1e-14,
        "V3 功率与复场模平方不符",
    )
    return norm, z, arrays[2]


def ring_table(root, summary):
    norm, z, power = result(read(root / "ring.json"), "ring")
    guide, field, trans = result(read(root / "arm.json"), "arm")
    pars = norm["parameters"].copy()
    t = pars.pop("t")
    require(
        guide["parameters"] == pars
        and norm["sweep"] == guide["sweep"]
        and len(z) == 101,
        "V3 环与臂的输入",
    )
    length = pars["length_m"]
    amp = math.exp(-pars["alpha_power_per_m"] * length / 2)
    phase = (
        2
        * np.pi
        * length
        * (
            pars["ng0"] / np.array(norm["sweep"]["values"])
            + (pars["n0"] - pars["ng0"]) / pars["lambda0_m"]
        )
    )
    g = amp * (np.cos(phase) - 1j * np.sin(phase))
    ref = (t - g) / (1 - t * g)
    require(
        np.max(abs(field[:, 0, 0] - g)) <= 1e-10
        and np.max(abs(trans - amp**2)) <= 1e-10,
        "V3 臂参考",
    )
    max_power = 0.0
    for i, (row, v, truth) in enumerate(
        zip(rows(root / "ring.csv"), z[:, 0, 0], ref, strict=True)
    ):
        require(
            float(row["wavelength_nm"]) == (15450 + i) / 10
            and norm["sweep"]["values"][i] == float(str((15450 + i) / 10) + "e-9"),
            "V3 环坐标",
        )
        for key, expected in dict(
            real=v.real,
            imag=v.imag,
            power=power[i, 0, 0],
            ref_real=truth.real,
            ref_imag=truth.imag,
            ref_power=abs(truth) ** 2,
            abs_error=abs(v - truth),
        ).items():
            close(float(row[key]), expected, 1e-14, "V3 环 CSV " + key)
        max_power = max(max_power, abs(power[i, 0, 0] - abs(truth) ** 2))
    require(max_power <= 1e-10, "V3 环功率参考误差")
    close(summary["max_power"], max_power, 1e-14, "V3 功率摘要")


def mzi_power(p, wl):
    """Independent analytic single-port reference, without SAX or JAX."""
    beta = 2 * math.pi * (p["ng0"] / wl + (p["n0"] - p["ng0"]) / p["lambda0_m"])

    def arm(i):
        return cmath.exp(complex(-p[f"alpha{i}_per_m"] / 2, -beta) * p[f"length{i}_m"])

    g2 = arm(2)
    e = (arm(1) + g2) / 2
    return abs(e) ** 2, [
        (e.conjugate() * g2 * s).real
        for s in (
            complex(-p["alpha2_per_m"] / 2, -beta) * 1e-7,
            -p["length2_m"] / 2 * 1e4,
        )
    ]


def gradient(root, g):
    require(g == read(root / "gradient.json"), "V2 重复记录")
    require(
        g["backend"] == "sax.filipsson_gunnar"
        and g["objective"] == "power[out0,in0]"
        and g["lambda_m"] == 1.55e-6,
        "V2 目标、后端或工作波长不符",
    )
    norm, _, power = result(read(root / "mzi.json"), "sax_mzi")
    wl = g["lambda_m"]
    i = norm["sweep"]["values"].index(wl)
    a = norm["axes"]
    value = power[i, a["outgoing"].index("out0"), a["incident"].index("in0")]
    close(g["value"], value, 1e-10, "V2 工作点与命名端口功率不符")
    params = norm["parameters"]
    baseline, grad = mzi_power(params, wl)
    close(g["value"], baseline, 1e-10, "V2 工作点解析对照")
    scales = {"length2_m": 1e-7, "alpha2_per_m": 1e4}
    expected = {(k, h) for k in scales for h in (1e-3, 1e-4)}
    require(
        len(g["gradient"]) == 2 and len(g["checks"]) == len(expected) == 4, "V2 数量"
    )
    for row, csvrow in zip(g["checks"], rows(root / "gradient.csv"), strict=True):
        k, h = row["parameter"], row["step"]
        require(
            (k, h) in expected and row["scale"] == scales[k],
            "V2 参数、尺度或步长不匹配",
        )
        expected.remove((k, h))
        j = list(scales).index(k)
        ad = row["autodiff"]
        require(
            ad == g["gradient"][j] and abs(ad) > 1e-4, "V2 顶层梯度与分项 AD 不一致"
        )
        close(ad, grad[j], 1e-10, "V2 导数解析对照")
        for sign, key in [(1, "plus"), (-1, "minus")]:
            varied = {**params, k: params[k] + sign * h * scales[k]}
            close(row[key], mzi_power(varied, wl)[0], 1e-10, "V2 差分端点 " + key)
        central = (row["plus"] - row["minus"]) / (2 * h)
        error = abs(ad - central)
        require(
            central != 0 and error <= 1e-6 + 1e-4 * abs(central), "V2 AD 与中央差分"
        )
        require(
            row["central"] == central
            and row["abs_error"] == error
            and row["relative_error"] == error / abs(central),
            "V2 差分与误差列",
        )
        require(
            set(csvrow) == set(row)
            and all(
                (csvrow[c] if c == "parameter" else float(csvrow[c])) == v
                for c, v in row.items()
            ),
            "V2 CSV 与 JSON 不一致",
        )
    c = g["cost"]
    require(
        not expected
        and c["gradient_requests"] == 1
        and c["backend_evaluations"]
        == c["wavelength_samples"]
        == 1 + 2 * len(g["checks"]),
        "V2 求值数",
    )


def rejections(root, summary):
    from pic_core.accuracy import ring_budget

    # These oracles are independent of the producer's status strings.
    malformed = (
        "unit unsupported_unit kind dimension nan infinite undefined_port "
        "unknown_parameter conflicting_coupling mode unknown_model "
        "unsupported_observable extra_context unsupported_version"
    ).split()
    expected = {n: ("INPUT_ERROR", "NOT_CHECKED") for n in malformed}
    for n in ("outside", "singular", "gain", "K>1", "decimal_below"):
        expected[n] = ("INPUT_ERROR", "OUT_OF_DOMAIN")
    expected["injected_backend"] = ("BACKEND_ERROR", "IN_DOMAIN")
    risks = {
        "long_lossless_near_t1",
        "long_critical_near_t1",
        "phase_of_rounded_long_wavelength",
        "edge_reject",
        "mixed_sweep",
        "power_only",
    }
    require(risks == regression.RISK, "risk case coverage")
    for n in risks:
        expected[n] = ("NUMERICAL_RISK", "IN_DOMAIN")
    bad = read(root / "rejections.json")
    require(
        len(bad) == len(expected) == summary["rejected"]
        and {x["case"] for x in bad} == set(expected),
        "V4 逐例覆盖",
    )
    target = read(root / "targeted.json")
    for entry in bad:
        name = entry["case"]
        execution, scope = expected[name]
        require(
            (entry["execution"], entry["scope"]) == (execution, scope),
            f"V4 {name} 应为 {execution}/{scope}",
        )
        r = entry["result"]
        regression.rejected(r, execution, scope)
        require(
            r["diagnostics"][0] == entry["reason"] and entry["reason"],
            "V4 诊断 " + name,
        )
        if name == "outside":
            require(r == read(root / "outside.json"), name)
        if name == "decimal_below":
            require(r == target["contexts"][1]["readings"][-1]["result"], name)
        if name in risks:
            require(r == target["precision"][name]["result"], name)
            b = r["numerical_checks"]["field_accuracy"]
            require(
                b == ring_budget(r["provenance"]["normalized"])
                and b["status"] == "REJECT",
                "V4 风险预检 " + name,
            )
    require(regression.check(root) == summary["targeted"], "V4 定向结果")
    for ctx in target["contexts"]:
        for item in ctx["readings"][:-1]:
            result(item["result"], "ring")
    for name, item in target["precision"].items():
        if name not in risks:
            result(item["result"], item["request"]["model"])
    cli = read(root / "risk.json")
    require(
        cli["numerical_checks"]
        == target["precision"]["long_lossless_near_t1"]["result"]["numerical_checks"],
        "V4 CLI 预算",
    )
    for filename, model in (
        ("ring", "ring"),
        ("arm", "arm"),
        ("mzi", "sax_mzi"),
        ("lossless", "sax_mzi"),
    ):
        result(read(root / (filename + ".json")), model)
