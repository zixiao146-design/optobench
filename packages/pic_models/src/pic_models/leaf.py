"""Use the published dispersion columns in the actual SAX netlist."""

from pathlib import Path
import math
import time
import numpy as np
import pic_core.circuit as r1
from pic_core.contracts import to_si
import sax
import jax
import jax.numpy as jnp
from .source import INDEX, checked, digest, require, save

SPEED = 299792458.0
PORTS = r1.PORTS
BASE = dict(
    mode="TE",
    width_nm=500,
    height_nm=220,
    unit="nm",
    wl=[1525.0, 1538.0, 1549.37, 1550.0, 1556.0, 1575.0],
    lengths_um=[83.0, 192.3],
    loss_db_cm=2.0,
    ports=list(PORTS),
)


def scalar(x, lo, hi):
    require(
        type(x) in (float, int) and math.isfinite(x) and lo <= x <= hi, "OUT_OF_DOMAIN"
    )


def validate(s):
    require(set(s) == set(BASE), "MISSING_OR_UNKNOWN_KEY")
    require(
        (s["mode"], s["width_nm"], s["height_nm"]) == ("TE", 500, 220),
        "DISCRETE_CONFIGURATION",
    )
    require(s["ports"] == list(PORTS), "PORT_ORDER")
    require(s["unit"] in ("m", "nm", "um"), "UNIT")
    require(len(s["lengths_um"]) == 2, "LENGTH_COUNT")
    for length in s["lengths_um"]:
        scalar(length, 10, 800)
    scalar(s["loss_db_cm"], 0, 10)
    require(1 <= len(s["wl"]) <= 256, "GRID")
    grid = []
    for w in s["wl"]:
        scalar(w, 0, 2000)
        m = to_si(w, s["unit"])
        scalar(m, 1.52e-6, 1.58e-6)
        grid.append(m)
    require(np.all(np.diff(grid) > 0), "GRID_ORDER")
    return np.asarray(grid)


def derivative(variable):
    require(variable == "length2_m", "UNSUPPORTED_DERIVATIVE")


def network(coef, calls):
    lam, ne, _, ng, _, nd, _ = map(float, coef)

    def external_guide(wl=1.55e-6, length_m=55e-6, loss_db_cm=0.0):
        calls.append("SiEPIC_TE")
        dw = 2 * jnp.pi * SPEED * (1 / wl - 1 / lam)
        k = (
            2 * jnp.pi * ne / lam
            + ng * dw / SPEED
            - nd * lam**2 * dw**2 / (4 * jnp.pi * SPEED)
        )
        alpha = 100 * jnp.log(10.0) * loss_db_cm / 10
        g = jnp.exp((-alpha / 2 - 1j * k) * length_m)
        return {("a", "b"): g, ("b", "a"): g}

    device, info = sax.circuit(
        r1.netlist(),
        models={"equal": r1.equal, "guide": external_guide},
        backend=r1.BACKEND,
        return_type="SDict",
    )
    require(info.backend == r1.BACKEND, "SAX backend")
    calls.clear()

    def evaluate(wl, l1, l2, loss):
        common = dict(wl=wl, loss_db_cm=loss)
        out = device(upper=dict(common, length_m=l1), lower=dict(common, length_m=l2))
        return r1.to_matrix(out, PORTS)

    return evaluate


def packet(x):
    a = np.asarray(x)
    return dict(
        real=a.real.tolist(), imag=a.imag.tolist(), power=(np.abs(a) ** 2).tolist()
    )


