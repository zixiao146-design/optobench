from pic_models.rev1.engine import execute
from pic_models.rev1.experiment import *

folder = A / "dev"
states = bank("dev")
binding = dict(protocol=VERSION, source=source(), states=digest(states))
save(A / "development.json", binding, True)
start = time.monotonic()
rows = execute(folder, "dev", states, agenda("dev"), digest(binding))
from collections import Counter

print(Counter((v["actor"], v["state"]) for v in rows), time.monotonic() - start)
