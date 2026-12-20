"""Cross-check release artifacts, decisions, offline data studies and certificates."""

from pathlib import Path
import platform, sys, zipfile, time, collections, subprocess
from . import A, OLD
from ..r3.io import save, read, digest, sha, need, table
from ..r3.records import match
from . import cascade, retrospective, verify, legacy, tables


def original_sources():
    root = OLD / "wheels"
    wheel = root / "pic_models-3.0.0-py3-none-any.whl"
    binding = read(A / "legacy/binding.json")
    need(sha(wheel) == binding["original_wheel"], "WHEEL")
    files = {
        name: h
        for h, name in (
            r.split("  ", 1)
            for r in (A / "legacy/original.sha256").read_text().splitlines()
        )
    }
    with zipfile.ZipFile(wheel) as z:
        src = [
            n
            for n in z.namelist()
            if n.startswith("pic_models/") and not n.endswith("/")
        ]
        for k in src:
            need(digest(z.read(k)) == files["packages/pic_models/src/" + k], "SOURCE")
    return len(src)


def identity(out):
    import pic_core, pic_models, numpy, scipy, jax, sax, importlib.metadata as m

    v = {}
    need(
        m.version("pic-models") == "3.1.0" and m.version("pic-core") == "1.0.1",
        "VERSION",
    )
    for mod in (pic_core, pic_models, numpy, scipy, jax, sax):
        f = Path(mod.__file__).resolve()
        need(f.is_relative_to(Path(sys.prefix).resolve()), "PREFIX")
        v[mod.__name__] = dict(path=str(f), version=m.version(mod.__name__))
    new = A / "wheels/pic_models-3.1.0-py3-none-any.whl"
    with zipfile.ZipFile(new) as z:
        members = [
            k
            for k in z.namelist()
            if k.startswith("pic_models/") and not k.endswith("/")
        ]
        src = Path("packages/pic_models/src")
        need(
            set(members)
            == {
                str(p.relative_to(src))
                for p in (src / "pic_models").rglob("*")
                if p.is_file() and "__pycache__" not in p.parts
            },
            "MEMBERS",
        )
        for k in members:
            need(
                (Path(pic_models.__file__).parent.parent / k).read_bytes()
                == z.read(k)
                == (src / k).read_bytes(),
                "CODE",
            )
    need(sha(new) in Path("packages/pic_models/requirements.lock").read_text(), "LOCK")
    info = dict(
        installed=v,
        original_sources=original_sources(),
        wheel=sha(new),
        files=len(members),
        jax=str(jax.devices()),
    )
    save(out / "identity.json", info)
    print(info)


def circuits(out, fresh=False):
    config = read(A / "inputs.json")
    need(
        config["implementation"] == cascade.code()
        and sha(A / "cascade/judge.json") == config["witness"],
        "CASCADE_LOCK",
    )
    private = read(A / "cascade/judge.json")
    rows = []
    for key, h in config["specs"].items():
        path = A / key
        need(sha(path) == h, "SPEC")
        q = read(path)
        group = path.parent.name
        d = A / "cascade" / group / path.stem
        if fresh:
            d = out / group / path.stem
            cascade.pipeline(q, d)
        proof = cascade.replay(d, q)
        if fresh:
            match(
                proof,
                read(A / "cascade" / group / path.stem / "verification.json"),
                "REPLAY",
            )
        c = read(d / "candidate.json.gz")
        v = None
        if group == "new":
            j = private[path.stem]
            need(digest(q) == j["binding"], "Q")
            v = j["state"]
            if "proof" in j:
                checked = cascade.certify(q, j["proof"]["u"])
                need(checked["verdict"] == "MEETS", "EXISTENCE")
                match(j["proof"], checked, "EXISTENCE")
            else:
                need(v == proof["verdict"] and c["forward"] == 0, "PRECHECK")
        else:
            i = int(path.stem)
            case = read(A / "cascade/fixed_trim_history.json")[i]
            expected = read(OLD / "circuits/network.json.gz")["cases"][i]
            need(case["case"] == expected, "FIXED")
            known = read(A / "cascade/known_witness_regression.json")[i]
            match(
                known,
                cascade.certify(
                    q,
                    read(A / "audit/known_witness_regression.json")[i][
                        "audit_only_trim"
                    ],
                ),
                "KNOWN_WITNESS",
            )
            v = "HISTORICAL"
        rows.append(
            dict(
                case=path.stem,
                group=group,
                kind=q["spec"]["kind"],
                classification=v,
                verdict=proof["verdict"],
                forward=c["forward"],
                samples=c["samples"],
                judge_samples=proof["samples"],
                gradients=c["gradients"],
                seconds=c["seconds"],
                u=proof.get("u"),
                delta=proof.get("delta"),
                **(proof.get("grids", [{}])[-1]),
            )
        )
    need(len(rows) == 24 and len(private) == 16, "CASES")
    table(out / "cascade.csv", rows)
    return collections.Counter(r["verdict"] for r in rows)


def records(out):
    t = time.perf_counter()
    v = verify.review(A / "formal")
    v["totals"] = tables.export(A / "formal", out / "results")
    v["circuits"] = circuits(out)
    retrospective.check_freeze()
    retrospective.verify("holdout", A / "retrospective_baselines", out / "real")
    hashes = {}
    for folder, original in [
        ("real", "retrospective_baselines"),
        ("results", "results"),
    ]:
        for f in sorted((out / folder).glob("*.csv")):
            hashes[folder + "/" + f.name] = legacy.compare(A / original / f.name, f)
    match(v["totals"], read(A / "results/totals.json"), "TOTAL")
    v["tables"] = hashes
    v.update(
        time_s=time.perf_counter() - t,
        platform=platform.platform(),
        python=sys.version,
        solver_imports=[
            k
            for k in (
                "jax",
                "sax",
                "pic_models.r3.solver",
                "pic_models.rev1.client",
                "pic_models.r3.network",
            )
            if k in sys.modules
        ],
    )
    need(not v["solver_imports"], "IMPORT")
    save(out / "verification.json", v)
    print(
        "records",
        v["count"],
        "circuits",
        v["circuits"],
        "tables",
        len(hashes),
        "elapsed",
        v["time_s"],
    )
