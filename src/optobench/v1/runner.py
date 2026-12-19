"""Append-only first-response journal and network-free independent replay."""

from contextlib import contextmanager
from pathlib import Path

from . import model
from .bank import load
from .common import VERSION, require, digest, dumps, hash_bytes, read, write, lines, jsonl, offer
from .judge import grade
from .methods import baseline, tool
from .protocol import decode


@contextmanager
def exclusive(path):
    import fcntl

    path.mkdir(parents=True, exist_ok=True)
    with (path / ".lock").open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def select(suite, track, device=None, task=None, shard="0/1", limit=None, ids=None):
    qs, keys = load(suite)
    i, n = map(int, shard.split("/"))
    require(0 <= i < n and (limit is None or limit > 0), "shard or limit")
    selected = [
        q
        for q in qs
        if (not device or device == q["device"])
        and (not task or task == q["task"])
        and (ids is None or q["id"] in ids)
    ]
    selected = selected[i::n][:limit]
    require(selected, "empty selection")
    return [offer(q, track) for q in selected], keys


def participant(name):
    if name in ("simple", "numerical", "submission"):
        return {"adapter": name, "name": name}
    if name.startswith("openai:"):
        require(len(name) > 7, "openai model required")
        return {"adapter": "openai", "name": name[7:]}
    name = name.removeprefix("ollama:")
    details = model.info(name)
    return dict(
        adapter="ollama",
        name=name,
        thinking="thinking" in details["capabilities"],
        digest=details["digest"],
    )


def journal(folder, req, send, readonly):
    """The durable intent precedes the first possible send. Never send it twice."""
    intent = folder / "intent.json"
    saved = folder / "response.json"
    if not intent.exists():
        require(not readonly and not saved.exists(), "missing request")
        write(intent, req, once=True)
        result = send(req)
        write(saved, dict(request=digest(req), result=result, checksum=digest(result)), once=True)
    elif not saved.exists():
        require(not readonly, "missing response")
        result = dict(status="send_unknown", raw="", seconds=0.0)
        write(saved, dict(request=digest(req), result=result, checksum=digest(result)), once=True)
    require(digest(read(intent)) == digest(req), "request changed")
    entry = read(saved)
    require(
        entry["request"] == digest(req) and digest(entry["result"]) == entry["checksum"],
        "response changed",
    )
    return entry["result"]


def session(path, q, config, readonly=False, send=None, submission=None, last=False):
    kind = config["adapter"]
    steps = []
    hist = []
    cost = dict(
        calls=0, tools=0, evaluations=0, solves=0, prompt_tokens=0, output_tokens=0, seconds=0.0
    )
    failure = None
    final = None
    if kind in ("simple", "numerical"):
        final, cost["evaluations"] = baseline(q, kind)
        cost["solves"] = int(q["task"] == "design" and kind == "numerical")
    elif kind == "submission":
        if submission is None:
            failure = "missing"
        else:
            try:
                final = decode(submission)
            except (TypeError, ValueError, RecursionError):
                failure = "format"
    else:
        for index in range(q["budget"] + 1):
            req = model.make_request(config, q, hist, last)
            result = journal(path / str(index), req, send, readonly)
            text, prompt, output, reason = model.answer(config, result)
            cost["calls"] += 1
            cost["seconds"] += result["seconds"]
            cost["prompt_tokens"] += prompt
            cost["output_tokens"] += output
            step = dict(request=digest(req), response=digest(result))
            steps.append(step)
            if reason:
                failure = reason
                break
            try:
                msg = decode(text)
            except (TypeError, ValueError, RecursionError):
                failure = "format"
                break
            if msg["op"] == "final":
                final = msg
                break
            if index >= q["budget"]:
                failure = "budget"
                break
            try:
                value, n = tool(q, msg)
            except (ValueError, TypeError, OverflowError):
                failure = "invalid_tool"
                break
            cost["tools"] += 1
            cost["evaluations"] += n
            cost["solves"] += int(msg["op"] == "fit" and q["task"] == "design")
            step["tool"] = value
            hist.append((text, value))
    cost["seconds"] = round(cost["seconds"], 6)
    record = dict(input=digest(q), steps=steps, final=final, failure=failure, cost=cost)
    receipt = path / "complete.json"
    if receipt.exists():
        require(digest(read(receipt)) == digest(record), "session replay mismatch")
    else:
        require(not readonly, "missing session")
        write(receipt, record, once=True)
    return record


