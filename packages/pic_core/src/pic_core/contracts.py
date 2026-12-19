"""Explicit model registry and wire validation. All dimensional parameters use SI."""

from dataclasses import asdict, dataclass
import hashlib
import json
import math

BAND = (1.52e-6, 1.58e-6)
SI_EXPONENT = {"m": 0, "um": -6, "nm": -9, "rad": 0}
COMMON = ("lambda0_m", "n0", "ng0")
GUIDE = COMMON + ("length_m", "alpha_power_per_m")


@dataclass(frozen=True)
class PortSpec:
    name: str
    mode: str = "TE0"
    reference_plane: str = "component boundary"


@dataclass(frozen=True)
class SweepSpec:
    kind: str
    unit: str
    values: list


@dataclass(frozen=True)
class ModelSpec:
    name: str
    coordinate: str
    parameters: tuple[str, ...]
    outputs: tuple[str, ...]
    version: str = "1.0.0"
    parameter_source: str = "DECLARED"

    @property
    def domain(self):
        if self.coordinate == "phase":
            return {"phase_rad": [-1e5, 1e5], "range": "passive single channel"}
        return {"wavelength_m": list(BAND), "dispersion": "local first order"}


@dataclass(frozen=True)
class CircuitSpec(ModelSpec):
    @property
    def netlist(self):
        from .circuit import netlist

        return netlist()


REGISTRY = {
    m.name: m
    for m in [
        ModelSpec("ring_phase", "phase", ("a", "t"), ("through",)),
        ModelSpec("mzi_phase", "phase", ("u", "v", "delta_rad"), ("out0", "out1")),
        ModelSpec("arm", "wavelength", GUIDE, ("through",)),
        ModelSpec("ring", "wavelength", GUIDE + ("t",), ("through",)),
        CircuitSpec(
            "sax_mzi",
            "wavelength",
            COMMON + ("length1_m", "alpha1_per_m", "length2_m", "alpha2_per_m"),
            ("in0", "in1", "out0", "out1"),
        ),
    ]
}


class Invalid(ValueError):
    def __init__(self, message, domain=False):
        self.domain = domain
        super().__init__(message)


def check(value, message, domain=False):
    if not value:
        raise Invalid(message, domain)


def scalar(x):
    check(type(x) in (int, float) and math.isfinite(float(x)), "finite real scalar required")
    return float(x)


def to_si(value, unit):
    """Shift the shortest round-trip decimal's exponent, then round once to binary64."""
    x = scalar(value)
    shift = SI_EXPONENT[unit]
    if not shift:
        return x
    mantissa, _, exponent = repr(x).partition("e")
    return float(f"{mantissa}e{int(exponent or 0) + shift}")


def unique_names(x, allowed, label):
    check(
        isinstance(x, (list, tuple))
        and len(x) > 0
        and all(type(t) is str and t in allowed for t in x)
        and len(x) == len(set(x)),
        f"unknown or repeated {label}",
    )


def digest(data):
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def normalize(m, parameters, sweep, ports, observables, mode):
    check(isinstance(m, ModelSpec) and m == REGISTRY.get(m.name), "unsupported model or version")
    check(mode == "TE0", "unsupported mode")
    check(isinstance(sweep, SweepSpec) and sweep.kind == m.coordinate, "coordinate kind mismatch")
    check(sweep.unit in (("rad",) if sweep.kind == "phase" else ("m", "um", "nm")), "invalid unit")
    check(
        isinstance(sweep.values, (list, tuple)) and len(sweep.values) > 0,
        "expected a nonempty vector",
    )
    values = [to_si(x, sweep.unit) for x in sweep.values]
    unique_names(ports, m.outputs, "port")
    unique_names(observables, ("complex", "power"), "observable")
    full = isinstance(m, CircuitSpec)
    if full:
        check(set(ports) == set(m.outputs), "request all four circuit ports")
    check(type(parameters) is dict, "explicit parameter object required")
    p = {k: scalar(v) for k, v in parameters.items()}
    if m.name == "ring" and "K" in p:
        check("t" not in p, "provide t or K, not both")
        k = p.pop("K")
        check(0 < k <= 1, "power coupling outside (0,1]", True)
        p["t"] = math.sqrt(1 - k)
    check(set(p) == set(m.parameters), "missing or unknown parameter")
    if m.coordinate == "phase":
        check(
            all(abs(x) <= 1e5 for x in values) and abs(p.get("delta_rad", 0)) <= 1e5,
            "phase domain",
            True,
        )
    else:
        check(
            all(BAND[0] <= x <= BAND[1] for x in [p["lambda0_m"], *values]), "wavelength band", True
        )
        check(1 <= p["n0"] <= 4 and 1 <= p["ng0"] <= 6, "index domain", True)
    for k, v in p.items():
        if k.startswith("length"):
            check(0 < v <= 0.01, "length outside (0,0.01] m", True)
        if k.startswith("alpha"):
            check(0 <= v <= 1e5, "power attenuation outside [0,1e5] /m", True)
        if k in ("a", "u", "v"):
            check(0 <= v <= 1, "passive amplitude required", True)
        if k == "t":
            check(0 <= v < 1, "t=1 excluded, no singular endpoint", True)
    rows = list(ports)
    cols = rows.copy() if full else ["in"]
    norm = {
        "model": dict(asdict(m), parameters=list(m.parameters), outputs=list(m.outputs)),
        "parameters": p,
        "sweep": {
            "kind": sweep.kind,
            "unit": "rad" if sweep.kind == "phase" else "m",
            "values": values,
        },
        "ports": [asdict(PortSpec(k)) for k in (rows if full else cols + rows)],
        "observables": list(observables),
        "domain": m.domain,
        "axes": {"order": ["sample", "outgoing", "incident"], "outgoing": rows, "incident": cols},
        "phase_convention": "exp(+i omega t)",
        "normalization": "unit incident power",
    }
    if full:
        norm["netlist"] = m.netlist
    return norm
