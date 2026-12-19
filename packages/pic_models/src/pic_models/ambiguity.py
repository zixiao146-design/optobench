"""Power-only branch fit and a separately declared coherent reading."""

import time
import numpy as np
from scipy.optimize import least_squares
from pic_core.physics import ring
from .source import save, require


def exercise(out):
    phi = np.linspace(-0.2, 0.2, 101)
    h = np.asarray(ring(phi, 0.96, 0.98))
    target = abs(h) ** 2
    rows = []
    for initial in [[0.947, 0.986], [0.986, 0.947]]:
        start = time.perf_counter()
        calls = 0

        def field(x):
            a, t = x
            z = np.exp(-1j * phi)
            return (t - a * z) / (1 - a * t * z)

        def residual(x):
            nonlocal calls
            calls += 1
            require(calls <= 500, "fit budget")
            return abs(field(x)) ** 2 - target

        result = least_squares(
            residual,
            initial,
            bounds=(0.9, 0.995),
            max_nfev=150,
            ftol=1e-13,
            xtol=1e-13,
            gtol=1e-13,
        )
        pred = field(result.x)
        rows.append(
            dict(
                initial=initial,
                bounds=[0.9, 0.995],
                seed=None,
                status=result.status,
                success=result.success,
                actual_calls=calls,
                scipy_nfev=result.nfev,
                seconds=time.perf_counter() - start,
                jacobian_singular=np.linalg.svd(result.jac, compute_uv=False).tolist(),
                fitted_at=result.x.tolist(),
                power_compatible=bool(np.max(abs(result.fun)) <= 1e-8),
                coherent_compatible=bool(abs(pred[50] - h[50]) <= 1e-8),
                sse=float(2 * result.cost),
                power=(abs(pred) ** 2).tolist(),
                real=pred.real.tolist(),
                imag=pred.imag.tolist(),
                residual=result.fun.tolist(),
            )
        )
    save(
        out / "ring.json",
        dict(
            dataset="SYNTHETIC_SAME_MODEL",
            level="SELF_CHECK",
            known_at=[0.96, 0.98],
            phi_rad=phi.tolist(),
            power_observed=target.tolist(),
            coherent_zero=[float(h[50].real), float(h[50].imag)],
            reference="known phase at bus",
            fits=rows,
        ),
    )
