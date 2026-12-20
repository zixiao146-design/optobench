import json, sys, datetime, os
from pathlib import Path
from pic_models.r3.io import save, append

a = Path("artifacts/pic_core_r3_rev1")
at = datetime.datetime.now().astimezone().isoformat()
n = sum(1 for q in a.rglob("*.request.json.gz"))
row = dict(stage=sys.argv[1], time=at, requests_so_far=n, **json.loads(sys.argv[2]))
append(a / "costs.jsonl", row)
save(
    a / "progress.json",
    dict(
        row,
        base="97afa3bd4cd561124773a2774ef4872a363a83bd",
        started="2026-12-20T11:58:47+08:00",
        protocol="OB-PIC-3.1",
        remaining_requests=800 - n,
        external_download_bytes=0,
    ),
)
