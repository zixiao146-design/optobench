"""Durable content-addressed run files, no implicit solver imports."""
import hashlib,json,gzip,os,tempfile,time,csv
from pathlib import Path
import numpy as np
def convert(v):
    if isinstance(v,np.ndarray):return v.tolist()
    if isinstance(v,np.generic):return v.item()
    if isinstance(v,Path):return str(v)
    raise TypeError(type(v))
def encode(x):
    return json.dumps(x,default=convert,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def digest(x):
    return hashlib.sha256(x if isinstance(x,bytes) else encode(x)).hexdigest()
def sha(p):return digest(Path(p).read_bytes())
def atomic(p,b,exclusive=False):
    p=Path(p)
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as tmp:
        tmp.write(b);tmp.flush();os.fsync(tmp.fileno())
    try:
        if exclusive:os.link(tmp.name,p)
        else:os.replace(tmp.name,p)
    finally:Path(tmp.name).unlink(missing_ok=True)
def save(p,x,exclusive=False):
    b=encode(x)+b'\n'
    atomic(p,gzip.compress(b,compresslevel=4,mtime=0) if str(p).endswith('.gz') else b,exclusive)
def read(p):
    b=Path(p).read_bytes()
    return json.loads(gzip.decompress(b) if str(p).endswith('.gz') else b)
def lines(p,rows):atomic(p,b''.join(encode(r)+b'\n' for r in rows))
def append(p,row):
    with Path(p).open('ab') as f:
        f.write(encode(row)+b'\n');f.flush();os.fsync(f.fileno())
def table(path,rows):
    from io import StringIO
    h=StringIO()
    writer=csv.DictWriter(h,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n')
    writer.writeheader()
    for r in rows:writer.writerow({k:encode(v).decode() if isinstance(v,(list,dict,np.ndarray)) else v for k,v in r.items()})
    atomic(path,h.getvalue().encode())
def need(x,why):
    if not x: raise ValueError(why)
