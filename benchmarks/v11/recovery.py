"""Abrupt process exit with a simulated transport. Never connects to a model."""

from pathlib import Path
import os
import subprocess
import sys
import tempfile
from optobench.v1.common import dumps, require, write
from optobench.v11.ledger import Journal
from optobench.v11 import runner


def execute(path, crash=False):
    sent = path / "sends"

    def transmit(req):
        with sent.open("a") as f:
            print(req["input"], file=f, flush=True)
            os.fsync(f.fileno())
        if crash and len(sent.read_text().splitlines()) == 2:
            os._exit(73)
        body = dict(
            message=dict(content=dumps(dict(op="final", values=[0, 1, 0]))),
            done=True,
            done_reason="stop",
            prompt_eval_count=100,
            eval_count=15,
        )
        return dict(raw=dumps(body), status="received", seconds=0.01)

    db = Journal(path)
    runner.run(
        path / "dry",
        "dev",
        "direct",
        "simulated",
        dict(kind="ollama", name="fixture", think=None),
        dict(task="diagnose", limit=3),
        phase="pilot",
        namespace="interruption",
        db=db,
        sender=transmit,
    )
    db.close()


def test():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        rc = subprocess.run(
            [sys.executable, "-m", "benchmarks.v11.recovery", "--crash", tmp], check=False
        ).returncode
        require(rc == 73, "missing crash")
        first = next((path / "dry/sessions").glob("*/first.json"))
        original = first.read_bytes()
        execute(path)
        ledger = Journal(path, True)
        rows = runner.replay(path / "dry", db=ledger)
        sent = (path / "sends").read_text().splitlines()
        require(
            len(sent) == len(set(sent)) == 3 and ledger.counts() == {"pilot": 3},
            "resend or missing",
        )
        require(
            rows[1]["reason"] == "send_unknown" and first.read_bytes() == original,
            "unknown handling",
        )
        ledger.close()
        return dict(
            transport="local simulated only",
            exit=rc,
            planned=3,
            sends=len(sent),
            duplicates=0,
            unknown=sum(r["reason"] == "send_unknown" for r in rows),
            first_preserved=True,
            valid=sum(r["valid"] for r in rows),
            denominator=len(rows),
        )


if __name__ == "__main__":
    if "--crash" in sys.argv:
        execute(Path(sys.argv[-1]), True)
    else:
        result = test()
        write("benchmarks/v11/recovery.json", result, once=True)
        print(result)
