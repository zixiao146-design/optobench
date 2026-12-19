"""独立于题库的数值验收。用已安装 wheel，从源码目录以外运行。"""

import argparse
import csv
from copy import deepcopy
from importlib.util import find_spec
import json
import math
from pathlib import Path
import sys
import time
import traceback
from unittest.mock import patch

import pic_core as pc
from pic_core import physics, samples
import jax
import jax.numpy as jnp
import numpy as np

BASIC = 1e-10


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def save(name, data):
    (OUT / name).write_text(
        json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    )


def table(name, rows):
    with (OUT / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def compare(actual, expected, tol=BASIC):
    err = float(np.max(np.abs(np.asarray(actual) - np.asarray(expected))))
    require(err <= tol, (err, tol))
    return err


def quantities(result):
    require(result.execution == "COMPLETED", result.diagnostics)
    require(result.physical_validation == "NOT_VALIDATED", "unwarranted evidence")
    require(result.numerical_checks["finite"] == "PASS", "finite")
    c = result.quantities["complex"]
    z = np.array(c["real"]) + 1j * np.array(c["imag"])
    power = np.array(result.quantities["power"]["values"])
    require(power.shape == z.shape, "power shape")
    compare(np.abs(z) ** 2, power, 1e-14)
    return z


def measure(doc):
    return quantities(pc.from_document(doc))


def encode(z):
    a = np.asarray(z)
    return {"real": a.real.tolist(), "imag": a.imag.tolist()}


def G1():
    require(
        sys.flags.isolated and find_spec("optobench") is None,
        "need an isolated native venv",
    )
    pkg = Path(pc.__file__).resolve()
    require(
        pkg.is_relative_to(Path(sys.prefix)) and "site-packages" in pkg.parts,
        "wheel install",
    )
    require(jax.config.x64_enabled and jax.default_backend() == "cpu", "CPU x64")
    for name in ("ring", "mzi", "outside"):
        require(
            getattr(samples, name.upper())
            == json.loads((INPUT / (name + ".json")).read_text()),
            name,
        )
    r = pc.from_document(samples.RING)
    require(quantities(r).shape == (101, 1, 1), "ring shape")
    require(
        r.cost["api_calls"] == r.cost["backend_evaluations"] == 1
        and r.cost["samples"] == r.cost["wavelength_samples"] == 101,
        "cost",
    )
    require(
        r.provenance["normalized"]["axes"]["outgoing"] == ["through"], "transmission"
    )
    save("ring.json", r.to_dict())
    return dict(
        wheel_import=True,
        isolated=True,
        optobench=False,
        python=sys.version.split()[0],
        versions=r.provenance["versions"],
        cpu=jax.default_backend(),
        x64=jax.config.x64_enabled,
        through_points=101,
    )


def G3():
    base = deepcopy(samples.RING)
    result = pc.from_document(base)
    z = quantities(result)[:, 0, 0]
    require(
        result.cost["jit_executable_reused"]
        and result.cost["execute_seconds"] is not None,
        "jit hit",
    )
    p = base["parameters"]
    w = np.array(result.provenance["normalized"]["sweep"]["values"])
    length = p["length_m"]
    alpha = p["alpha_power_per_m"]
    l0, n, ng = p["lambda0_m"], p["n0"], p["ng0"]
    # Independent wavenumber form. No call to the kernel to compute this reference.
    phi = 2 * np.pi * length * (ng / w + (n - ng) / l0)
    a = math.exp(-alpha * length / 2)
    t = math.sqrt(1 - p["K"])
    propagator = a * (np.cos(phi) - 1j * np.sin(phi))
    ref = (t - propagator) / (1 - t * propagator)
    e_ref = compare(z, ref)
    phase = pc.simulate(
        "ring_phase",
        dict(a=a, t=t),
        pc.SweepSpec("phase", "rad", phi.tolist()),
        ["through"],
        ["complex", "power"],
    )
    e_phase = compare(z, quantities(phase)[:, 0, 0])
    power_error = compare(np.abs(z) ** 2, np.abs(ref) ** 2)
    table(
        "ring.csv",
        [
            dict(
                wavelength_nm=nm,
                real=v.real,
                imag=v.imag,
                power=abs(v) ** 2,
                ref_real=r.real,
                ref_imag=r.imag,
                ref_power=abs(r) ** 2,
                abs_error=abs(v - r),
            )
            for nm, v, r in zip(base["sweep"]["values"], z, ref, strict=True)
        ],
    )
    err = {}
    for unit, values in [
        ("m", w.tolist()),
        ("um", [i / 10000 for i in range(15450, 15551)]),
    ]:
        doc = dict(base, sweep=dict(kind="wavelength", unit=unit, values=values))
        r = pc.from_document(doc)
        err[unit] = compare(z, quantities(r)[:, 0, 0])
        require(
            r.provenance["input_sha256"] == result.provenance["input_sha256"],
            "SI identity",
        )
    params = dict(p)
    del params["K"]
    explicit = compare(measure(dict(base, parameters=dict(params, t=t)))[:, 0, 0], z)
    g = pc.from_document(dict(base, parameters=params, model="arm"))
    amp = quantities(g)[:, 0, 0]
    save("arm.json", g.to_dict())
    loss = compare(amp, propagator)
    power = compare(abs(amp) ** 2, math.exp(-alpha * length))
    changed = measure(dict(base, parameters=dict(p, ng0=4.0)))[:, 0, 0]
    dispersion = float(np.max(abs(changed - z)))
    require(dispersion > 1e-6, "ng is ineffective")
    h = 1e-11

    def derivative(f):
        return float((f(l0 + h, l0, n, ng) - f(l0 - h, l0, n, ng)) / (2 * h))

    ng_calc = n - l0 * derivative(physics.neff)
    b_slope = derivative(physics.beta)
    target = -2 * math.pi * ng / l0**2
    require(
        math.isclose(ng_calc, ng, rel_tol=1e-8)
        and math.isclose(b_slope, target, rel_tol=1e-8),
        "slope",
    )
    unitary = measure(dict(base, parameters=dict(p, alpha_power_per_m=0.0)))
    unit_err = compare(abs(unitary) ** 2, 1)
    critical = dict(
        base,
        parameters=dict(params, t=0.9, alpha_power_per_m=-2 * math.log(0.9) / length),
        sweep=dict(kind="wavelength", unit="nm", values=[1550.0]),
    )
    zero = compare(measure(critical), 0)
    return dict(
        n=len(w),
        max_reference=e_ref,
        max_power=power_error,
        max_phase=e_phase,
        unit_errors=err,
        K_to_t=explicit,
        arm_error=loss,
        power_loss_error=power,
        ng_calc=ng_calc,
        beta_slope=b_slope,
        beta_slope_expected=target,
        slope_rel=abs(b_slope / target - 1),
        step_m=h,
        ng_effect=dispersion,
        lossless_power_error=unit_err,
        critical_abs=zero,
        critical_order=96,
        repeated_shape_cost=result.cost,
    )


def G4():
    from pic_core import circuit
    import sax

    # Asymmetric format fixture. A reciprocal optical circuit would hide a transpose.
    entries = {("a", "b"): 1 + 2j, ("b", "a"): 3 - 4j}
    expected = np.array([[0, 3 - 4j], [1 + 2j, 0]])
    matrix = circuit.to_matrix(entries, ("a", "b"))
    compare(matrix, expected, 0)
    dense, pm = sax.sdense(entries)
    require(pm == {"a": 0, "b": 1}, "fixture order")
    compare(dense, expected, 0)
    back = circuit.to_sdict(matrix, ("a", "b"))
    require(all(complex(back[k]) == v for k, v in entries.items()), "reverse map")
    save(
        "format.json",
        dict(
            not_a_device=True,
            axes=["outgoing", "incident"],
            order=["a", "b"],
            matrix=encode(matrix),
            sdict_order=["incident", "outgoing"],
        ),
    )
    report = {}
    points = []
    for kind in ("lossy", "lossless"):
        spec = deepcopy(samples.MZI)
        p = spec["parameters"]
        if kind == "lossless":
            p.update(alpha1_per_m=0.0, alpha2_per_m=0.0)
        r = pc.from_document(spec)
        s = quantities(r)
        require(s.shape == (5, 4, 4), "full S")
        prov = r.provenance["normalized"]
        require(
            prov["axes"]["incident"] == prov["axes"]["outgoing"] == list(circuit.PORTS),
            "axes",
        )
        save("mzi.json" if kind == "lossy" else "lossless.json", r.to_dict())
        save("netlist.json", prov["netlist"])
        wl = np.asarray(prov["sweep"]["values"])
        beta = 2 * np.pi * (p["ng0"] / wl + (p["n0"] - p["ng0"]) / p["lambda0_m"])
        l1, l2 = p["length1_m"], p["length2_m"]
        u, v = np.exp(-np.array([l1 * p["alpha1_per_m"], l2 * p["alpha2_per_m"]]) / 2)
        B = np.array([[1, 1], [1, -1]]) / np.sqrt(2)
        refs = []
        for b in beta:
            trans = (
                B @ np.diag([u * np.exp(-1j * b * l1), v * np.exp(-1j * b * l2)]) @ B
            )
            zero = np.zeros((2, 2))
            refs.append(np.block([[zero, trans.T], [trans, zero]]))
        ref = np.array(refs)
        error = compare(s, ref)
        sv = float(np.linalg.svd(s, compute_uv=False).max())
        require(sv <= 1 + BASIC, sv)
        reciprocal = compare(s, s.transpose(0, 2, 1))
        unitarity = float(np.max(np.abs(s.conj().transpose(0, 2, 1) @ s - np.eye(4))))
        if kind == "lossless":
            require(unitarity <= BASIC, unitarity)
        else:
            require(sv < 1 and unitarity > 1e-5, "attenuation must remain")
        old = pc.simulate(
            "mzi_phase",
            dict(u=float(u), v=float(v), delta_rad=0.0),
            pc.SweepSpec("phase", "rad", (beta * (l1 - l2)).tolist()),
            ["out0", "out1"],
            ["complex", "power"],
        )
        mapped = compare(
            s[:, 2:, 0] * np.exp(1j * beta[:, None] * l1), quantities(old)[:, :, 0]
        )
        for k, w in enumerate(spec["sweep"]["values"]):
            for i, dst in enumerate(circuit.PORTS):
                for j, src in enumerate(circuit.PORTS):
                    z = s[k, i, j]
                    truth = ref[k, i, j]
                    points.append(
                        dict(
                            regime=kind,
                            wavelength_nm=w,
                            outgoing=dst,
                            incident=src,
                            real=z.real,
                            imag=z.imag,
                            ref_real=truth.real,
                            ref_imag=truth.imag,
                            power=abs(z) ** 2,
                            abs_error=abs(z - truth),
                        )
                    )
        report[kind] = dict(
            max_abs=error,
            max_singular=sv,
            reciprocity=reciprocal,
            unity_residual=unitarity,
            unitarity_required=kind == "lossless",
            legacy_phase_error=mapped,
            complex_elements=int(s.size),
        )
    table("scattering.csv", points)
    return dict(
        **report, asymmetric_fixture=True, backend=circuit.BACKEND, sax=sax.__version__
    )


def G5():
    from pic_core import circuit

    p = samples.MZI["parameters"]
    scales = np.array([1e-7, 1e4])
    wl = jnp.array([1.55e-6])

    def objective(z):
        s = circuit.scattering(
            wl,
            p["lambda0_m"],
            p["n0"],
            p["ng0"],
            p["length1_m"],
            p["alpha1_per_m"],
            p["length2_m"] + z[0] * scales[0],
            p["alpha2_per_m"] + z[1] * scales[1],
        )
        return jnp.abs(s[0, 2, 0]) ** 2

    z = jnp.zeros(2, dtype=jnp.float64)
    t = time.perf_counter()
    auto = jax.jit(jax.value_and_grad(objective)).lower(z).compile()
    fn = jax.jit(objective).lower(z).compile()
    compile_s = time.perf_counter() - t
    start = time.perf_counter()
    value, gradient = jax.block_until_ready(auto(z))
    require(np.all(np.abs(np.array(gradient)) > 1e-4), "uninformative gradient")
    require(
        abs(
            float(value)
            - json.loads((OUT / "mzi.json").read_text())["quantities"]["power"][
                "values"
            ][2][2][0]
        )
        < 1e-10,
        "target mismatch",
    )
    checks = []
    for i, param in enumerate(("length2_m", "alpha2_per_m")):
        for step in (1e-3, 1e-4):
            delta = z.at[i].set(step)
            plus = float(fn(delta).block_until_ready())
            minus = float(fn(-delta).block_until_ready())
            diff = (plus - minus) / (2 * step)
            a = float(gradient[i])
            error = abs(a - diff)
            require(error <= 1e-6 + 1e-4 * abs(diff), (param, a, diff))
            checks.append(
                dict(
                    parameter=param,
                    scale=float(scales[i]),
                    step=step,
                    plus=plus,
                    minus=minus,
                    autodiff=a,
                    central=diff,
                    abs_error=error,
                    relative_error=error / abs(diff),
                )
            )
    execute_s = time.perf_counter() - start
    table("gradient.csv", checks)
    info = dict(
        backend="sax." + circuit.BACKEND,
        objective="power[out0,in0]",
        lambda_m=1.55e-6,
        value=float(value),
        gradient=gradient.tolist(),
        checks=checks,
        cost=dict(
            compile_seconds=compile_s,
            execute_seconds=execute_s,
            gradient_requests=1,
            backend_evaluations=9,
            wavelength_samples=9,
            flops=None,
        ),
    )
    save("gradient.json", info)
    return info


def G6():
    import pic_core.api as api

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import regression

    targeted = regression.produce(OUT)
    records = json.loads((OUT / "targeted.json").read_text())

    q = deepcopy(samples.RING)
    p = q["parameters"]
    doc = pc.from_document(q)
    require(
        doc.to_dict() == json.loads(json.dumps(doc.to_dict(), allow_nan=False)),
        "JSON round trip",
    )
    ports = deepcopy(samples.MZI)
    ports["requested_ports"].reverse()
    reverse = pc.from_document(ports)
    require(
        reverse.to_dict() == json.loads(json.dumps(reverse.to_dict(), allow_nan=False)),
        "matrix round trip",
    )
    standard = pc.from_document(samples.MZI)
    compare(quantities(reverse), quantities(standard)[:, ::-1, ::-1], 0.0)
    require(
        reverse.provenance["input_sha256"] != standard.provenance["input_sha256"],
        "port identity",
    )
    changed = pc.from_document(dict(q, parameters=dict(p, ng0=4.0)))
    rev = pc.from_document(
        dict(q, sweep=dict(q["sweep"], values=q["sweep"]["values"][::-1]))
    )
    compare(quantities(rev), quantities(doc)[::-1], 0.0)
    grid = pc.from_document(dict(q, sweep=dict(q["sweep"], values=[1550.0])))
    hashes = [x.provenance["input_sha256"] for x in (doc, changed, rev, grid)]
    require(len(set(hashes)) == 4, "stale identity")
    failures = []

    def reject(name, r, status="INPUT_ERROR", scope="NOT_CHECKED"):
        require(
            r.execution == status and r.model_scope == scope and not r.quantities,
            (name, r),
        )
        require(r.physical_validation == "NOT_VALIDATED" and r.diagnostics, name)
        if status == "INPUT_ERROR":
            require(r.cost["backend_evaluations"] == 0, "bad input sent to backend")
        json.dumps(r.to_dict(), allow_nan=False)
        failures.append(
            dict(
                case=name,
                execution=r.execution,
                scope=r.model_scope,
                reason=r.diagnostics[0],
                result=r.to_dict(),
            )
        )

    outside = pc.from_document(samples.OUTSIDE)
    reject("outside", outside, scope="OUT_OF_DOMAIN")
    save("outside.json", outside.to_dict())
    for name, field in [
        ("unit", dict(sweep=dict(q["sweep"], unit="rad"))),
        ("unsupported_unit", dict(sweep=dict(q["sweep"], unit="pm"))),
        ("kind", dict(sweep=dict(q["sweep"], kind="phase"))),
        ("dimension", dict(sweep=dict(q["sweep"], values=[[1550.0]]))),
        ("nan", dict(parameters=dict(p, n0=float("nan")))),
        ("infinite", dict(sweep=dict(q["sweep"], values=[float("inf")]))),
        ("undefined_port", dict(requested_ports=["S00"])),
        ("unknown_parameter", dict(parameters=dict(p, gap=12))),
        ("conflicting_coupling", dict(parameters=dict(p, t=0.9))),
        ("mode", dict(mode="TM1")),
        ("unknown_model", dict(model="fullwave")),
        ("unsupported_observable", dict(observables=["quality_factor"])),
        ("extra_context", dict(task="guess")),
    ]:
        reject(name, pc.from_document(dict(q, **field)))
    singular = pc.simulate(
        "ring_phase",
        dict(a=1.0, t=1.0),
        pc.SweepSpec("phase", "rad", [0.0]),
        ["through"],
        ["complex"],
    )
    reject("singular", singular, scope="OUT_OF_DOMAIN")
    reject(
        "gain",
        pc.from_document(dict(q, parameters=dict(p, alpha_power_per_m=-1.0))),
        scope="OUT_OF_DOMAIN",
    )
    reject(
        "K>1",
        pc.from_document(dict(q, parameters=dict(p, K=1.1))),
        scope="OUT_OF_DOMAIN",
    )
    unsupported = pc.from_document(dict(q, version="2.0.0"))
    require(
        unsupported.provenance["model_sha256"] != doc.provenance["model_sha256"],
        "version identity",
    )
    reject("unsupported_version", unsupported)
    with patch.object(
        api, "calculate", side_effect=RuntimeError("injected test fault")
    ):
        reject("injected_backend", pc.from_document(q), "BACKEND_ERROR", "IN_DOMAIN")
    below = records["contexts"][1]["readings"][-1]["result"]
    reject("decimal_below", pc.SimulationResult(**below), scope="OUT_OF_DOMAIN")
    for name in sorted(regression.RISK):
        raw = records["precision"][name]["result"]
        reject(name, pc.SimulationResult(**raw), "NUMERICAL_RISK", "IN_DOMAIN")
    require("optobench" not in sys.modules, "benchmark imported")
    require(
        all(
            x.physical_validation == "NOT_VALIDATED" for x in (doc, grid, rev, standard)
        ),
        "evidence",
    )
    save("rejections.json", failures)
    return dict(
        rejected=len(failures),
        targeted=targeted,
        json_round_trip=True,
        port_permutation=True,
        models=[doc.provenance["model_sha256"], unsupported.provenance["model_sha256"]],
        input_identities=hashes,
        physical_validation="NOT_VALIDATED",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    args = parser.parse_args()
    OUT = args.out
    INPUT = args.inputs
    OUT.mkdir(parents=True, exist_ok=True)
    outcome = {}
    for test in (G1, G3, G4, G5, G6):
        k = test.__name__
        try:
            outcome[k] = {"state": "PASS", "evidence": test()}
        except (ImportError, FileNotFoundError) as e:
            outcome[k] = {"state": "BLOCKED", "reason": str(e)}
        except Exception as e:
            traceback.print_exc()
            outcome[k] = {"state": "FAIL", "reason": str(e)}
        save("native.json", outcome)
        print(k, outcome[k]["state"], flush=True)
    raise SystemExit(int(any(v["state"] != "PASS" for v in outcome.values())))
