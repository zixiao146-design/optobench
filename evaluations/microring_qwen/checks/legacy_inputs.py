"""Check the original canonical B input against every stored v0.3 request digest."""
from benchmarks.microring_v03.devices import devices
from benchmarks.microring_v03.lock import bound
from benchmarks.microring_v03.matrix import selection
from benchmarks.microring_v03.participant import Fitter
from benchmarks.microring_v03.protocol import replay
from benchmarks.microring_v03.settings import allocation, RUNS
from ..common import json_digest, read_json
from ..messages import payload


def check():
    seed=bound("external")
    verified=0
    for i,(cell,index) in enumerate(allocation("external")):
        trace=read_json(RUNS/f"external/{i:02d}-model_terminal.json")
        case=devices(seed,cell,index)[0]
        session=replay(case,trace["events"])
        request=payload(session.start,session.history,Fitter(session.start,selection()["rule"]),"B")
        assert len(trace["log"])==1
        if json_digest(request)!=trace["log"][0]["request_sha256"]:
            raise ValueError(f"original B request differs for H{i+1:02}")
        verified+=1
    print(f"{verified}/21 original v0.3 B requests match their SHA-256")


if __name__=="__main__":
    check()