def run(spec, file, probe=False, grad=False):
    start = time.perf_counter()
    grid = validate(spec)
    if grad:
        require(spec == BASE, "UNSUPPORTED_GRADIENT_POINT")
    if not probe:
        require(digest(file) == INDEX["pdk/pdk.txt"]["sha256"], "MODEL_SOURCE")
    coef = np.loadtxt(file)
    require(
        coef.shape == (7,)
        and np.isfinite(coef).all()
        and 1.5e-6 < coef[0] < 1.6e-6
        and 1 < coef[1] < 4
        and 3 < coef[3] < 6
        and abs(coef[5]) < 0.001,
        "COEFFICIENT",
    )
    # Finite domain bound on binary64 propagation, with no resonant feedback.
    phase_scale = (
        2
        * math.pi
        * (
            abs(coef[1]) / coef[0]
            + abs(coef[3]) * 2e4
            + 0.5 * abs(coef[5]) * coef[0] ** 2 * SPEED * (2e4) ** 2
        )
        * max(spec["lengths_um"])
        * 1e-6
    )
    budget = 32 * math.ulp(1.0) * (1 + phase_scale)
    require(budget < 1e-9, "NUMERICAL_RISK")
    calls = []
    compute = network(coef, calls)
    l1, l2 = [to_si(x, "um") for x in spec["lengths_um"]]
    loss = spec["loss_db_cm"]
    w = jnp.asarray(grid)
    m = np.asarray(compute(w, l1, l2, loss))
    require(m.shape == (len(grid), 4, 4) and np.isfinite(m).all(), "MATRIX")
    norms = np.linalg.svd(m, compute_uv=False)
    record = dict(
        id="PROBE" if probe else "SiEPIC_TE",
        model_sha256=digest(file),
        adapter_sha256=digest(Path(__file__)),
        spec=spec,
        grid_m=grid.tolist(),
        axes=["wavelength", "out", "in"],
        ports=list(PORTS),
        valid_mask=[True] * len(grid),
        backend=r1.BACKEND,
        netlist=r1.netlist(),
        field_budget=budget,
        leaf_paths=["upper", "lower"],
        calibration="none",
        physical_validation="NOT_VALIDATED",
        coefficients=coef.tolist(),
        matrix=packet(m),
        peak_singular=float(norms.max()),
        reciprocity=float(np.max(abs(m - m.swapaxes(1, 2)))),
        unity_residual=float(np.max(abs(m.conj().swapaxes(1, 2) @ m - np.eye(4)))),
        state="COMPLETED",
        scope="IN_DOMAIN",
        valid=True,
        level="COMPOSITION_ONLY",
    )
    count = 1
    if grad:
        derivative("length2_m")

        def target(length):
            z = compute(jnp.asarray(1549.37e-9), l1, length, loss)[2, 0]
            return jnp.real(z * jnp.conj(z))

        v, g = jax.value_and_grad(target)(l2)
        checks = []
        for step in [1e-9, 5e-10]:
            plus = float(target(l2 + step))
            minus = float(target(l2 - step))
            center = (plus - minus) / (2 * step)
            checks.append(
                dict(
                    step_m=step,
                    plus=plus,
                    minus=minus,
                    central=center,
                    rel=abs(center - float(g)) / abs(float(g)),
                )
            )
        record["gradient"] = dict(
            parameter="length2_m",
            objective="power[out0,in0]",
            wavelength_m=1549.37e-9,
            length_m=l2,
            value=float(v),
            ad=float(g),
            checks=checks,
        )
        count += 5
    record.update(
        backend_calls=count, leaf_calls=len(calls), seconds=time.perf_counter() - start
    )
    return record


def demonstrate(out):
    source = checked("pdk/pdk.txt")
    main = run(BASE, source, grad=True)
    save(out / "mzi.json", main)
    zero = run(dict(BASE, loss_db_cm=0.0), source)
    save(out / "lossless.json", zero)
    values = np.loadtxt(source)
    values[1] += 1e-4
    altered = out / "perturbed.txt"
    np.savetxt(altered, values[None, :], fmt="%.17g")
    changed = run(BASE, altered, probe=True)
    save(out / "probe.json", changed)
    # A directional asymmetry makes a silent transpose observable.
    ports = ("z", "a", "m")
    x = np.array([[0, 0.13 + 0.2j, 0.31], [0.7j, 0, 0.2], [0.06, 0.04j, 0]], complex)
    sd = sax.sdict((jnp.asarray(x), dict(zip(ports, range(3)))))
    perm = ("a", "m", "z")
    matrix = r1.to_matrix(sd, perm)
    require(set(sd) == set(r1.to_sdict(matrix, perm)), "roundtrip keys")
    back = r1.to_matrix(r1.to_sdict(matrix, perm), ports)
    save(
        out / "axis.json",
        dict(
            source=list(ports),
            order=list(perm),
            input=packet(x),
            permuted=packet(matrix),
            roundtrip=packet(back),
            sample_key=["z", "a"],
            sample=packet(sd["z", "a"]),
        ),
    )
