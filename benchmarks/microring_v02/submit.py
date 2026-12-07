"""Collect an external JSONL dialogue and grade it without any participant imports."""

import json
import os
from pathlib import Path
import queue
import subprocess
import threading

from .common import STATE, encode, read_json, write_json
from .grade import grade
from .protocol import Session, replay
from .simulate import cases_for_group, oracle


def demo():
    return cases_for_group(25110713,1,32)[0]


def collect(command,budget,destination,timeout):
    case=demo()
    private=STATE/"submissions"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    session=Session(case,budget)
    destination.parent.mkdir(parents=True,exist_ok=True)
    if destination.exists():
        raise FileExistsError(f"submission already exists: {destination}")
    destination=destination.absolute()
    channel=queue.Queue()

    def receive(stream):
        while line:=stream.readline(384*1024+1):
            channel.put(line)
        channel.put(None)

    with (private/f"{session.uid}.jsonl").open("x",encoding="utf-8",buffering=1) as log:
        os.fchmod(log.fileno(),0o600)
        with subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              text=True,encoding="utf-8") as proc:
            reader=threading.Thread(target=receive,args=(proc.stdout,),daemon=True)
            reader.start()

            def send(message):
                line=encode(message)+"\n"
                log.write(line)
                proc.stdin.write(line)
                proc.stdin.flush()

            send(session.start)
            for _ in range(32):
                try:
                    line=channel.get(timeout=timeout)
                except queue.Empty as error:
                    proc.kill()
                    raise TimeoutError("participant reply timeout") from error
                if line is None or len(line)>384*1024:
                    raise ValueError("participant disconnected or exceeded documented line length")
                message=json.loads(line)
                log.write(encode(message)+"\n")
                log.flush()
                os.fsync(log.fileno())
                response=session.exchange(message)
                send(response)
                if response["type"]=="accepted":
                    proc.stdin.close()
                    if proc.wait(timeout=timeout):
                        raise RuntimeError("participant failed after sending final answer")
                    break
            else:
                proc.kill()
                raise RuntimeError("session did not terminate")
    destination.write_text("".join(encode(event)+"\n" for event in session.events),encoding="utf-8")
    write_json(private/f"{session.uid}.json",{"ordinal":1,"seed":25110713,"per_cell":32},private=True)
    return {"submission":str(destination),"events":len(session.events),"case_id":session.uid}


def score_submission(path,published_demo):
    events=[json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    signature=events[0]["case_id"]
    if any(x not in "0123456789abcdef" for x in signature) or not 16<=len(signature)<=40:
        raise ValueError("invalid case id")
    if published_demo:
        case=demo()
    else:
        binding=read_json(STATE/"submissions"/f"{signature}.json")
        case=cases_for_group(binding["seed"],binding["ordinal"],binding["per_cell"])[0]
    return grade(replay(case,events),oracle(case))
