"""Only explicit numerical inputs enter the simulator."""

from dataclasses import asdict, dataclass, replace
from functools import lru_cache
from importlib.metadata import version
import time
import jax
import jax.numpy as jnp
import numpy as np

from . import physics
from .accuracy import ring_budget
from .contracts import (
    REGISTRY,
    CircuitSpec,
    Invalid,
    ModelSpec,
    SweepSpec,
    check,
    digest,
    normalize,
)


@dataclass
class SimulationResult:
    execution: str
    model_scope: str
    scope_basis: str
    numerical_checks: dict
    physical_validation: str
    quantities: dict
    provenance: dict
    diagnostics: list
    cost: dict

    def to_dict(self):
        return asdict(self)


@lru_cache(maxsize=1)
def versions():
    return {n: version(n) for n in ("pic-core", "jax", "jaxlib", "numpy", "sax")}


def empty():
    return SimulationResult(
        "INPUT_ERROR",
        "NOT_CHECKED",
        "input validation",
        {"finite": "NOT_CHECKED", "reference": "NOT_CHECKED", "iteration": "NOT_APPLICABLE"},
        "NOT_VALIDATED",
        {},
        {
            "versions": dict(versions()),
            "parameter_source": "DECLARED",
            "calibration": "none",
            "level": "ANALYTIC",
            "jax_x64": jax.config.x64_enabled,
        },
        [],
        {
            "api_calls": 1,
            "backend_evaluations": 0,
            "samples": 0,
            "wavelength_samples": 0,
            "gradient_requests": 0,
            "jit_executable_reused": None,
            "compile_seconds": None,
            "execute_seconds": None,
            "elapsed_seconds": None,
            "flops": None,
        },
    )


def raw_model(name):
    if name == "sax_mzi":
        from .circuit import scattering, assemble

        assemble()  # set up the topology before tracing JAX arrays
        return scattering
    if name == "mzi_phase":
        return lambda x, *p: jnp.stack(physics.mzi(x, *p), axis=-1)[..., None]
    fn = {"ring_phase": physics.ring, "ring": physics.ring_wavelength, "arm": physics.arm}[name]
    return lambda x, *p: fn(x, *p)[:, None, None]


@lru_cache(maxsize=32)
def executable(name, size):
    # Only executable code is reused. All coefficients and grid values are dynamic.
    f = raw_model(name)
    kernel = jax.jit(lambda x, p: f(x, *p))
    signature = (
        jax.ShapeDtypeStruct((size,), jnp.float64),
        jax.ShapeDtypeStruct((len(REGISTRY[name].parameters),), jnp.float64),
    )
    return kernel.lower(*signature).compile()


def calculate(m, normalized, cost):
    x = normalized["sweep"]["values"]
    p = normalized["parameters"]
    count = len(x)
    params = np.array([p[k] for k in m.parameters], dtype=np.float64)
    before = executable.cache_info().hits
    start = time.perf_counter()
    fn = executable(m.name, count)
    hit = executable.cache_info().hits > before
    cost["jit_executable_reused"] = hit
    if not hit:
        cost["compile_seconds"] = time.perf_counter() - start
    start = time.perf_counter()
    cost.update(
        backend_evaluations=1,
        samples=count,
        wavelength_samples=count if m.coordinate == "wavelength" else 0,
    )
    arr = np.asarray(fn(np.asarray(x, np.float64), params).block_until_ready())
    cost["execute_seconds"] = time.perf_counter() - start
    if arr.dtype != np.complex128 or not np.isfinite(arr).all():
        raise FloatingPointError("invalid complex128 response")
    rows = [m.outputs.index(k) for k in normalized["axes"]["outgoing"]]
    arr = arr[:, rows, :]
    if isinstance(m, CircuitSpec):
        arr = arr[:, :, rows]
    if arr.shape != (count, len(rows), len(normalized["axes"]["incident"])):
        raise ValueError("axis mismatch")
    return arr


def simulate(model_or_circuit, parameters, sweep, requested_ports, observables, *, mode="TE0"):
    """Return a typed result. No inverse, estimator or external data access."""
    start = time.perf_counter()
    result = empty()
    try:
        m = (
            REGISTRY.get(model_or_circuit)
            if isinstance(model_or_circuit, str)
            else model_or_circuit
        )
        if isinstance(m, ModelSpec):
            result.provenance.update(
                model=m.name, version=m.version, model_sha256=digest(asdict(m))
            )
        norm = normalize(m, parameters, sweep, requested_ports, observables, mode)
    except (Invalid, ArithmeticError, ValueError, TypeError, KeyError) as exc:
        if isinstance(exc, Invalid) and exc.domain:
            result.model_scope = "OUT_OF_DOMAIN"
            result.scope_basis = str(exc)
        result.diagnostics.append(str(exc))
        result.cost["elapsed_seconds"] = time.perf_counter() - start
        return result

    result.model_scope = "IN_DOMAIN"
    result.scope_basis = "declared intervals, units, single-mode ports"
    try:
        result.provenance.update(
            normalized=norm,
            input_sha256=digest(norm),
            dtype="float64/complex128",
            backend="jax",
            platform=jax.default_backend(),
        )
        if isinstance(m, CircuitSpec):
            from .circuit import BACKEND

            result.provenance["backend"] = "sax." + BACKEND
        if m.name in ("ring", "ring_phase"):
            budget = ring_budget(norm)
            result.numerical_checks["field_accuracy"] = budget
            if budget["status"] != "PASS":
                result.execution = "NUMERICAL_RISK"
                result.diagnostics.append("ring field error budget exceeded before evaluation")
                result.cost["elapsed_seconds"] = time.perf_counter() - start
                return result
        arr = calculate(m, norm, result.cost)
        result.numerical_checks["finite"] = "PASS"
        if "complex" in observables:
            result.quantities["complex"] = dict(
                valid=True, unit="normalized_field", real=arr.real.tolist(), imag=arr.imag.tolist()
            )
        if "power" in observables:
            result.quantities["power"] = dict(
                valid=True, unit="normalized_power", values=(np.abs(arr) ** 2).tolist()
            )
        result.execution = "COMPLETED"
    except Exception as exc:
        result.execution = "BACKEND_ERROR"
        if isinstance(exc, FloatingPointError):
            result.numerical_checks["finite"] = "FAIL"
        result.diagnostics.append(f"{type(exc).__name__}: {exc}")
    if result.execution != "COMPLETED":
        result.quantities.clear()
    result.cost["elapsed_seconds"] = time.perf_counter() - start
    return result


def from_document(data):
    try:
        check(
            type(data) is dict
            and set(data)
            == {
                "model",
                "version",
                "parameters",
                "sweep",
                "requested_ports",
                "observables",
                "mode",
            },
            "missing or unsupported top-level field",
        )
        check(type(data["model"]) is str and data["model"] in REGISTRY, "unsupported model")
        check(type(data["version"]) is str, "invalid version")
        spec = replace(REGISTRY[data["model"]], version=data["version"])
        sweep = SweepSpec(**data["sweep"])
    except (Invalid, TypeError, KeyError) as exc:
        result = empty()
        result.diagnostics.append(str(exc))
        return result
    return simulate(
        spec,
        data["parameters"],
        sweep,
        data["requested_ports"],
        data["observables"],
        mode=data["mode"],
    )
