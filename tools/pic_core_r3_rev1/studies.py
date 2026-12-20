from pic_models.rev1.retrospective import perform
from pic_models.rev1.cascade import *
from pic_models.rev1 import A
from pathlib import Path
v=read(A/'inputs.json')
need(v['implementation']==code() and sha(A/'cascade/judge.json')==v['witness'],'LOCK')
for path,hash_ in v['specs'].items():
    if '/new/' not in path:continue
    need(sha(A/path)==hash_,'INPUT')
    q=read(A/path)
    out=A/'cascade/new'/Path(path).stem
    if (out/'verification.json').is_file():replay(out,q)
    else:pipeline(q,out)
perform('holdout',A/'retrospective_baselines')
