"""Resume public downloads. A completed object is promoted only after validating its checksums."""
import concurrent.futures as futures
import hashlib
import json
import os
from pathlib import Path
import subprocess
from .ranges import transfer
import zipfile

HERE = Path(__file__).resolve().parent
STATE = Path(os.getenv("OPTO_REAL_STATE", ".optobench-real-chips")).resolve()
SOURCES = json.loads((HERE / "sources.json").read_text())
DEFAULT = [s for s in SOURCES if s != "5082267"]  # same experiment, alternate RAR

def hashes(path):
    sums = [hashlib.md5(), hashlib.sha256()]
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 << 20), b""):
            for h in sums:
                h.update(chunk)
    return dict(bytes=path.stat().st_size, md5=sums[0].hexdigest(), sha256=sums[1].hexdigest())

def atomic(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    tmp.replace(path)

def archive(key):
    return STATE / "raw" / key / SOURCES[key]["files"][0]["name"]

def fetch(key, verify=False):
    spec = SOURCES[key]["files"][0]
    dest = archive(key)
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    if not dest.exists() and not verify and spec.get("bytes",0) > (1<<30):
        transfer(spec["url"], part, spec["bytes"])
    elif not dest.exists() and not verify:
        subprocess.run(["curl", "--fail", "-LsS", "--retry", "3", "--retry-delay", "2",
                        "--connect-timeout", "18", "--speed-limit", "1024", "--speed-time", "65",
                        "-C", "-", "-o", str(part), spec["url"]], check=True)
    path = dest if dest.exists() else part
    record = hashes(path)
    for k in ("md5", "bytes", "sha256"):
        if k in spec and record[k] != spec[k]:
            raise ValueError(f"{key} {k} mismatch")
    if not verify:
        if path != dest:
            path.replace(dest)
        atomic(STATE / "metadata" / (key + "-hashes.json"), record)
    return key, record

def download(keys=None, verify=False):
    keys = keys or DEFAULT
    with futures.ThreadPoolExecutor(max_workers=min(len(keys),6)) as pool:
        jobs = {pool.submit(fetch, key, verify): key for key in keys}
        errors = []
        for job in futures.as_completed(jobs):
            try:
                print(*job.result(), flush=True)
            except Exception as exc:
                errors.append(f"{jobs[job]} {exc!r}")
                print(errors[-1], flush=True)
    if errors:
        raise RuntimeError(errors)

def inventory(keys=None):
    rows = []
    for key in keys or DEFAULT:
        with zipfile.ZipFile(archive(key)) as z:
            for f in z.infolist():
                if not f.is_dir():
                    rows.append(dict(source=key, member=f.filename, bytes=f.file_size, crc32=f"{f.CRC:08x}"))
    return rows
