"""Two measured calibrations propagated through real SAX and a bounded phase design."""

import numpy as np
import mpmath as mp
from scipy.optimize import minimize
from scipy.special import softmax, logsumexp
from .io import read, save, need
from .network import evaluate, gradient
from .model import twin, phase, freq
from .check_circuit import ref, verify, objective


def design(kind, cards, allcards, key, target):
    trace = []
    x = target + np.array([-0.013, 0.0, 0.013])
    sign = -1 if kind == "mzi" else 1

    def cost(v):
        powers, derivs = np.array([gradient(kind, c, x, v[0]) for c in cards]).T
        s = 60 * sign * powers
        trace.append(dict(u=v[0], powers=powers, gradients=derivs))
        return logsumexp(s) / 60, np.array([sign * (softmax(s) @ derivs)])

    guess = -float(phase(cards[0], freq(target)))
    guess = (guess + np.pi) % (2 * np.pi) - np.pi
    result = minimize(
        cost,
        [guess + 0.02],
        jac=True,
        bounds=[(-np.pi, np.pi)],
        method="L-BFGS-B",
        options={"maxiter": 32, "maxfun": 64},
    )
    fine = target + np.linspace(-0.0125, 0.0125, 50)
    u = result.x[0]
    check = [objective(kind, c, fine, u) for c in allcards]
    return dict(
        kind=kind,
        method=key,
        nm=x,
        verify_nm=fine,
        trim=u,
        trace=trace,
        cards=cards,
        all_cards=allcards,
        check=check,
        worst=min(check) if kind == "mzi" else max(check),
        converged=result.success,
        status=int(result.status),
    )


def build(a, out):
    out.mkdir(exist_ok=False, parents=True)
    cal = read(a / "real/preflight/calibration.json")
    data = dict(
        spectra=[],
        gradients=[],
        designs=[],
        hp=[],
        cases=[],
        compilation="cpu x64",
        solver="sax",
    )

    def add(k, cs, x, u=0.0):
        v, meta = evaluate(k, cs, x, u)
        data["spectra"].append(
            dict(
                kind=k,
                cards=cs,
                nm=x,
                meta=meta,
                data=dict(re=v.real, im=v.imag, power=abs(v) ** 2),
            )
        )
        return v

    roots = []
    for name, target in [("AdanW_MZI1", 1541.2), ("IME_die6_418", 1543.6)]:
        q = read(a / "arrays/preflight" / (name + ".json.gz"))["tracks"]["B"]["runs"]
        root = q["B1"]["best"]["card"]
        k = root["kind"]
        need(
            root["binding"] == cal["binding"]
            and root["ng"] == cal["priors"][k]["B1"][0],
            "CALIBRATION",
        )
        roots.append(root)
        allcards = [q[t]["best"]["card"] for t in ("low", "B1", "high")]
        if k == "ring":
            allcards += [twin(v) for v in allcards]
        nominal = dict(
            root,
            ng=cal["priors"][k]["A0"][0],
            slope_per_THz=cal["priors"][k]["A0"][1],
            origin="nominal shared + fixed local",
        )
        for i, c in enumerate([root, dict(root, ng=root["ng"] + 0.01), nominal]):
            grid = np.linspace(1522, 1568, 513)
            v = add(k, [c], grid)
            if i == 0:
                for j in (12, 167, 333):
                    with mp.workdps(90):
                        v90 = ref(k, [c], grid[j], mp=True)
                    with mp.workdps(120):
                        v120 = ref(k, [c], grid[j], mp=True)
                        diff = float(abs(v120 - v90))
                        error = float(abs(v120 - complex(v[j, v.shape[1] // 2, 0])))
                        need(
                            diff < 1e-80 and error < 1e-12 + 1e-10 * abs(v120),
                            "PRECISION",
                        )
                        data["hp"].append(
                            dict(
                                kind=k,
                                index=j,
                                real=mp.nstr(v120.real, 38),
                                imag=mp.nstr(v120.imag, 38),
                                difference=diff,
                                error=error,
                            )
                        )
            x = target + np.array([-0.013, 0.0, 0.013])
            u = 0.241
            value, g = gradient(k, c, x, u)
            fd = []
            for h in (0.0001, 0.00005):
                vals = [
                    np.mean(
                        abs(evaluate(k, [c], x, u + delta)[0][:, v.shape[1] // 2, 0])
                        ** 2
                    )
                    for delta in (-h, h)
                ]
                fd.append(dict(values=vals, h=h))
            data["gradients"].append(
                dict(trim=u, card=c, nm=x, value=value, grad=g, fd=fd)
            )
        add(k, [dict(root, a=1.0)], np.linspace(1520, 1580, 61))
        for v in [0.85, 1.12]:
            add(
                k,
                [dict(root, length_um=root["length_um"] * v)],
                np.linspace(1530, 1565, 71),
            )
        for key, cs in [("nominal", [nominal]), ("point", [root]), ("set", allcards)]:
            data["designs"].append(design(k, cs, allcards, key, target))
    m, r = roots
    for k in ("double", "hybrid"):
        for i, center in enumerate([1528.0, 1540.0, 1554.0, 1570.0]):
            cs = [m, dict(m, length_um=70.0 + 10 * i) if k == "double" else r]
            grid = center + np.linspace(-0.06, 0.06, 31)
            u = [-0.6, 0.4, -0.9, 0.95][i]
            mat = add(k, cs, grid, u)
            target = 0.5 if i % 2 == 0 else 0.2
            data["cases"].append(
                dict(
                    kind=k,
                    index=i,
                    center=center,
                    minimum=target,
                    observed=float(min(abs(mat[:, 2, 0]) ** 2)),
                    meets=bool(np.min(abs(mat[:, 2, 0]) ** 2) >= target),
                )
            )
    save(out / "network.json.gz", data)
    saved = read(out / "network.json.gz")
    info = dict(
        max_error=verify(saved),
        matrix_entries=sum(x["meta"]["count"] for x in data["spectra"]),
        backend="filipsson_gunnar",
        ad_primal=6
        + sum(len(row["cards"]) * len(row["trace"]) for row in data["designs"]),
        endpoint_evaluations=24,
        networks=20,
        measured_design="MODEL_PARAMETERS_ONLY",
        cascades=data["cases"],
        hp_max=max(t["error"] for t in data["hp"]),
    )
    save(out / "verification.json", info)
    print("SAX", info["matrix_entries"], "max error", info["max_error"])
