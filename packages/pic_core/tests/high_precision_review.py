"""独立审计附件 high_precision_review.py 的 reference 函数。只供小样本验收。
原文件 SHA256 706bdf11f0bbc56c6122f5f351256f4bc09ad39d0c43adb5ec2a3b99f29af278
"""

import mpmath as mp


def reference(case, dps):
    result = case["result"]
    norm = result["provenance"]["normalized"]
    p = norm["parameters"]
    with mp.workdps(dps):
        f = mp.mpf
        ans = []
        if case["request"]["model"] == "ring_phase":
            for xx in norm["sweep"]["values"]:
                z = f(p["a"]) * mp.exp(-1j * f(xx))
                ans.append((f(p["t"]) - z) / (1 - f(p["t"]) * z))
        else:
            L, alpha = f(p["length_m"]), f(p["alpha_power_per_m"])
            n0, ng0, l0 = f(p["n0"]), f(p["ng0"]), f(p["lambda0_m"])
            for ll in norm["sweep"]["values"]:
                wl = f(ll)
                # Algebraically distinct beta expression; arithmetic is 90/120 dp.
                beta = 2 * mp.pi * (ng0 / wl + (n0 - ng0) / l0)
                z = mp.exp((-alpha / 2 - 1j * beta) * L)
                ans.append((f(p["t"]) - z) / (1 - f(p["t"]) * z))
        return [(mp.nstr(mp.re(z), dps), mp.nstr(mp.im(z), dps)) for z in ans]
