"""Build in a temporary copy with a verified local build frontend dependency."""

from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib, os, subprocess, sys, shutil, zipfile

a = Path("artifacts/pic_core_r3_rev1")
pkg = Path("packages/pic_models")
compiler = Path(sys.argv[1]).resolve()
assert (
    hashlib.sha256(
        (compiler / "setuptools-82.0.1-py3-none-any.whl").read_bytes()
    ).hexdigest()
    == "a59e362652f08dcd477c78bb6e7bd9d80a7995bc73ce773050228a348ce2e5bb"
)
with TemporaryDirectory() as tmp:
    src = Path(tmp) / "src"
    shutil.copytree(
        pkg, src, ignore=shutil.ignore_patterns("__pycache__", "*.egg-info", "*.pyc")
    )
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-m",
            "pip",
            "wheel",
            "--no-index",
            "--no-deps",
            "--no-cache-dir",
            "--find-links",
            str(compiler),
            "--wheel-dir",
            tmp,
            str(src),
        ],
        check=True,
        env=dict(os.environ, SOURCE_DATE_EPOCH="1797728400"),
    )
    (wheel,) = Path(tmp).glob("pic_models-3.1.0*.whl")
    with zipfile.ZipFile(wheel) as z:
        for f in (pkg / "src/pic_models").rglob("*"):
            if f.is_file() and "__pycache__" not in f.parts:
                assert z.read(str(f.relative_to(pkg / "src"))) == f.read_bytes(), str(f)
    h = hashlib.sha256(wheel.read_bytes()).hexdigest()
    target = a / "wheels" / wheel.name
    if target.exists():
        assert target.read_bytes() == wheel.read_bytes(), "preexisting wheel mismatch"
    else:
        shutil.copyfile(wheel, target)
    req = pkg / "requirements.lock"
    deps = [x for x in req.read_text().splitlines() if not x.startswith("pic-models==")]
    req.write_text("\n".join(deps + [f"pic-models==3.1.0 --hash=sha256:{h}"]) + "\n")
    print(wheel.name, h)
