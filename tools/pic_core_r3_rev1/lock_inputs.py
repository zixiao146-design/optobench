"""Pre-register D4 and D5 after dev and before the 42-device retrospective execution."""
from pic_models.rev1 import A,OLD
from pic_models.rev1.retrospective import LIMIT
from pic_models.rev1.cascade import code
from pic_models.r3.io import sha,read,save
from pic_models.rev1 import retrospective
from pathlib import Path
cal=read(OLD/'real/preflight/calibration.json')
m={str(p.relative_to(A)):sha(p) for p in sorted((A/'specs').rglob('*.json'))}
v=dict(retrospective=sha(Path(retrospective.__file__)),limit=LIMIT,scope='seen, retrospective only',specs=m,implementation=code(),witness=sha(A/'cascade/judge.json'),selection='historical holdout + SPECTRUM only, no repeat',n=42,prepaid=256,prior=sha(OLD/'real/preflight/calibration.json'),shared_cost_R3=dict(states=sum(i['evaluations'] for i in cal['runs'].values()),samples=sum(i['samples'] for i in cal['runs'].values()),seconds=sum(i['seconds'] for i in cal['runs'].values())))
save(A/'inputs.json',v,True)
