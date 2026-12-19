"""Local metadata and two-track development pilots. Never run at package import."""

from collections import Counter
import sys
from pathlib import Path

from optobench.v1.common import TRACKS, digest, read, write, strict, require
from optobench.v1.model import HOST, info, transport
from optobench.v1.runner import participant, select, run, score, stable

ROOT = Path(".optobench-private/v1")
MODELS = {"qwen": "qwen4:35b-a3b-q4_K_M", "gemma": "gemma3:4b", "llama": "llama3.2:3b"}
SOURCES = {
    "qwen": "local GGUF / R3 results/inventory.json",
    "gemma": "https://ollama.com/library/gemma3:4b",
    "llama": "https://ollama.com/library/llama3.2:3b",
}


def inventory(key):
    data = info(MODELS[key])
    license = data.pop("license_text")
    if key == "qwen":
        check = read(Path("evaluations/microring_physical_reasoning_r3/freeze.json"))["model"]
        require(data["digest"] == check["digest"], "Qwen identity")
    data.update(
        source=SOURCES[key],
        license_header=license.strip().replace("\n", " ")[:120],
        license_digest=digest(license),
        ollama=strict(transport(HOST + "/api/version"))["version"],
    )
    return data


def pilot(key):
    model = inventory(key)
    dest = ROOT / "preflight" / key
    stable(dest / "model.json", model)
    config = participant(model["name"])
    qs, _ = select("dev", "direct")
    ids = list({(q["device"], q["task"], q["variant"]): q["id"] for q in reversed(qs)}.values())
    require(len(ids) == 12, "pilot coverage")
    for track in TRACKS:
        out = dest / track

        def progress(i, n, record):
            if i == 1 and not (out / "resident.json").exists():
                ps = strict(transport(HOST + "/api/ps"))["models"]
                write(
                    out / "resident.json",
                    [{k: r.get(k) for k in ("name", "digest", "size", "context_length")} for r in ps],
                )
            print(key, track, i, n, record["cost"], record["failure"], flush=True)

        run(
            out, config, "dev", track, filters={"ids": ids}, release=track == "tools", progress=progress
        )
        rows = score(out)
        summary = dict(
            n=len(rows),
            valid=sum(x["valid"] for x in rows),
            calls=sum(x["calls"] for x in rows),
            tools=sum(x["tools"] for x in rows),
            seconds=sum(x["seconds"] for x in rows),
            outcomes=dict(Counter(x["reason"] for x in rows)),
        )
        stable(out / "pilot.json", summary)
        print(track, summary, flush=True)


if __name__ == "__main__":
    pilot(sys.argv[1])
