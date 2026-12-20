from pic_models.rev1.experiment import *
from pic_models.rev1.engine import execute
import subprocess

out = A / "interruption"
if len(sys.argv) > 1:
    s = bank("recovery")
    execute(out, "recovery", s, agenda("recovery")[:12], digest(s), int(sys.argv[1]))
else:
    need(not out.exists(), "FRESH")
    run = lambda i: subprocess.run([sys.executable, __file__, str(i)]).returncode
    need(run(3) == 73, "STOP")
    files = {x.name: sha(x) for x in (out / "shards").glob("*.gz")}
    need(len(files) == 3 and run(0) == 0, "RESUME")
    need(all(h == sha(out / "shards" / k) for k, h in files.items()), "REUSED")
    need(len((out / "events.jsonl").read_text().splitlines()) == 24, "LEDGER")
    save(out / "evidence.json", dict(exit=73, resumed=0, original=files, count=12))
