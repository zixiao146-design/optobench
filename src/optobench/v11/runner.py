"""Run and independently score a directory. Model responses never come from a second request."""

from pathlib import Path
import os
import subprocess
import sys
from contextlib import contextmanager
from ..v1.common import read, write, dumps, digest, lines, jsonl, require
from ..v1.runner import exclusive, stable
from . import bank, engine
from .core import packet, VERSION, clock_limit, Expired
from .ledger import Journal
from .judge import reference_answer


def select(suite, track, filters):
    qs, keys = bank.load(suite)
    for key in ("device", "task"):
        if filters.get(key):
            qs = [q for q in qs if q[key] == filters[key]]
    if filters.get("subset"):
        qs = [q for q in qs if keys[q["id"]]["subset"]]
    i, n = map(int, filters.get("shard", "0/1").split("/"))
    limit = filters.get("limit")
    require(0 <= i < n and (limit is None or limit > 0), "selection")
    chosen = [packet(q, track) for q in qs[i::n][:limit]]
    require(chosen, "empty suite")
    return chosen, keys


def submission(path, allowed):
    result = {}
    for a in lines(path):
        require(
            type(a) is dict
            and set(a) == {"id", "answer"}
            and type(a["id"]) is str
            and a["id"] in allowed
            and a["id"] not in result
            and type(a["answer"]) is str,
            "submission envelope",
        )
        result[a["id"]] = a["answer"]
    return result


@contextmanager
def client(path):
    # Trusted public sample only. Untrusted executables need a separate OS sandbox.
    import tempfile

    with tempfile.TemporaryDirectory() as cwd:
        with subprocess.Popen(
            [sys.executable, "-I", str(Path(path).resolve())],
            cwd=cwd,
            env={"PATH": os.defpath},
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        ) as proc:

            def ask(q, h, left):
                try:
                    with clock_limit(min(10, left)):
                        print(dumps(h[-1][1] if h else q), file=proc.stdin, flush=True)
                        return proc.stdout.readline(4097).rstrip("\n") or None
                except (OSError, Expired, UnicodeError):
                    return None

            try:
                yield ask
            finally:
                proc.stdin.close()
                try:
                    proc.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    proc.kill()


def row(q, key, record, meta):
    return dict(
        id=q["id"],
        device=q["device"],
        task=q["task"],
        variant=q["variant"],
        participant=meta["name"],
        track=meta["track"],
        **engine.score(q, key, record),
    )


def run(
    folder,
    suite,
    track,
    name,
    config,
    filters=None,
    *,
    phase="check",
    namespace=None,
    release=False,
    db=None,
    answers=None,
    executable=None,
    callback=None,
    sender=None,
):
    folder = Path(folder)
    filters = filters or {}
    qs, keys = select(suite, track, filters)
    kind = config["kind"]
    if kind in ("B0", "B1"):
        require(track == "tools", "tool policy requires tools")
    if kind == "ollama":
        require(db is not None and not db.readonly, "journal")
    if kind == "client":
        require(suite != "test", "use an isolated protocol endpoint for test")
    if answers:
        require(track == "direct" and kind == "submission", "direct submissions only")
    with exclusive(folder):
        meta = dict(
            protocol=VERSION,
            suite=suite,
            track=track,
            filters=filters,
            name=name,
            config=config,
            phase=phase,
            namespace=namespace or digest(str(folder.resolve())),
            release=release,
            inputs=digest(qs),
            n=len(qs),
        )
        if answers:
            content = Path(answers).read_text()
            entries = submission(answers, {q["id"] for q in qs})
            meta["submitted"] = digest(content)
            stable(folder / "answers.jsonl", content)
        stable(folder / "run.json", meta)
        stable(folder / "questions.jsonl", jsonl(qs))
        hashes = []
        for i, q in enumerate(qs):
            qid = q["id"]
            path = folder / "sessions" / qid
            rec = path / "first.json"
            if not rec.exists():
                args = (q, meta["namespace"] + "/" + qid, config)
                kw = dict(
                    db=db, phase=phase, last=release and i == len(qs) - 1, save=path, sender=sender
                )
                if kind == "client":
                    with client(executable) as ask:
                        r = engine.session(*args, exchange=ask, **kw)
                elif kind == "G":
                    answer = dumps(dict(op="final", values=reference_answer(q, keys[qid])))
                    r = engine.session(*args, exchange=lambda *_: answer, **kw)
                elif kind == "submission":
                    r = engine.session(*args, exchange=lambda *_: entries.get(qid), **kw)
                else:
                    r = engine.session(*args, **kw)
                write(rec, r, once=True)
            loaded = read(rec)
            require(
                loaded["input"] == digest(q) and loaded["config"] == digest(config), "first binding"
            )
            hashes.append(digest(loaded))
            if callback:
                callback(i + 1, len(qs), loaded)
        stable(folder / "complete.json", dict(run=digest(meta), first=digest(hashes)))
    return len(qs)


def replay(folder, db=None, expected=None):
    folder = Path(folder)
    meta = read(folder / "run.json")
    if expected:
        require(all(meta[k] == v for k, v in expected.items()), "schedule changed")
    qs, keys = select(meta["suite"], meta["track"], meta["filters"])
    require(
        qs == lines(folder / "questions.jsonl")
        and digest(qs) == meta["inputs"]
        and len(qs) == meta["n"],
        "input binding",
    )
    kind = meta["config"]["kind"]
    if kind == "submission":
        path = folder / "answers.jsonl"
        require(digest(path.read_text()) == meta["submitted"], "submission altered")
        entries = submission(path, {q["id"] for q in qs})
    hashes = []
    rows = []
    own = kind == "ollama" and db is None
    if own:
        db = Journal(readonly=True)
    try:
        for i, q in enumerate(qs):
            qid = q["id"]
            path = folder / "sessions" / qid
            orig = read(path / "first.json")

            def stored(*args):
                if kind == "submission":
                    return entries.get(qid)
                if kind == "G":
                    return dumps(dict(op="final", values=reference_answer(q, keys[qid])))
                step = orig["steps"][len(args[1])]
                return step["text"] or None

            if kind == "ollama":
                require(db is not None and db.readonly, "replay needs read-only journal")
            r = engine.session(
                q,
                meta["namespace"] + "/" + qid,
                meta["config"],
                db=db,
                phase=meta["phase"],
                last=meta["release"] and i == len(qs) - 1,
                stored=orig,
                exchange=stored,
            )
            require(digest(orig) == digest(r), "first trajectory or tool result changed")
            for j in range(r["cost"]["actions"]):
                require(read(path / f"turn-{j}.json") == r["steps"][j], "action trace mismatch")
            hashes.append(digest(r))
            rows.append(row(q, keys[qid], r, meta))
    finally:
        if own:
            db.close()
    require(
        read(folder / "complete.json") == dict(run=digest(meta), first=digest(hashes)),
        "archive binding",
    )
    return rows
