"""Context-only retest on fresh groups. The frozen main simulation stays in its own run."""

import json
import secrets
import time

from benchmarks.microring_v02 import external
from benchmarks.microring_v02.common import CONFIG, PUBLIC, ROOT, STATE, file_digest, frozen_spec, json_digest, read_json, write_json
from benchmarks.microring_v02.grade import grade
from benchmarks.microring_v02.protocol import perform,replay
from benchmarks.microring_v02.report import csv_publish
from benchmarks.microring_v02.simulate import cases_for_group,oracle

VERSION="v0.2-ollama-context-r1"
MANIFEST=ROOT/"docs/v0.2/model-context-retest.json"
OUT=PUBLIC/"external-context-retest"
JUDGE=STATE/"private"/"external-context-retest"


def main():
    frozen_spec()
    model=external.installed()
    if model is None or model["digest"]!=CONFIG["external_model"]["digest"]:
        raise RuntimeError("expected local model is unavailable")
    original=external.api

    def longer(path,body=None):
        if path=="/api/chat":
            body={**body,"options":{**body["options"],"num_ctx":8192}}
        return original(path,body)

    external.api=longer
    seed_path=JUDGE/"seed.json"
    manifest_hash=file_digest(MANIFEST)
    if seed_path.exists():
        stored=read_json(seed_path)
        if stored["manifest"]!=manifest_hash:
            raise ValueError("retest seed belongs to another manifest")
        seed=stored["seed"]
    else:
        seed=secrets.randbits(62)
        write_json(seed_path,{"manifest":manifest_hash,"seed":seed},private=True)
    wall=time.monotonic()
    collected=[]
    for cell in range(12):
        saved=JUDGE/f"unit-{cell:02d}.json"
        if saved.exists():
            collected.extend(read_json(saved))
            continue
        case=cases_for_group(seed,cell*9+1,9)[0]
        budget=CONFIG["budgets"][cell%4]
        reference=oracle(case)
        common={"unit":f"r1-{cell+1:02d}","mechanism":case.truth["mechanism"],
                "difficulty":case.truth["difficulty"],"budget":budget}
        group=[]
        for method in ("initial","fixed","eig","joint","menu"):
            s=perform(case,budget,method)
            group.append({**common,"method":method,"status":"ok",**grade(replay(case,s.events),reference)})
        for active in (False,True):
            name="local_active" if active else "local_fixed"
            started=time.monotonic()
            try:
                session,calls=external.participant(case,budget,active)
                score=grade(replay(case,session.events),reference)
                group.append({**common,"method":name,"status":"ok","seconds":round(time.monotonic()-started,3),
                              "calls":len(calls),**score})
                write_json(JUDGE/f"trace-{cell:02d}-{name}.json",{"events":session.events,"calls":calls},private=True)
            except (OSError,ValueError,KeyError) as error:
                group.append({**common,"method":name,"status":"failed","error":str(error),
                              "seconds":round(time.monotonic()-started,3)})
        write_json(saved,group,private=True)
        collected.extend(group)
        print(f"{VERSION}: {cell+1}/12",flush=True)
    csv_publish(OUT/"scores.csv",collected)
    model_rows=[row for row in collected if row["method"].startswith("local_")]
    result={"version":VERSION,"frozen_supplement_sha256":manifest_hash,"seed_commitment":json_digest([seed,VERSION]),
            "model":model["name"],"digest":model["digest"],"quantization":model["details"]["quantization_level"],
            "temperature":0,"requested_model_seed":1107,"num_ctx":8192,"groups":12,
            "model_attempts":len(model_rows),"model_successes":sum(r["status"]=="ok" for r in model_rows),
            "wall_seconds":round(time.monotonic()-wall,3)}
    write_json(OUT/"manifest.json",result)
    print(json.dumps(result,ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
