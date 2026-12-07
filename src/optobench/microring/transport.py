"""Launch a fresh participant and exchange one JSON message per line."""

import json
import os
import queue
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic

MAX_LINE = 128 * 1024
MAX_MESSAGES = 32


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))


def reject_constant(_):
    raise ValueError("non-finite JSON constant")


def decode(message):
    return json.loads(message, parse_constant=reject_constant)


def run_participant(command, session, timeout=20):
    with TemporaryDirectory(prefix="optobench-participant-") as workdir:
        with subprocess.Popen(
            command, cwd=workdir, env={"PATH": os.defpath, "PYTHONUTF8": "1"},
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        ) as process:
            received = queue.Queue()

            def read_stdout():
                for _ in range(MAX_MESSAGES):
                    line = process.stdout.readline(MAX_LINE + 1)
                    received.put(line)
                    if not line or len(line) > MAX_LINE:
                        break

            reader = Thread(target=read_stdout, daemon=True)
            reader.start()
            deadline = monotonic() + timeout
            try:
                response = session.events[0]["message"]
                for _ in range(MAX_MESSAGES):
                    process.stdin.write((encode(response) + "\n").encode("utf-8"))
                    process.stdin.flush()
                    try:
                        line = received.get(timeout=max(0, deadline - monotonic()))
                    except queue.Empty as error:
                        raise ValueError("participant exceeded the per-session deadline") from error
                    if not line or len(line) > MAX_LINE:
                        raise ValueError("participant closed stdout or exceeded the line limit")
                    try:
                        message = decode(line)
                    except (ValueError, RecursionError):
                        message = None
                    response = session.exchange(message)
                    if session.answer is not None:
                        process.stdin.write((encode(response) + "\n").encode("utf-8"))
                        process.stdin.close()
                        process.wait(timeout=max(0.01, deadline - monotonic()))
                        if process.returncode != 0:
                            raise ValueError(f"participant exited with status {process.returncode}")
                        return
                raise ValueError("participant exceeded the per-session message limit")
            except (BrokenPipeError, subprocess.TimeoutExpired) as error:
                raise ValueError("participant closed input early or failed to exit") from error
            finally:
                if process.poll() is None:
                    process.kill()
                reader.join(timeout=1)
