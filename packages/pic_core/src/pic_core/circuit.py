"""One explicit reciprocal circuit. SAX SDict uses (incident, outgoing) keys."""

from functools import lru_cache
from math import sqrt
import jax.numpy as jnp
import sax
from .physics import arm

BACKEND = "filipsson_gunnar"
PORTS = ("in0", "in1", "out0", "out1")


def netlist():
    return {
        "instances": {"split": "equal", "upper": "guide", "lower": "guide", "join": "equal"},
        "connections": {
            "split,r0": "upper,a",
            "split,r1": "lower,a",
            "upper,b": "join,l0",
            "lower,b": "join,l1",
        },
        "ports": {"in0": "split,l0", "in1": "split,l1", "out0": "join,r0", "out1": "join,r1"},
    }


def equal():
    # Four-port Hadamard mixing. Explicit reverse paths, no reflection.
    h = 1 / sqrt(2)
    return sax.reciprocal({("l0", "r0"): h, ("l0", "r1"): h, ("l1", "r0"): h, ("l1", "r1"): -h})


def guide(wl=1.55e-6, lambda0_m=1.55e-6, n0=2.4, ng0=4.2, length_m=55e-6, alpha=0.0):
    g = arm(wl, lambda0_m, n0, ng0, length_m, alpha)
    return {("a", "b"): g, ("b", "a"): g}


@lru_cache(maxsize=1)
def assemble():
    device, info = sax.circuit(
        netlist(), models={"equal": equal, "guide": guide}, backend=BACKEND, return_type="SDict"
    )
    if info.backend != BACKEND:
        raise RuntimeError("unexpected SAX backend")
    return device


def to_matrix(entries, ports):
    """SDict to S[..., outgoing, incident]. Unspecified scattering entries are zero."""
    keys = set(ports)
    if len(keys) != len(ports) or {p for pair in entries for p in pair} != keys:
        raise ValueError("port map mismatch")
    vals = [entries.get((source, dest), 0j) for dest in ports for source in ports]
    matrix = jnp.stack(jnp.broadcast_arrays(*vals), axis=-1)
    return matrix.reshape(*matrix.shape[:-1], len(ports), len(ports))


def to_sdict(matrix, ports):
    if matrix.shape[-2:] != (len(ports), len(ports)) or len(set(ports)) != len(ports):
        raise ValueError("port map mismatch")
    return {(a, b): matrix[..., i, j] for i, b in enumerate(ports) for j, a in enumerate(ports)}


def scattering(wl, lambda0_m, n0, ng0, length1_m, alpha1_per_m, length2_m, alpha2_per_m):
    device = assemble()
    common = dict(wl=wl, lambda0_m=lambda0_m, n0=n0, ng0=ng0)
    data = device(
        upper=dict(common, length_m=length1_m, alpha=alpha1_per_m),
        lower=dict(common, length_m=length2_m, alpha=alpha2_per_m),
    )
    return to_matrix(data, PORTS)
