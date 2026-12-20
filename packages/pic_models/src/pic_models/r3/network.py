"""Real SAX networks. A lossy loop connects the unused pair of coupler ports."""

from functools import lru_cache
import numpy as np
import pic_core.circuit as r1
import jax

jax.config.update("jax_enable_x64", True)
import jax.numpy as j
import sax
from .model import K, C, L0, guard
from .io import digest, need

BACKEND = "filipsson_gunnar"
PORTS = {
    "mzi": r1.PORTS,
    "ring": ("input", "through"),
    "double": r1.PORTS,
    "hybrid": r1.PORTS,
}


def section(wl=1550.0, L=90.0, n=4.2, s=0.0, phi=0.2, amplitude=0.9, trim=0.0):
    q = C / 1e3 * (1 / wl - 1 / L0)
    angle = phi + trim + K * L * q * (n + 0.5 * s * q)
    z = amplitude * j.exp(-1j * angle)
    return {("a", "b"): z, ("b", "a"): z}


def unit():
    return {("a", "b"): 1.0, ("b", "a"): 1.0}


def mix(t=0.95):
    r = 1j * j.sqrt((1 - t) * (1 + t))
    return sax.reciprocal({("x", "y"): t, ("l", "r"): t, ("x", "r"): r, ("l", "y"): r})


@lru_cache
def assemble(kind):
    inst = {}
    w = {}

    def mzi(i):
        inst.update(
            {i + "p": "equal", i + "q": "equal", i + "a": "unit", i + "b": "section"}
        )
        w.update(
            {
                i + "p,r0": i + "a,a",
                i + "p,r1": i + "b,a",
                i + "a,b": i + "q,l0",
                i + "b,b": i + "q,l1",
            }
        )

    def ring(i):
        inst.update({i + "m": "mix", i + "b": "section"})
        w.update({i + "m,r": i + "b,a", i + "b,b": i + "m,l"})

    if kind == "ring":
        ring("u")
        ext = ["um,x", "um,y"]
    else:
        mzi("u")
        ext = ["up,l0", "up,l1", "uq,r0", "uq,r1"]
        if kind == "double":
            mzi("v")
            w.update({"uq,r0": "vp,l0", "uq,r1": "vp,l1"})
            ext[2:] = ["vq,r0", "vq,r1"]
        if kind == "hybrid":
            ring("v")
            w["uq,r0"] = "vm,x"
            ext[2] = "vm,y"
    net = dict(
        instances=inst, connections=w, ports=dict(zip(PORTS[kind], ext, strict=True))
    )
    models = dict(equal=r1.equal, unit=unit, section=section, mix=mix)
    f, info = sax.circuit(
        net,
        models={v: models[v] for v in set(inst.values())},
        backend=BACKEND,
        return_type="SDict",
    )
    need(info.backend == BACKEND, "BACKEND")
    return f, net


def vector(card):
    return np.array(
        [card[k] for k in ("length_um", "ng", "slope_per_THz", "phase_rad", "a", "t")]
    )


@lru_cache
def operators(kind):
    f, _ = assemble(kind)

    def run(wl, params, u):
        settings = {}
        for i, tag in enumerate("uv"[: params.shape[0]]):
            L, n, s, phi, a, t = params[i]
            settings[tag + "b"] = dict(
                wl=wl, L=L, n=n, s=s, phi=phi, amplitude=a, trim=u if not i else 0.0
            )
            if kind == "ring" or kind == "hybrid" and i == 1:
                settings[tag + "m"] = {"t": t}
        return r1.to_matrix(f(**settings), PORTS[kind])

    def target(u, wl, params):
        t = run(wl, params, u)[..., len(PORTS[kind]) // 2, 0]
        return j.mean(j.real(t * j.conj(t)))

    return jax.jit(run), jax.jit(jax.value_and_grad(target))


def prepare(kind, cards, wl):
    expect = {"double": ["mzi", "mzi"], "hybrid": ["mzi", "ring"]}.get(kind, [kind])
    need([d["kind"] for d in cards] == expect, "TOPOLOGY")
    risks = [guard(v, wl) for v in cards]
    return (
        j.asarray(wl, dtype=j.float64),
        j.asarray(np.stack([vector(c) for c in cards])),
        risks,
    )


def evaluate(kind, cards, wl, u=0.0):
    x, z, risk = prepare(kind, cards, wl)
    need(abs(u) <= np.pi, "TRIM")
    matrix = np.asarray(operators(kind)[0](x, z, float(u)))
    need(np.isfinite(matrix).all(), "NONFINITE")
    return matrix, dict(
        backend=BACKEND,
        ports=PORTS[kind],
        risk=risk,
        leaf_inputs=z.tolist(),
        cards=[digest(c) for c in cards],
        net=assemble(kind)[1],
        count=matrix.size,
        trim=u,
    )


def gradient(kind, card, wl, u):
    x, z, _ = prepare(kind, [card], wl)
    value, g = operators(kind)[1](float(u), x, z)
    return float(value), float(g)
