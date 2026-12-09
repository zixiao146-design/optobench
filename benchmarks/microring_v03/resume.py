"""Interrupt an actual subprocess after its first atomic rename, then compare shards."""
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from benchmarks.microring_v02.common import file_digest,write_json
from .settings import STATE,OUT


def trial():
    STATE.mkdir(parents=True,exist_ok=True)
    root=Path(tempfile.mkdtemp(prefix="interrupt-",dir=STATE))
    cmd=[sys.executable,"-m","benchmarks.microring_v03","_shards","--workers","1"]
    env={**os.environ,"OPTOBENCH_V03_RUNS":str(root/"interrupted")}
    p=subprocess.Popen(cmd,env=env,start_new_session=True,stdout=subprocess.DEVNULL)
    parts=lambda name:sorted((root/name).glob("*/part-*.jsonl.gz"))
    while not parts("interrupted") and p.poll() is None:
        time.sleep(.01)
    if p.poll() is not None:
        raise RuntimeError("trial did not interrupt an active run")
    os.killpg(p.pid,signal.SIGTERM)
    code=p.wait(timeout=10)
    saved={p.name:file_digest(p) for p in parts("interrupted")}
    subprocess.run(cmd,env=env,check=True)
    subprocess.run(cmd,env={**env,"OPTOBENCH_V03_RUNS":str(root/"control")},check=True)
    def hashes(name):
        return {p.name:file_digest(p) for p in parts(name)}
    restored,control=hashes("interrupted"),hashes("control")
    if restored!=control or not saved.items()<=restored.items() or not 0<len(saved)<len(restored) or code!=-15:
        raise ValueError("interrupted and complete outputs disagree")
    report={"signal":"SIGTERM","exit":code,"completed_before_signal":len(saved),
            "resumed_shards":len(restored)-len(saved),"byte_identical_shards":len(restored),"groups":44}
    write_json(OUT/"resume.json",report)
    return report
