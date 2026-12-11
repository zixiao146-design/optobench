"""Fetch and authenticate selected stored ZIP members, without extracting other experiments."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import struct
from urllib.request import Request,urlopen
import zlib
from .acquire import HERE,STATE,atomic

def member(row):
    dest=STATE/"members"/row["source"]/row["member"]
    if dest.exists() and len(dest.read_bytes())==row["bytes"] and zlib.crc32(dest.read_bytes())==row["crc32"]:
        return
    dest.parent.mkdir(parents=True,exist_ok=True)
    start=row["offset"]; end=start+30+len(row["member"].encode())+row["compressed"]+512
    url=row["url"]+"?optomember="+str(start)
    req=Request(url,headers={"Range":f"bytes={start}-{end}"})
    with urlopen(req,timeout=150) as f:
        if f.status!=206 or not f.headers["Content-Range"].startswith(f"bytes {start}-"):
            raise ValueError("incorrect member offset")
        data=f.read()
    if data[:4]!=b"PK\x03\x04": raise ValueError("bad local ZIP header")
    n,e=struct.unpack_from("<HH",data,26); j=30+n+e
    raw=zlib.decompress(data[j:j+row["compressed"]],-15)
    if len(raw)!=row["bytes"] or zlib.crc32(raw)!=row["crc32"]: raise ValueError("member CRC mismatch")
    tmp=dest.with_suffix(".part");tmp.write_bytes(raw);tmp.replace(dest)

def selected(verify=False):
    rows=json.loads((HERE/"members.json").read_text())
    if not verify:
        with ThreadPoolExecutor(4) as pool:list(pool.map(member,rows))
    out=[]
    for row in rows:
        path=STATE/"members"/row["source"]/row["member"]
        raw=path.read_bytes()
        if len(raw)!=row["bytes"] or zlib.crc32(raw)!=row["crc32"]: raise ValueError("member verification failed")
        dig=hashlib.sha256(raw).hexdigest()
        if "sha256" in row and row["sha256"]!=dig: raise ValueError("member digest failed")
        out.append({**row,"sha256":dig})
    return out
