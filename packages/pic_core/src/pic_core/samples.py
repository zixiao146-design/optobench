"""Declared demonstration values. No process or measurement claims."""

from copy import deepcopy

MATERIAL = {"lambda0_m": 1.55e-6, "n0": 2.4, "ng0": 4.2}
RING = {
    "model": "ring",
    "version": "1.0.0",
    "mode": "TE0",
    "parameters": dict(MATERIAL, length_m=62e-6, alpha_power_per_m=1350.0, K=0.09),
    "sweep": {"kind": "wavelength", "unit": "nm", "values": [i / 10 for i in range(15450, 15551)]},
    "requested_ports": ["through"],
    "observables": ["complex", "power"],
}
MZI = {
    "model": "sax_mzi",
    "version": "1.0.0",
    "mode": "TE0",
    "parameters": dict(
        MATERIAL, length1_m=55e-6, alpha1_per_m=1500.0, length2_m=56.2e-6, alpha2_per_m=3000.0
    ),
    "sweep": {"kind": "wavelength", "unit": "nm", "values": [1530, 1540, 1550, 1560, 1570]},
    "requested_ports": ["in0", "in1", "out0", "out1"],
    "observables": ["complex", "power"],
}
OUTSIDE = deepcopy(RING)
OUTSIDE["sweep"]["values"] = [1600.0]
