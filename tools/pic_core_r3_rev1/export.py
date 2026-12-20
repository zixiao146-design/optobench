"""Export only the canonical public R3 states, from the verified R3 archive."""
import sys,platform,os,json,datetime,hashlib,zipfile
from pathlib import Path
base=Path(os.environ['PIC_R3_RELEASE_ROOT']).resolve()
a=base/'artifacts/pic_core_r3'
dest=Path('artifacts/pic_core_r3_rev1/legacy')
source=base/'packages/pic_models/src'
sys.path.insert(0,str(source))
from pic_models.r3 import judge
from pic_models.r3.io import digest,read,save,sha,need,encode,atomic
from pic_models.r3.run import plan
import numpy as np
assert Path(judge.__file__).is_relative_to(source)
sums=base/'SHA256SUMS.txt'
for entry in sums.read_text().splitlines():
 h,k=entry.split('  ',1);need(sha(base/k)==h,'ORIGINAL '+k)
need(plan(a)==read(a/'freeze.json'),'FREEZE')
snap=read('artifacts/pic_core_r3_rev1/audit/release_audit.json')
need(all(e['matches'] for e in snap['archives'].values()),'ZIP')
states={}
cal=read(a/'real/preflight/calibration.json')
for line in (a/'formal/manifest.jsonl').read_text().splitlines():
 m=json.loads(line);path=a/'formal/shards'/(m['key']+'.gz')
 need(sha(path)==m['sha256'],'ORIGINAL')
 r=read(path);g=m['group']
 if g not in states:
  p,h=judge.synth(m,cal)
  states[g]=dict(public=p,latent=h,keys={},hidden_hash=digest(h))
 state=states[g]
 need(state['public']==r['public'] and state['hidden_hash']==r['hidden_hash'],'DEVICE')
 state['keys'][r['key']]=m['sha256']
need(len(states)==256 and sum(len(x['keys']) for x in states.values())==3984,'COVERAGE')
dest.mkdir(exist_ok=False)
atomic(dest/'original.sha256',sums.read_bytes())
save(dest/'states.json.gz',states)
meta=dict(generated=datetime.datetime.now().astimezone().isoformat(),created_by="R3-rev1, retrospective recovery, never a contemporaneous R3 artifact",system=platform.platform(),python=sys.version,numpy=np.__version__,protocol='OB-PIC-3.0',manifest=sha(sums),commit=read(base/'release.json')['commit'],freeze=sha(a/'freeze.json'),calibration=sha(a/'real/preflight/calibration.json'),generator=sha(Path(judge.__file__)),archives=snap['archives'],original_wheel=snap['wheel']['sha256'],states=sha(dest/'states.json.gz'),matched=3984,groups=256,exporter=sha(Path(__file__)))
save(dest/'binding.json',meta)
print(sha(dest/'binding.json'))
