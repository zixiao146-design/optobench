"""Judge host for isolated stdin/stdout participants and independent scoring."""
import json
import os
from pathlib import Path
import queue
import re
import secrets
import subprocess
import tempfile
import threading
from benchmarks.microring_v02.common import encode,read_json,write_json
from .devices import devices
from .judge import score
from .lock import bound
from .protocol import Session,replay
from .settings import STATE,allocation


def fixture(name):
    return devices(330851,("S1","low","spectrum"),1 if name=="paid" else 0)[0]


def collect(command,budget,out,fixture_name):
    if out.exists():
        raise FileExistsError(out)
    if fixture_name=="sealed":
        seed=bound("sealed")
        cell,index=secrets.choice(allocation("sealed"))
        cases=devices(seed,cell,index)
        item=secrets.randbelow(len(cases))
        case=cases[item]
        private={"cell":cell,"index":index,"item":item}
    else:
        case=fixture(fixture_name)
        private={"fixture":fixture_name}
    private["budget"]=budget
    stage=STATE/"submissions"
    stage.mkdir(parents=True,exist_ok=True,mode=0o700)
    inbox=queue.Queue()
    def read(stream):
        while line:=stream.readline(393217):
            inbox.put(line)
            if len(line)>393216:
                break
        inbox.put(None)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as cwd, tempfile.TemporaryFile(mode="w+",encoding="utf8") as journal:
        s=Session(case,budget,journal=journal)
        env={k:v for k,v in os.environ.items() if k in ("PATH","LANG","LC_ALL","SYSTEMROOT")}
        with subprocess.Popen(command,cwd=cwd,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              text=True,encoding="utf8") as proc:
            try:
                threading.Thread(target=read,args=(proc.stdout,),daemon=True).start()
                def send(msg):
                    proc.stdin.write(encode(msg)+"\n")
                    proc.stdin.flush()
                send(s.start)
                for _ in range(32):
                    line=inbox.get(timeout=40)
                    if line is None or len(line)>393216:
                        raise ValueError("disconnected or oversized JSONL")
                    response=s.exchange(json.loads(line))
                    send(response)
                    if response["type"]=="accepted":
                        break
                else:
                    raise ValueError("request limit")
                proc.stdin.close()
                if proc.wait(timeout=10)!=0:
                    raise ValueError("participant process failed")
            finally:
                if proc.poll() is None:
                    proc.kill()
        write_json(stage/(s.uid+".json"),private,private=True)
        with out.open("x",encoding="utf8") as stream:
            stream.writelines(encode(e)+"\n" for e in s.events)
    return {"events":len(s.events),"cost":s.spent,"case_id":s.uid}


def read_score(file,fixture_name=None):
    events=[json.loads(line) for line in file.read_text().splitlines()]
    uid=events[0]["case_id"]
    if not isinstance(uid,str) or not re.fullmatch("[a-f0-9]{32}",uid):
        raise ValueError("invalid session identifier")
    binding={"fixture":fixture_name,"budget":2} if fixture_name else read_json(STATE/"submissions"/(uid+".json"))
    if events[0]["budget"]!=binding["budget"]:
        raise ValueError("opening budget differs from binding")
    if "fixture" in binding:
        case=fixture(binding["fixture"])
    else:
        case=devices(bound("sealed"),tuple(binding["cell"]),binding["index"])[binding["item"]]
    return score(replay(case,events))
