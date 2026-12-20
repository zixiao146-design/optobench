"""Production only. The released CLI never calls this entry or requests another reply."""

from pic_models.rev1.experiment import *
from pic_models.rev1.engine import execute
import argparse

cmd = argparse.ArgumentParser()
cmd.add_argument("mode", choices=["start", "resume"])
args = cmd.parse_args()
folder = A / "formal"
need(folder.exists() == (args.mode == "resume"), "fresh/resume")
dev = len(list((A / "dev/requests").glob("*.request.json.gz")))
need(dev == 72 and dev + 576 <= 800, "PREVIOUSLY_RESERVED")
states = check()
rows = execute(
    folder, "formal", states, agenda("formal"), digest(read(A / "freeze.json"))
)
lines(A / "run_manifest.jsonl", rows)
print("committed tasks", len(rows))
