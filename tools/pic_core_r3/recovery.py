import sys, os
from pic_models.r3.engine import *

a = Path("artifacts/pic_core_r3")
cal = read(a / "real/preflight/calibration.json")
rows = list(schedule("dev"))[:12]
res = execute(a / "pilot/recovery", "dev", cal, rows, "recovery-v1", int(sys.argv[1]))
print(len(res))
