"""A single local endpoint, one immutable intention and at most one send per request."""

from http.client import HTTPConnection
import fcntl
import json
import os
import time
from .common import compact, HIST, read, save, require, digest


def http(path, body=None, timeout=60):
    conn = HTTPConnection("127.0.0.1", 11434, timeout=timeout)
    try:
        conn.request(
            "GET" if body is None else "POST",
            "/api/" + path,
            body=None if body is None else compact(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        r = conn.getresponse()
        return r.status, r.read().decode()
    finally:
        conn.close()


def inventory():
    def check(path, body=None):
        status, text = http(path, body)
        require(status == 200, "local inventory unavailable")
        return json.loads(text)

    listing = []
    for item in check("tags")["models"]:
        name = item["name"]
        if name.endswith(":cloud") or item.get("remote_host"):
            continue
        meta = check("show", {"model": name})
        if meta.get("remote_host") or meta.get("remote_model"):
            continue
        filtered = {
            k: v
            for k, v in meta.get("model_info", {}).items()
            if k.endswith(
                (
                    ".context_length",
                    ".parameter_count",
                    ".expert_count",
                    ".expert_used_count",
                    ".architecture",
                )
            )
        }
        listing.append(
            dict(
                model=name,
                digest=item["digest"],
                bytes=item["size"],
                capabilities=meta.get("capabilities", []),
                details=meta.get("details", {}),
                gguf=filtered,
            )
        )
    return dict(version=check("version")["version"], models=listing)


def identify(name=HIST["model"], expected=HIST["digest"]):
    found = inventory()
    require(
        any(m["model"] == name and m["digest"] == expected for m in found["models"]),
        "local model identity changed",
    )
    return found


def exchange(folder, body, *, review=False, hook=None):
    intent = folder / "intent.json"
    reply = folder / "first.json"
    if review:
        require(
            read(intent) == body and reply.exists(),
            "missing or changed intention " + str(intent),
        )
        saved = read(reply)
        require(
            saved["request_sha256"] == digest(body)
            and saved["raw_sha256"] == digest(saved["raw"]),
            "ledger mismatch",
        )
        return saved
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if reply.exists():
            return exchange(folder, body, review=True)
        error = None
        raw = None
        status = None
        start = time.monotonic()
        if intent.exists():
            require(read(intent) == body, "in-flight request changed")
            error = "uncertain_send_after_interruption"
        else:
            save(intent, body)
            try:
                status, raw = http("chat", body, 120 if body.get("think") else 60)
                if status != 200:
                    error = f"local http {status}"
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
            if hook:
                hook()
        record = dict(
            request_sha256=digest(body),
            raw_sha256=digest(raw),
            seconds=round(time.monotonic() - start, 6),
            status=status,
            raw=raw,
            error=error,
        )
        save(reply, record)
        return record


def interrupt():
    os._exit(86)
