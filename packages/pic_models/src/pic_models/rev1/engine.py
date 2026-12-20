"""Host-side broker. One child gets only the current public packet and paid replies."""

import sys, subprocess, os, time, json, select, signal, urllib.request, fcntl
from pathlib import Path
from ..r3.io import save, read, sha, digest, encode, lines, need, append
from ..r3.protocol import legal, price, LEVELS
from ..r3.judge import measurements
from ..r3.engine import MODEL, DIGEST, OPTIONS, URL, check_local
from .experiment import uid
from .grade import grade


def generate(root, work, key, spec):
    request = dict(**spec, model=MODEL, stream=False, options=OPTIONS, keep_alive="5m")
    log = root / "requests"
    log.mkdir(exist_ok=True)
    p = log / (key + ".request.json.gz")
    if p.exists():
        need(
            read(p) == request and (log / (key + ".reply.json.gz")).exists(),
            "UNKNOWN_NO_RESEND",
        )
        rec = read(log / (key + ".reply.json.gz"))
        need("response" in rec, "FAILED_NO_RESEND")
        return rec["response"]
    cap = 576 if work == "formal" else 224
    need(len(list(log.glob("*.request.json.gz"))) < cap, "REQUEST_CAP")
    # Reservation is durable before HTTP. Never silently retry uncertain delivery.
    save(p, request, True)
    start = time.perf_counter()
    try:
        req = urllib.request.Request(
            URL + "generate",
            data=encode(request),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=90) as f:
            data = json.load(f)
        need(data["model"] == MODEL, "MODEL")
    except Exception as exc:
        data = dict(error=str(exc))
    save(log / (key + ".reply.json.gz"), data, True)
    append(
        log / "ledger.jsonl",
        dict(
            key=key,
            seconds=time.perf_counter() - start,
            request=digest(request),
            reply=digest(data),
            status=data.get("done_reason", "error"),
        ),
    )
    need("response" in data, "GENERATION_FAILED")
    return data["response"]


class Broker:
    def __init__(self, root, split, cal, identity):
        self.root = root
        self.cal = cal
        self.identity = identity
        self.split = split
        self.child = None

    def __enter__(self):
        return self

    def close(self):
        if self.child:
            self.child.stdin.close()
            self.child.wait(timeout=10)
            self.child.stdout.close()
            self.child = None

    def __exit__(self, *a):
        self.close()

    def handle(self, row):
        if self.child is None or self.child.poll() != None:
            cmd = [sys.executable, "-B"]
            if sys.flags.isolated:
                cmd += ["-I"]
            cmd += ["-m", "pic_models.rev1.client"]
            self.child = subprocess.Popen(
                cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=-1
            )
        sub = self.child
        state = self.cal["groups"][row["group"]]
        p, h = state["public"], state["latent"]
        need(digest(h) == state["hidden_hash"], "STATE")
        item = dict(public=p, task=row["task"], actor=row["actor"], level=row["level"])
        calls = []
        ids = []
        key = uid(row)
        models = 0

        def write(x):
            sub.stdin.write(encode(x) + b"\n")
            sub.stdin.flush()

        tic = time.perf_counter()
        write(item)
        while True:
            need(select.select([sub.stdout], [], [], 120)[0], "TIMEOUT")
            tag, arg = json.loads(sub.stdout.readline())
            if tag == "done":
                res = arg
                break
            if tag == "prior":
                need(not calls, "ZERO_FIRST")
                answer = True
            elif tag == "buy":
                need(
                    calls
                    and legal(arg, ids, p)
                    and price(ids + arg) <= LEVELS[row["level"]][0],
                    "ACQUISITION",
                )
                answer = measurements(p, h, arg)
                ids.extend(arg)
            else:
                need(
                    tag == "model" and row["actor"] == "local" and models < 3,
                    "PROTOCOL",
                )
                req = key + "-" + str(models)
                models += 1
                try:
                    answer = generate(self.root, self.split, req, arg)
                except Exception as e:
                    answer = "ERROR " + str(e)
                arg = dict(key=req, binding=digest(arg))
            calls.append([tag, arg, answer])
            write(answer)
        t = time.perf_counter()
        result = grade(row, p, h, res, ids, calls)
        return dict(
            key=key,
            run=row,
            public=p,
            identity=self.identity,
            calls=calls,
            paid=ids,
            client=res,
            score=result,
            judge_s=time.perf_counter() - t,
            total_s=time.perf_counter() - tic,
            hidden_hash=digest(h),
        )


def execute(out, split, cal, rows, identity, interrupt=0):
    out = Path(out)
    out.mkdir(exist_ok=True, parents=True)
    with (out / ".lock").open("w") as lock, Broker(out, split, cal, identity) as broker:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        declaration = dict(split=split, identity=identity, rows=rows)
        if (out / "schedule.json").exists():
            need(read(out / "schedule.json") == declaration, "FROZEN_RUN")
        else:
            save(out / "schedule.json", declaration, True)
        if any(
            r["actor"] == "local" and not (out / "shards" / (uid(r) + ".gz")).exists()
            for r in rows
        ):
            check_local()
        events = out / "events.jsonl"
        completed = (
            {
                v["key"]: v
                for v in map(json.loads, events.read_text().splitlines())
                if v["event"] == "end"
            }
            if events.exists()
            else {}
        )
        manifest = []
        tot = 0
        for i, row in enumerate(rows):
            k = uid(row)
            p = out / "shards" / (k + ".gz")
            if p.exists():
                rec = read(p)
                need(rec["run"] == row and rec["identity"] == identity, "RESUME")
                if k not in completed:
                    append(
                        events,
                        dict(
                            key=k,
                            event="end",
                            recovered=True,
                            time=time.time(),
                            state=rec["score"]["state"],
                            cost=rec.get("client", {}).get("cost"),
                            sha256=sha(p),
                        ),
                    )
                elif "sha256" in completed[k]:
                    need(completed[k]["sha256"] == sha(p), "RESUME_HASH")
            else:
                need(k not in completed, "MISSING_SHARD")
                append(
                    out / "events.jsonl", dict(key=k, event="begin", time=time.time())
                )
                try:
                    rec = broker.handle(row)
                except Exception as ex:
                    if broker.child is not None:
                        broker.child.kill()
                        broker.child.wait()
                        broker.child = None
                    state = "TIMEOUT" if "TIMEOUT" in str(ex) else "INFRA"
                    rec = dict(
                        run=row,
                        key=k,
                        identity=identity,
                        error=str(ex),
                        score=dict(
                            state=state, success=False, valid=False, budget=False
                        ),
                    )
                save(p, rec, True)
                tot += 1
                append(
                    out / "events.jsonl",
                    dict(
                        key=k,
                        event="end",
                        sha256=sha(p),
                        state=rec["score"]["state"],
                        time=time.time(),
                        cost=rec.get("client", {}).get("cost"),
                    ),
                )
                if interrupt == tot:
                    os._exit(73)
            manifest.append(
                dict(**row, key=k, state=rec["score"]["state"], sha256=sha(p))
            )
            if (i + 1) % 96 == 0 or i + 1 == len(rows):
                lines(out / "manifest.jsonl", manifest)
                print(split, i + 1, "/", len(rows), time.ctime(), flush=True)
        return manifest
