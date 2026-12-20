"""NumPy / mpmath reference, independent of SAX, the leaf code and optimizers."""

import numpy as np
from .io import need, digest


def ref(kind, cards, wl, u=0.0, mp=False, frequency=None):
    if mp:
        import mpmath as math

        wl = math.mpf(float(wl))
    else:
        math = np
        wl = np.asarray(wl)
    parts = []
    for i, c in enumerate(cards):
        a, t, L, n, phi, s = [
            c[k] for k in ["a", "t", "length_um", "ng", "phase_rad", "slope_per_THz"]
        ]
        if mp:
            a, t, L, n, phi, s = map(math.mpf, (a, t, L, n, phi, s))
        q = 299792458 * (1550 - wl) / (1550000 * wl) if frequency is None else frequency
        psi = (
            phi
            + (u if i == 0 else 0)
            + math.pi * 1e6 / 299792458 * L * (2 * n * q + s * q * q)
        )
        z = a * (math.cos(psi) - 1j * math.sin(psi))
        if mp:
            return (1 + z) / 2 if kind == "mzi" else (t - z) / (1 - t * z)
        if c["kind"] == "ring":
            parts.append((t - z) / (1 - t * z))
        else:
            mat = np.zeros((wl.size, 2, 2), complex)
            mat[:, 0, 0] = mat[:, 1, 1] = (1 + z) / 2
            mat[:, 0, 1] = mat[:, 1, 0] = (1 - z) / 2
            parts.append(mat)
    if kind == "ring":
        s = parts[0][:, None, None]
    elif kind == "double":
        s = parts[1] @ parts[0]
    else:
        s = parts[0]
        if kind == "hybrid":
            s[:, 0, :] *= parts[1][:, None]
    m = np.zeros((len(wl), s.shape[1] * 2, s.shape[1] * 2), complex)
    k = s.shape[1]
    m[:, k:, :k] = s
    m[:, :k, k:] = s.swapaxes(1, 2)
    return m


def numeric(r):
    k = r["kind"]
    cards = r["cards"]
    x = np.array(r["nm"])
    meta = r["meta"]
    v = r["data"]
    ports = ["input", "through"] if k == "ring" else ["in0", "in1", "out0", "out1"]
    need(meta["ports"] == ports and meta["backend"] == "filipsson_gunnar", "PORTS")
    need(
        meta["cards"] == [digest(c) for c in cards]
        and meta["leaf_inputs"]
        == [
            [c[t] for t in ("length_um", "ng", "slope_per_THz", "phase_rad", "a", "t")]
            for c in cards
        ],
        "CARD",
    )
    need(
        all(
            c["mode"] == "TE" and c["binding"] and c["band_nm"] == [1520, 1580]
            for c in cards
        )
        and np.all(np.diff(x) > 0)
        and x.min() >= 1520
        and x.max() <= 1580,
        "DOMAIN",
    )
    need(all(t["status"] == "PASS" for t in meta["risk"]), "RISK")
    a = np.array(v["re"]) + 1j * np.array(v["im"])
    b = ref(k, cards, x, meta["trim"])
    need(a.shape == b.shape == np.shape(v["power"]) and np.isfinite(a).all(), "MATRIX")
    need(np.all(abs(a - b) <= 1e-12 + 1e-10 * abs(b)), "REFERENCE")
    need(np.allclose(abs(a) ** 2, v["power"], rtol=1e-13, atol=1e-14), "POWER")
    need(
        abs(a - a.swapaxes(1, 2)).max() < 1e-12
        and np.linalg.svd(a, compute_uv=False).max() <= 1 + 1e-11,
        "RECIPROCAL_PASSIVE",
    )
    if all(c["a"] == 1 for c in cards):
        need(
            np.max(abs(a.conj().swapaxes(1, 2) @ a - np.eye(len(ports)))) < 1e-11,
            "UNITARY",
        )
    return np.max(abs(a - b))


def objective(k, c, wl, u):
    return np.mean(abs(ref(k, [c], wl, u)[:, 2 if k == "mzi" else 1, 0]) ** 2)


def verify(data):
    errors = [numeric(t) for t in data["spectra"]]
    need(len(errors) == 20 and len(data["designs"]) == 6, "COUNT")
    for g in data["gradients"]:
        k = g["card"]["kind"]
        u = g["trim"]
        c = g["card"]
        x = g["nm"]
        need(
            abs(g["value"] - objective(k, c, x, u)) < 2e-12 and abs(g["grad"]) > 1.0e-5,
            "WORKING_POINT",
        )
        need([e["h"] for e in g["fd"]] == [0.0001, 0.00005], "STEP")
        for f in g["fd"]:
            h = f["h"]
            ends = [objective(k, c, x, u + j * h) for j in [-1, 1]]
            need(np.allclose(f["values"], ends, atol=1e-12, rtol=1e-10), "ENDPOINTS")
            need(
                abs(g["grad"] - (ends[1] - ends[0]) / (2 * h))
                < 1e-5 * abs(g["grad"]) + 1e-8,
                "DERIVATIVE",
            )
    for k in ["mzi", "ring"]:
        gs = [g for g in data["gradients"] if g["card"]["kind"] == k]
        need(
            len(gs) == 3
            and np.ptp([v["grad"] for v in gs]) > 1e-5
            and np.ptp([v["value"] for v in gs]) > 1e-6,
            "INACTIVE",
        )
    for d in data["designs"]:
        rows = d["trace"]
        need(len(rows) > 1 and -np.pi <= d["trim"] <= np.pi, "DESIGN")
        for v in rows:
            sc = [objective(d["kind"], c, d["nm"], v["u"]) for c in d["cards"]]
            need(np.allclose(v["powers"], sc, rtol=1e-10, atol=1e-12), "DESIGN_VALUE")
        verify = [
            objective(d["kind"], c, d["verify_nm"], d["trim"]) for c in d["all_cards"]
        ]
        need(
            len(verify) == len(d["check"])
            and np.allclose(verify, d["check"], rtol=1e-10, atol=1e-12),
            "SET",
        )
    return float(max(errors))
