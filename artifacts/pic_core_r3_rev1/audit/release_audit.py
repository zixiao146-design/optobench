"""Read-only release identity and documented numeric-replay preconditions.

No original records or validators are edited. A failing identity check remains
a failure; independently recomputed physical quantities are reported separately.
"""
from pathlib import Path
import collections, gzip, hashlib, importlib.metadata, json, os, platform, sys, zipfile
import numpy as np

BASE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('PIC_R3_RELEASE_ROOT',str(BASE / 'source/OptoBench-PIC-Core-R3'))).expanduser()
ART = ROOT / 'artifacts/pic_core_r3'
UPLOAD = Path(os.environ.get('PIC_R3_ARCHIVE_DIR',str(BASE.parent / 'upload'))).expanduser()
sys.path.insert(0, str(ROOT / 'packages/pic_models/src'))
from pic_models.r3.judge import synth, measurements
from pic_models.r3.io import digest
from pic_models.r3.run import plan

def sha(b):
    return hashlib.sha256(b).hexdigest()

def read(p):
    b = p.read_bytes()
    return json.loads(gzip.decompress(b) if p.suffix == '.gz' else b)

report = {'environment': {'python':sys.version,'platform':platform.platform(),
                         'numpy':np.__version__,
                         'scipy':importlib.metadata.version('scipy')},
          'scope':'read-only artifact identity and numeric-component checks; no macOS fresh claim'}
expected = {
    'OptoBench-PIC-Core-R3-97afa3bd4.zip':'46b63ea99b9fe63c4140ac3a1d29fda648881c3cb87a7233ba5102cab6f60586',
    'OptoBench-PIC-Core-R3-97afa3bd4-evidence.zip':'05c9f41cf951602a798ccdaa51efe49b82f40ee86610f74a6a5baf276992d736',
    'OptoBench-PIC-Core-R1-rev1-wheels-macos-arm64-cp313-89fd9ac29(1).zip':'65045d3213c5f26023810b5294405957e038268a01415b3fa08fbd3e4d93f9d0'}
def archive_path(name):
    p=UPLOAD/name
    return p if p.exists() else UPLOAD/name.replace('(1).zip','.zip')
report['archives'] = {name:{'sha256':sha(archive_path(name).read_bytes()),'matches':sha(archive_path(name).read_bytes())==h} for name,h in expected.items()}
manifest = []
for line in (ROOT/'SHA256SUMS.txt').read_text().splitlines():
    h, name = line.split('  ',1)
    p = ROOT/name
    if not p.resolve().is_relative_to(ROOT.resolve()):raise ValueError(name)
    manifest.append({'name':name,'match':sha(p.read_bytes())==h})
report['release_manifest'] = {'count':len(manifest),'mismatches':[r for r in manifest if not r['match']]}
dep = archive_path('OptoBench-PIC-Core-R1-rev1-wheels-macos-arm64-cp313-89fd9ac29(1).zip')
with zipfile.ZipFile(dep) as z:
    prefix='PIC-Core-R1-rev1-wheels-macos-arm64-cp313/'
    checked=[]
    for line in z.read(prefix+'SHA256SUMS.txt').decode().splitlines():
        h,name=line.split('  ',1)
        checked.append({'name':name,'match':sha(z.read(prefix+name))==h})
report['dependency_manifest']={'count':len(checked),'mismatches':[r for r in checked if not r['match']]}
wheel=ART/'wheels/pic_models-3.0.0-py3-none-any.whl'
with zipfile.ZipFile(wheel) as z:
    package=[n for n in z.namelist() if n.startswith('pic_models/') and not n.endswith('/')]
    report['wheel']={'sha256':sha(wheel.read_bytes()),'source_files':len(package),
        'mismatches':[n for n in package if z.read(n)!=(ROOT/'packages/pic_models/src'/n).read_bytes()]}
report['freeze_bindings_match']=plan(ART)==read(ART/'freeze.json')
rows=[json.loads(s) for s in (ART/'formal/manifest.jsonl').read_text().splitlines()]
report['formal_archive_identity']={'count':len(rows),'mismatches':[]}
cal=read(ART/'real/preflight/calibration.json')
groups={}
states=collections.Counter()
for m in rows:
    p=ART/'formal/shards'/(m['key']+'.gz')
    if sha(p.read_bytes())!=m['sha256']:report['formal_archive_identity']['mismatches'].append(m['key'])
    r=read(p);states[r['score']['state']]+=1
    groups.setdefault(r['run']['group'],r)
report['states']=dict(states)
same=0;differences=[]
max_obs=0.0
for g,r in groups.items():
    public,hidden=synth(r['run'],cal)
    h=digest(hidden)
    same+=int(h==r['hidden_hash'])
    d=0.0
    for op,ids,observed in r['calls']:
        if op=='buy':
            err=float(np.max(abs(np.asarray(observed)-measurements(public,hidden,ids))))
            d=max(d,err);max_obs=max(max_obs,err)
    if h!=r['hidden_hash']:
        differences.append({'group':g,'key':r['key'],'archived_hidden_sha256':r['hidden_hash'],
                            'regenerated_hidden_sha256':h,'max_observation_difference':d})
report['regenerated_hidden_identity']={'groups':len(groups),'exact_matches':same,
    'nonmatching_groups':len(differences),'max_observation_difference':max_obs,
    'examples':differences[:3],
    'interpretation':'Strict identity regeneration fails on this Linux environment. Original archive bytes are unchanged; numeric-only CLI stops with DEVICE. Exact source of platform difference not isolated.'}
report['outer_final_receipt_attached']=any('R3-97afa3bd4.receipt.json'==p.name for p in UPLOAD.iterdir())
(BASE/'release_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
