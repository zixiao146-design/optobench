"""Allocation, stable sequence enumeration and versioned paths."""
from itertools import permutations
from pathlib import Path
import os
from benchmarks.microring_v02.common import ROOT, CONFIG, json_digest

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("OPTOBENCH_V03_RESULTS", HERE/"results")).resolve()
STATE = Path(os.environ.get("OPTOBENCH_V03_STATE", ROOT/".optobench-v03")).resolve()
BIND = Path(os.environ.get("OPTOBENCH_V03_BINDINGS", STATE/"bindings")).resolve()
RUNS = Path(os.environ.get("OPTOBENCH_V03_RUNS", STATE/"runs")).resolve()
BUDGETS = tuple(range(5))
ACTIONS = ("phase_near","reference","phase_wing","power_detail")
COST = {a: CONFIG["actions"][a]["cost"] for a in ACTIONS}
MODES = ("spectrum","known","shared","independent")
LEVELS = ("low","mid","high")
PROTOCOL = "optobench.microring/0.3"
BASE = "752efda7fbfa96b96d014420f103f67e2bdf45da"
SIZES = {"pilot":2,"smoke":2,"development":32,"validation":16,"calibration":24,"sealed":64,"external":1}
SEEDS = {"pilot":700311,"smoke":700312,"development":700313,"validation":700314,"calibration":700315}
METHODS = ("initial","menu","expert","near","fixed","preset","cheap","cheap_preset","opening","opening_preset","eig","always_dual")


def strata():
    for mech in ("S1","S2","S3","S4"):
        for level in LEVELS:
            for mode in MODES if mech=="S3" else ("spectrum",):
                yield (mech,level,mode)


def allocation(split):
    if split=="external":
        return [(cell,5+j) for j,cell in enumerate(strata())]
    return [(cell,i) for cell in strata() for i in range(SIZES[split] * (
        2 if cell[:2]==("S2","high") and split!="external" else 1))]


def weight(cell):
    return 1/(48 if cell[0]=="S3" else 12)


def sequences(budget):
    return [seq for k in range(len(ACTIONS)+1) for seq in permutations(ACTIONS,k)
            if sum(COST[a] for a in seq)<=budget]


def gid(seed,cell,index):
    return json_digest(["v03/group",seed,cell,index])[:24]
