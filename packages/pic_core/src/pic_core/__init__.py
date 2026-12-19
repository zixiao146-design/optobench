"""PIC Core R1 • public transfer channels and one reciprocal scattering circuit."""

import os

os.environ.setdefault("JAX_PLATFORMS", "cpu")
import jax

jax.config.update("jax_enable_x64", True)

from .contracts import ModelSpec, SweepSpec, PortSpec, CircuitSpec, REGISTRY  # noqa: E402
from .api import SimulationResult, simulate, from_document  # noqa: E402

__version__ = "1.0.0"
__all__ = [
    "ModelSpec",
    "SweepSpec",
    "PortSpec",
    "CircuitSpec",
    "REGISTRY",
    "SimulationResult",
    "simulate",
    "from_document",
]
