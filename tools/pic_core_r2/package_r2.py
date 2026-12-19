"""Package only the committed R2 subtree, one R1 baseline and its core wheel."""

from pathlib import Path
from html.parser import HTMLParser
import hashlib
import json
import posixpath
import subprocess
import re
import sys
import time
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_r2 import BASE, CORE, DEPS, EXPECTED, R1, ROOT, WHEEL, identity  # noqa:E402
from audit import demand, sha  # noqa:E402

FREEZE = "e9237771026aa8770a5f37738ef7958249031f76"
PREREG = "0b59f84bcf72d6c89c211b0367175853b8a8cc3d"
ART = "artifacts/pic_core_r2/"
DOC = "docs/pic_core_r2/"
FOLDERS = [
    ART,
    DOC,
    "packages/pic_models/",
    "examples/pic_core_r2/",
    "tools/pic_core_r2/",
]


def digest(b):
    return hashlib.sha256(b).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode().strip()


def resolve(parent, ref):
    return posixpath.normpath(posixpath.join(posixpath.dirname(parent), ref))


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()

    def handle_starttag(self, t, attrs):
        demand(
            t not in {"script", "img", "iframe", "link"}, "external document resource"
        )
        for k, v in attrs:
            if k == "href":
                self.links.append(v)
            if k == "id":
                self.ids.add(v)


def check_links(files):
    checked = 0
    for name, raw in files.items():
        if name.endswith(".html"):
            parser = Links()
            parser.feed(raw.decode())
            for ref in parser.links:
                demand(
                    ref[1:] in parser.ids
                    if ref.startswith("#")
                    else resolve(name, ref) in files,
                    (name, ref),
                )
                checked += 1
        if name.endswith(".md"):
            for ref in re.findall(r"\]\(([^)]+)\)", raw.decode()):
                if ref.startswith("https://"):
                    continue
                demand(resolve(name, ref) in files, (name, ref))
                checked += 1
    return checked


def main():
    demand(not git("status", "--porcelain"), "requires clean R2 worktree")
    identity()
    head = git("rev-parse", "HEAD")
    git("merge-base", "--is-ancestor", PREREG, FREEZE)
    git("merge-base", "--is-ancestor", FREEZE, head)
    git(
        "diff",
        "--exit-code",
        FREEZE,
        head,
        "--",
        "packages/pic_models/",
        WHEEL,
        ART + "r1/",
        "tools/pic_core_r2/audit.py",
        "tools/pic_core_r2/verify_r2.py",
        "tools/pic_core_r2/probes.py",
    )
    names = git("ls-tree", "-r", "--name-only", head, "--", *FOLDERS).splitlines()
    files = {}
    for name in names + [CORE]:
        f = ROOT / name
        demand(f.is_file() and not f.is_symlink() and "__pycache__" not in name, name)
        files[name] = f.read_bytes()
    loc = ROOT.parent
    files["baseline/" + R1 + ".zip"] = (loc / (R1 + ".zip")).read_bytes()
    for mode in ["fresh", "records"]:
        rec = json.loads(files[ART + mode + "/verification.json"])
        demand(
            rec["mode"] == mode
            and rec["exit_code"] == 0
            and rec["backend_executed"] == (mode == "fresh")
            and len(rec["gates"]) == 7
            and all(g["status"] == "PASS" for g in rec["gates"].values()),
            "receipt",
        )
        for n, h in rec["inputs"].items():
            if n == "r1_runs":
                for k, value in h.items():
                    demand(digest(files[ART + "r1/" + k]) == value, k)
            else:
                demand(digest(files[n]) == h, n)
        for n, h in rec["outputs"].items():
            demand(digest(files[ART + "fresh/data/" + n]) == h, n)
    demand(
        rec["producer_sha256"] == digest(files[ART + "fresh/verification.json"]),
        "receipt hash",
    )
    files["README.md"] = re.sub(
        r"\]\(([^)]+)\)",
        lambda m: "](" + resolve(DOC + "README.md", m[1]) + ")",
        files[DOC + "README.md"].decode(),
    ).encode()
    files["index.html"] = re.sub(
        r'href="([^"#]+)"',
        lambda m: 'href="' + ART + m[1] + '"',
        files[ART + "index.html"].decode(),
    ).encode()
    build = dict(
        project="OptoBench PIC Core R2",
        version="2.0.0",
        commit=head,
        baseline=BASE,
        preregistration=PREREG,
        experiment=FREEZE,
        dependency_archive=DEPS,
        wheel_sha256=digest(files[WHEEL]),
        baseline_hashes=EXPECTED,
        checked_links=check_links(files),
    )
    files["BUILD.json"] = (
        json.dumps(build, ensure_ascii=False, indent=2) + "\n"
    ).encode()
    files["SHA256SUMS.txt"] = "".join(
        f"{digest(files[k])}  {k}\n" for k in sorted(files)
    ).encode()
    stem = "OptoBench-PIC-Core-R2-" + head[:9]
    archive = loc / (stem + ".zip")
    stamp = time.gmtime(int(git("show", "-s", "--format=%ct", head)))[:6]
    with ZipFile(archive, "x") as z:
        for k, v in sorted(files.items()):
            entry = ZipInfo(stem + "/" + k, stamp)
            entry.external_attr = 0o100644 << 16
            entry.compress_type = (
                ZIP_STORED
                if k.endswith((".whl", ".zip", ".mat", ".npz"))
                else ZIP_DEFLATED
            )
            z.writestr(entry, v)
    with ZipFile(archive) as z:
        demand(
            len(z.namelist()) == len(files)
            and all(z.read(stem + "/" + k) == v for k, v in files.items()),
            "zip readback",
        )
    with (loc / (stem + ".sha256")).open("x") as f:
        for p in (archive, loc / DEPS):
            f.write(f"{sha(p)}  {p.name}\n")
    print(build)
    print(archive, sha(archive), len(files))


if __name__ == "__main__":
    main()
