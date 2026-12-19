"""Single-session protocol-only solver client. No OptoBench or local data imports."""

import json
import sys

q = json.loads(sys.stdin.readline())
task = q["task"]
if task == "predict":
    action = dict(op="forward", **q["required"])
elif task == "diagnose":
    action = dict(op="test")
else:
    action = dict(op="design", port=q["port"], profile="process" if "secondary" in q else "nominal")
print(json.dumps(action), flush=True)
reply = json.loads(sys.stdin.readline())["result"]
if task == "diagnose":
    values = [int(i in reply["compatible_indices"]) for i in (1, 2, 3)]
elif task == "predict":
    values = reply["response"]
else:
    values = reply["parameters"]
print(json.dumps(dict(op="final", values=values)), flush=True)
