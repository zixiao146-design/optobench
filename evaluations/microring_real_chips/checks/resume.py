"""Exercise a real interrupted run once, then resume every remaining frozen request."""
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from ..acquire import STATE,atomic
from ..__main__ import RUNS,sha

def main():
    logs=STATE/"logs";logs.mkdir(exist_ok=True)
    command=[sys.executable,"-m","evaluations.microring_real_chips","run"]
    start=time.monotonic();flag=logs/"interrupt.json"
    if not flag.exists():
        if list(RUNS.glob("*/group.json")):raise ValueError("interrupt fixture must start before committed real shards")
        with (logs/"interrupt.log").open("w") as log:
            p=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT)
            while p.poll() is None and not list(RUNS.glob("*/group.json")):time.sleep(.2)
            if p.poll() is None:p.send_signal(signal.SIGTERM)
            code=p.wait()
        if code!=130:raise ValueError(f"expected graceful signal exit 130, got {code}")
        before={str(path.relative_to(RUNS)):sha(path) for path in sorted(RUNS.glob("*/*.json"))}
        atomic(flag,{"exit":code,"prefix":before,"seconds":round(time.monotonic()-start,3)})
    record=json.loads(flag.read_text())
    with (logs/"run.log").open("a") as log:
        subprocess.run(command,check=True,stdout=log,stderr=subprocess.STDOUT)
    for k,h in record["prefix"].items():
        if sha(RUNS/k)!=h:raise ValueError("resampling after interruption "+k)
    report={"interrupted_exit":record["exit"],"resumed_exit":0,"prefix_files":len(record["prefix"]),
            "prefix_identical":True,"total_groups":len(list(RUNS.glob("*/group.json"))),
            "seconds_including_resume":round(time.monotonic()-start,3)}
    atomic(logs/"resume.json",report);print(json.dumps(report))
if __name__=="__main__":main()
