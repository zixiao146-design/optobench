"""The public freeze commits a binding without opening any sealed instrument."""
import os
import secrets
import subprocess
from benchmarks.microring_v02.common import ROOT,file_digest,frozen_spec,json_digest,read_json,write_json
from .settings import BASE,BIND,HERE,allocation,gid

LOCK=HERE/"freeze.json"


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()


def files():
    paths=[*HERE.glob("*.py"),*sorted((HERE/"tests").glob("*.py")),ROOT/"examples/microring_v03.py",
           ROOT/"docs/v0.3/preregistration.md",ROOT/"docs/v0.3/protocol.md",ROOT/"docs/v0.3/data-card.md",
           ROOT/"benchmarks/microring_v02/freeze.json",
           *(HERE/"results/design"/f for f in ("selected.json","calibration-grid.csv","development-candidates.csv",
                                                "validation-candidates.csv","pilot.csv","measured-pilot.json"))]
    return {p.relative_to(ROOT).as_posix():file_digest(p) for p in sorted(paths)}


def commitment(binding):
    return {split:json_digest([gid(binding[split],c,i) for c,i in allocation(split)]) for split in binding}


def freeze():
    if LOCK.exists():
        audit()
        return read_json(LOCK)
    if git("status","--porcelain","--",*files()):
        raise RuntimeError("commit generators, analysis, preregistration and development choices before freezing")
    if git("merge-base",BASE,"HEAD")!=BASE:
        raise RuntimeError("wrong ancestor")
    BIND.mkdir(parents=True,exist_ok=True,mode=0o700)
    path=BIND/"assignment.json"
    if not path.exists():
        payload={s:secrets.randbits(128) for s in ("sealed","external")}
        with path.open("x") as stream:
            os.fchmod(stream.fileno(),0o600)
            import json
            json.dump(payload,stream)
    binding=read_json(path)
    summary={"protocol":"0.3","source_commit":git("rev-parse","HEAD"),"files":files(),
             "v02_sha256":json_digest(frozen_spec()),"mapping":commitment(binding),
             "binding_sha256":file_digest(path)}
    write_json(LOCK,summary)
    return summary


def audit(require_commit=False):
    spec=read_json(LOCK)
    if files()!=spec["files"] or json_digest(frozen_spec())!=spec["v02_sha256"]:
        raise ValueError("frozen implementation, historical dependency or selection differs")
    if require_commit:
        repo_path=LOCK.relative_to(ROOT).as_posix()
        if git("show","HEAD:"+repo_path)!=LOCK.read_text().strip():
            raise ValueError("commit the freeze before opening the sealed allocation")
    return spec


def bound(split):
    spec=audit(True)
    path=BIND/"assignment.json"
    if not path.is_file() or file_digest(path)!=spec["binding_sha256"]:
        raise ValueError(f"frozen private binding unavailable or mismatched: {path}")
    data=read_json(path)
    if commitment(data)!=spec["mapping"]:
        raise ValueError("sealed group mapping differs")
    return data[split]
