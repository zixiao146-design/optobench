"""Inspect original Ollama requests and first replies independently of the judge binding."""
import argparse
import json
from collections import Counter
from pathlib import Path
from ..common import STATE, HERE, QARMS, read_json, json_digest, file_digest, write_json

FORBIDDEN = {"truth","mechanism","difficulty","group","uid","binding","true_under","injected","detectable",
             "observed_capable","opening_capable","eligible","joint","judge_score","field_rmse","split_injected",
             "future","a","t","budget_split","visible_split","sufficient","visible_model_distance","advice"}
FRAMES = {"known", "shared", "independent", "static_linear"}


def all_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from all_keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from all_keys(v)


def audit():
    archive = read_json(HERE / "results/blind/archive.json")
    lock = read_json(HERE / "freeze.json")
    requests = Counter()
    issues = Counter()
    replies = set()
    frames = Counter()
    physical = 0
    repeats = 0
    bytes_checked = 0
    for group, files in archive["groups"].items():
        folder = STATE / "blind" / group
        entries = {}
        evidence = set()
        for path, sha in files.items():
            assert file_digest(folder / path) == sha
            bytes_checked += (folder / path).stat().st_size
            if not path.endswith(".intent.json"):
                continue
            arm = path.removesuffix(".intent.json")
            base = arm.split("_")[0]
            assert base in QARMS
            intent = read_json(folder / path)
            body = intent["request"]
            assert json_digest(body) == intent["sha256"] and body["model"] == lock["ollama"]["model"]
            assert body["options"] == lock["ollama"]["options"] and not body["think"] and not body["stream"]
            system, message = body["messages"]
            assert system["role"] == "system" and message["role"] == "user"
            view = json.loads(message["content"])
            assert not (set(all_keys(view)) & FORBIDDEN)
            start, paid = view["start"], view["paid"]
            assert start["instrument"]["reference_link"] in FRAMES
            assert set(paid) <= set(start["actions"])
            assert start["budget"]-sum(start["actions"][a]["cost"] for a in paid) == view["remaining"]
            order = list(view["templates"])
            assert set(order) == {"over", "under"}
            rows = view["supplement"]["rows"]
            assert list(dict.fromkeys(row[0] for row in rows)) == order
            for branch, shape, name, n, coords, *_ in rows:
                obs = start["initial"] if name == "opening" else paid[name]
                finite = sum(x is not None for x in obs["values"])
                assert n == finite and len(coords) <= min(3, n)
                assert shape in ({"single"} if base == "Qsingle" else {"single","doublet"})
            assert ("appendix" in view) == (base in {"Qextra","Qecho"})
            if base in {"Qextra","Qecho"}:
                app = view["appendix"]
                assert len(app["rows"]) == 4 and len(app["contrast"]) == 2
                assert list(dict.fromkeys(r[0] for r in app["rows"])) == order
                assert app["content"] == ("candidate diagnostics" if base == "Qextra" else "raw-data echo")
            raw = read_json(folder / (arm + ".json"))
            assert raw["sha256"] == intent["sha256"]
            if raw["raw"]:
                try:
                    response = json.loads(raw["raw"])
                    assert response["model"] == body["model"]
                    stamp = response["created_at"]
                    assert stamp not in replies
                    replies.add(stamp)
                except (ValueError, KeyError, TypeError):
                    issues["unreadable_server_envelope"] += 1
            else:
                issues["no_raw_reply"] += 1
            evidence.add(json_digest([start, paid]))
            requests[arm] += 1
            entries[arm] = (order, len(message["content"].encode()), intent["sha256"], system["content"])
        assert len(evidence) == 1
        assert entries["Qextra"][1] == entries["Qecho"][1] and entries["Qextra"][3] == entries["Qecho"][3]
        if "Qold_swap" in entries:
            for arm in QARMS:
                assert entries[arm] == entries[arm + "_repeat"]
                assert entries[arm][0] == list(reversed(entries[arm + "_swap"][0]))
                repeats += 1
        frames[start["instrument"]["reference_link"]] += 1
        physical += 1
    assert bytes_checked == archive["bytes"]
    return {"groups":physical, "requests":sum(requests.values()), "calls_by_arm":dict(requests),
            "repeated_pairs_with_identical_intents":repeats, "reversed_pairs_verified":repeats,
            "extra_echo_equal_byte_length_groups":physical, "forbidden_input_keys":0,
            "immutable_archive_bytes":bytes_checked, "distinct_real_replies":len(replies),
            "wire_issues":dict(issues), "reference_links":dict(frames)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    result = audit()
    if args.receipt:
        write_json(args.receipt, result)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
