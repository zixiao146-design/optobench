"""Compare installed code and resources with wheel members, source and the frozen engine."""

from pathlib import Path
import hashlib
import importlib
from importlib.metadata import version
import sys
import zipfile
import json

ROOT = Path(__file__).resolve().parents[2]


def check():
    info = {}
    hashes = {
        line.split("==")[0]: line.split(":")[-1]
        for line in (ROOT / "packages/pic_workbench/requirements.lock")
        .read_text()
        .splitlines()
        if line and not line.startswith("#")
    }
    for name, scope in [
        ("pic_core", "pic_core_r3"),
        ("pic_models", "pic_core_r3_rev1"),
        ("pic_workbench", "pic_workbench_r4"),
    ]:
        installed = Path(importlib.import_module(name).__file__).resolve().parent
        assert (
            installed.is_relative_to(Path(sys.prefix).resolve())
            and "site-packages" in installed.parts
        )
        v = version(name)
        path = ROOT / "artifacts" / scope / "wheels" / f"{name}-{v}-py3-none-any.whl"
        h = hashlib.sha256(path.read_bytes()).hexdigest()
        assert hashes[name.replace("_", "-")] == h
        files = []
        with zipfile.ZipFile(path) as z:
            if name == "pic_workbench":
                source = ROOT / "packages/pic_workbench/src" / name
                files = [
                    p.name
                    for p in source.iterdir()
                    if p.is_file() and p.suffix in (".py", ".json", ".license")
                ]
                assert set(files) == {
                    Path(f).name for f in z.namelist() if f.startswith(name + "/")
                }
                for f in files:
                    assert (
                        z.read(name + "/" + f)
                        == (source / f).read_bytes()
                        == (installed / f).read_bytes()
                    ), f
            else:
                targets = (
                    ["accuracy.py", "circuit.py"]
                    if name == "pic_core"
                    else [
                        "r3/network.py",
                        "r3/io.py",
                        "r3/model.py",
                        "r3/check_circuit.py",
                        "rev1/cascade.py",
                    ]
                )
                for f in targets:
                    assert z.read(name + "/" + f) == (installed / f).read_bytes()
        info[name] = dict(wheel=path.name, path=str(installed), sha256=h, version=v)
    from pic_workbench.project import engine
    from pic_models.r3.io import digest, read

    assert (
        digest(engine())
        == read(ROOT / "artifacts/pic_workbench_r4/freeze.json")["implementation"]
    )
    return dict(
        installed=info,
        engine=engine(),
        workbench_members=len(files),
        executable=sys.executable,
    )


if __name__ == "__main__":
    print(json.dumps(check(), ensure_ascii=False))