def submission_map(folder, qs):
    # JSONL envelope uses a string for the exact uncorrected answer.
    raw = lines(folder / "submissions.jsonl")
    seen = {}
    allowed = {q["id"] for q in qs}
    for row in raw:
        require(
            type(row) is dict
            and set(row) == {"id", "answer"}
            and row["id"] in allowed
            and row["id"] not in seen
            and isinstance(row["answer"], str),
            "foreign/duplicate submission",
        )
        seen[row["id"]] = row["answer"]
    return seen


def stable(p, data):
    if p.exists():
        require(
            p.read_bytes() == (data if isinstance(data, str) else dumps(data) + "\n").encode(),
            "run binding changed: " + p.name,
        )
    else:
        write(p, data, once=True)


def run(
    folder,
    config,
    suite="demo",
    track="direct",
    *,
    filters=None,
    submissions=None,
    send=None,
    release=False,
    progress=None,
):
    folder = Path(folder)
    filters = filters or {}
    qs, _ = select(suite, track, **filters)
    with exclusive(folder):
        meta = dict(
            protocol=VERSION,
            suite=suite,
            track=track,
            participant=config,
            filters=filters,
            n=len(qs),
            questions=digest(qs),
            release=release,
        )
        if config["adapter"] == "submission":
            require(track == "direct" and submissions is not None, "direct submissions only")
            raw = Path(submissions).read_text()
            meta["submissions"] = hash_bytes(raw.encode())
            stable(folder / "submissions.jsonl", raw)
        stable(folder / "run.json", meta)
        stable(folder / "questions.jsonl", jsonl(qs))
        entries = submission_map(folder, qs) if submissions is not None else {}
        if send is None and config["adapter"] in ("ollama", "openai"):
            model.endpoint(config)

            def send(req):
                return model.post(config, req)

        commits = []
        for j, q in enumerate(qs):
            dest = folder / "sessions" / q["id"]
            if (dest / "complete.json").exists():
                record = read(dest / "complete.json")
                require(record["input"] == digest(q), "question mismatch")
            else:
                record = session(
                    dest,
                    q,
                    config,
                    send=send,
                    submission=entries.get(q["id"]),
                    last=release and j == len(qs) - 1,
                )
            commits.append(digest(record))
            if progress:
                progress(j + 1, len(qs), record)
        stable(folder / "complete.json", dict(run=digest(meta), transcripts=digest(commits)))
    return len(qs)


def score(folder):
    """Read-only. All costs and tool calls are rebuilt from saved requests and replies."""
    folder = Path(folder)
    meta = read(folder / "run.json")
    qs = lines(folder / "questions.jsonl")
    expected, keys = select(meta["suite"], meta["track"], **meta["filters"])
    require(
        digest(qs) == meta["questions"] == digest(expected) and len(qs) == meta["n"], "altered roster"
    )
    submitted = {}
    if "submissions" in meta:
        require(
            hash_bytes((folder / "submissions.jsonl").read_bytes()) == meta["submissions"],
            "submission changed",
        )
        submitted = submission_map(folder, qs)
    rows = []
    commits = []
    config = meta["participant"]
    for i, q in enumerate(qs):
        dest = folder / "sessions" / q["id"]
        record = session(
            dest,
            q,
            config,
            readonly=True,
            submission=submitted.get(q["id"]),
            last=meta["release"] and i == len(qs) - 1,
        )
        commits.append(digest(record))
        marks = grade(q, record["final"], keys[q["id"]])
        if record["failure"]:
            marks["reason"] = record["failure"]
        rows.append(
            dict(
                id=q["id"],
                device=q["device"],
                task=q["task"],
                variant=q["variant"],
                participant=config["name"],
                track=meta["track"],
                **marks,
                **record["cost"],
            )
        )
    require(
        read(folder / "complete.json") == dict(run=digest(meta), transcripts=digest(commits)),
        "changed receipts",
    )
    return rows
