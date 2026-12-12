"""Assemble the offline R3 casebook from published measurements and archived replies.

No model client, participant code, source-data cache, or private binding is needed.
The real R1 questions retain their original measurement plans. R2 overlays are
retrospective and never attributed to those participants.
"""

import argparse
import base64
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
R1 = HERE.parent / "microring_real_chips" / "results"
R2 = HERE.parent / "microring_observability_r2" / "results"
CASES = {
    "coherent": ("Twayana-00-004", "独立方向证据"),
    "engineered": ("Ulanov-00-004", "工程化分裂"),
    "published": ("Xiang-01-000", "发表双峰"),
}
ARMS = {
    "Qold": "Qwen · 原表",
    "Rold": "阈值规则 · 原表",
    "Qextra": "Qwen · 扩展表",
    "Rextra": "阈值规则 · 扩展表",
    "Min": "最小残差",
}


def compact(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def archive(name, hashes):
    data = (R1 / name).read_bytes()
    check(digest(data) == hashes[name], f"Changed R1 archive {name}")
    return data


def historical_curves():
    html = (R2 / "index.html").read_bytes()
    hashes = json.loads((R2 / "viewer-check.json").read_bytes())["results"]
    check(
        digest(html) == next(h["sha256"] for h in hashes if h["file"] == "index.html"),
        "Changed R2 portable viewer",
    )
    index = json.loads(html.split(b'id="index">', 1)[1].split(b"</script>", 1)[0])
    positions = {window["id"]: j for j, window in enumerate(index["windows"])}
    for name, (key, label) in CASES.items():
        start = html.index(f'id="w{positions[key]}">'.encode())
        data = html[html.index(b">", start) + 1 : html.index(b"</script>", start)]
        win = json.loads(gzip.decompress(base64.b64decode(data, validate=True)))
        check(win["id"] == key, f"R2 window {key}")
        yield name, label, win, index["masks"]


def actual_points(win, example):
    truth, start = example["truth"], example["input"]["start"]
    check(
        (win["member"], win["chip"], win["dev"], win["center"], win["half"])
        == (
            truth["member"],
            truth["chip"],
            truth["dev"],
            truth["center_mhz"],
            truth["halfwidth_mhz"],
        ),
        "R1 and R2 refer to different chips or resonances",
    )
    raw_x = win.get("full_x", win.get("x"))
    raw_y = win.get("full_p", win.get("p"))
    scouts = set(win.get("scout", []))
    x = [v for i, v in enumerate(raw_x) if i not in scouts]
    y = [v for i, v in enumerate(raw_y) if i not in scouts]
    scale = win["scale"]
    check(scale == example["target"]["normalization"], "R1/R2 normalization mismatch")
    methods = {(p["method"], p["budget"]): p for p in win["plans"]}

    def series(ix, factor=scale):
        return {"x": [x[i] for i in ix], "y": [y[i] / factor for i in ix]}

    opening = series(methods["M0", 49]["indices"])
    monitor = series(win["monitor_indices"], 1)
    for field, points in (("initial", opening), ("normalization_monitor", monitor)):
        actual = start[field]
        check(
            (actual["x"], actual["values"]) == (points["x"], points["y"]),
            f"Changed {field}",
        )
    check(
        methods["M0", 49]["two_valleys"] == truth["morphology"]["two_valleys"],
        "M0 morphology",
    )
    public = {
        **opening,
        "monitor": monitor,
        "scale": scale,
        "distinct": len(set(monitor["x"]) | set(opening["x"])),
        "sigma": start["instrument"]["power_sigma"],
        "phase": "none",
    }
    historical = {
        "M1": {
            **series(methods["M1", 49]["indices"]),
            "shape": methods["M1", 49]["two_valleys"],
        },
        "M7": {
            "x": raw_x,
            "y": [v / scale for v in raw_y],
            "shape": methods["M7", "all"]["two_valleys"],
        },
    }
    return public, historical


def real_arm(example, name, session):
    saved = example["group"]["arms"][name]
    a = saved["answer"]
    check(
        session["valid"] == "True"
        and saved["packet_sha256"] == session["packet_sha256"],
        f"Unbound R1 method {name}",
    )
    check(
        (a["verdict"], a["model"], a["p_under"])
        == (session["verdict"], session["model"], float(session["p_under"])),
        f"R1 CSV decision mismatch {name}",
    )
    raw = None
    evidence = "extra" if name.endswith("extra") else "old"
    q = "Q" + evidence
    request = example["wire"][q + ".intent.json"]
    first = example["wire"][q + ".json"]
    check(
        digest(compact(request["request"]).encode())
        == request["sha256"]
        == first["sha256"]
        == session["packet_sha256"],
        f"R1 {q} request mismatch",
    )
    envelope = json.loads(first["raw"])
    if name == q:
        raw = envelope["message"]["content"]
        check(
            json.loads(raw) == {k: a[k] for k in ("verdict", "p_under", "model")},
            "R1 reply mismatch",
        )
    monitor = example["input"]["start"]["normalization_monitor"]
    payload = json.loads(request["request"]["messages"][1]["content"])
    check(
        payload["start"]["initial"] == example["input"]["start"]["initial"]
        and payload["start"]["normalization_monitor"] == monitor,
        "R1 request measurements",
    )
    direction = example["truth"]["branch_gold"]
    branch = a["verdict"]
    known = direction and branch in ("under", "over")
    decision = {
        "adequate": {
            "single_sufficient": "yes",
            "mismatch": "no",
            "undetermined": "unknown",
        }[a["model"]],
        "branch": "both" if branch == "undetermined" else branch,
        "p": a["p_under"],
    }
    return {
        "name": ARMS[name],
        "id": name,
        "evidence": evidence,
        "raw": raw,
        "original": {k: a[k] for k in ("verdict", "p_under", "model")},
        "decision": decision,
        "scores": {
            "valid": True,
            "branch_ok": branch == direction if known else None,
            "rmse": float(session["power_rmse"]),
        },
        "seconds": first["seconds"] if raw else None,
        "tokens": [envelope["prompt_eval_count"], envelope["eval_count"]]
        if raw
        else None,
        "packet": session["packet_sha256"],
        "array": session["array_sha256"],
        "failures": [],
    }, {k: payload[k] for k in ("supplement", "appendix") if k in payload}


def history():
    hashes = json.loads((R1 / "verification.json").read_bytes())[
        "verified_output_hashes"
    ]
    sessions = {
        (r["id"], r["arm"]): r
        for r in csv.DictReader(io.StringIO(archive("sessions.csv", hashes).decode()))
    }
    for name, label, win, masks in historical_curves():
        relative = f"examples/{name}.json"
        ex = json.loads(archive(relative, hashes))
        truth = ex["truth"]
        public, historical = actual_points(win, ex)
        arms, tables = [], {}
        for arm in ARMS:
            result, table = real_arm(ex, arm, sessions[ex["id"], arm])
            arms.append(result)
            tables[result["evidence"]] = table
        yield {
            "origin": "real",
            "group": win["id"],
            "plan": "M0-49",
            "public": public,
            "candidates": tables,
            "judge": {
                "shape": truth["morphology"]["two_valleys"],
                "direction": truth["branch_gold"],
            },
            "arms": arms,
            "historic": {
                "key": name,
                "label": label,
                "id": ex["id"],
                "hash": hashes[relative],
                "masks": masks,
                "model": ex["wire"]["Qold.intent.json"]["request"]["model"],
                "winding": truth.get("phase_winding", {}).get("unwrapped_turns"),
                **{
                    k: win[k]
                    for k in (
                        "source",
                        "chip",
                        "dev",
                        "member",
                        "doi",
                        "license",
                        "half",
                    )
                },
                **historical,
            },
        }


def simulations(source):
    with gzip.open(source, "rt", encoding="utf-8") as records:
        for line in records:
            record = json.loads(line)
            # A retrospective reader may explain a judgment but never needs the
            # validation readouts, seed, or private generation parameters.
            for key in ("power", "complex"):
                record["judge"].pop(key, None)
            check(
                not ({"seed", "private", "binding"} & record.keys()),
                "Private simulation metadata",
            )
            p = record["public"]
            check(len(p["x"]) == len(p["y"]) > 0, "Missing public observations")
            check(
                len({row["name"] for row in record["arms"]}) == len(record["arms"]) > 0,
                "Missing or duplicate terminal",
            )
            yield {**record, "origin": "sim"}


def build(source, target):
    rows = list(history())
    catalog = {}
    if source:
        rows.extend(simulations(source))
        catalog_path = source.with_name("examples.json")
        if catalog_path.is_file():
            catalog = json.loads(catalog_path.read_bytes())
            check(
                catalog["showcase_sha256"] == digest(source.read_bytes()),
                "Case index mismatch",
            )
    keys = {(r["origin"], r["group"], r["plan"]) for r in rows}
    check(len(keys) == len(rows), "Duplicate group/plan")
    template = (HERE / "viewer.html.in").read_text(encoding="utf-8")
    code = (HERE / "viewer.js").read_text(encoding="utf-8")
    # No external script, styles, fonts, or dataset requests. Treat replies as text.
    encoded = compact(rows).replace("<", r"\u003c")
    index = compact(catalog).replace("<", r"\u003c")
    page = (
        template.replace("__VIEWER_JS__", code)
        .replace("__CATALOG__", index)
        .replace("__CASES__", encoded)
        .encode()
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, delete=False) as f:
        f.write(page)
    Path(f.name).replace(target)
    print(
        compact(
            dict(
                real_windows=3,
                simulated_groups=len(
                    {r["group"] for r in rows if r["origin"] == "sim"}
                ),
                plans=len(rows),
                terminals=sum(len(r["arms"]) for r in rows),
                bytes=len(page),
                sha256=digest(page),
            )
        )
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--showcase", type=Path, default=RESULTS / "showcase.jsonl.gz")
    cli.add_argument("--history-only", action="store_true")
    cli.add_argument("--out", type=Path, default=RESULTS / "index.html")
    args = cli.parse_args()
    build(None if args.history_only else args.showcase, args.out)
