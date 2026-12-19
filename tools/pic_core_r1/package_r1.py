"""从经过审核的 Git 路径和已锁定的 wheel 生成两个可独立校验的离线包。"""

import argparse
import csv
import hashlib
from html.parser import HTMLParser
from io import StringIO
import json
from pathlib import Path
import posixpath
import re
import sys
import time
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frozen import (  # noqa: E402
    ALLOWED,
    BASE,
    LEGACY,
    ROOT,
    ZIP_SHA,
    git,
    git_check,
    legacy_path,
    require,
    sha,
)
from render import render  # noqa: E402

DOC = "docs/pic_core_r1_1/"
ART = "artifacts/pic_core_r1_1/"
MANIFEST = "tools/pic_core_r1/release_files.txt"
DEPS = "PIC-Core-R1-rev1-wheels-macos-arm64-cp313"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def resolve(doc, name):
    return posixpath.normpath(posixpath.join(posixpath.dirname(doc), name))


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        require(tag not in {"script", "iframe", "link", "img"}, tag)
        for key, v in attrs:
            if key == "id":
                require(v not in self.ids, v)
                self.ids.add(v)
            if key in {"href", "src"}:
                self.urls.append(v)


def check_links(files):
    count = 0
    for name, content in files.items():
        if name.endswith(".html"):
            page = Links()
            page.feed(content.decode())
            page.close()
            for url in page.urls:
                if url.startswith("#"):
                    require(url[1:] in page.ids, (name, url))
                else:
                    require(resolve(name, url) in files, (name, url))
                count += 1
        if name.endswith(".md"):
            for url in re.findall(r"\]\(([^)]+)\)", content.decode()):
                if not url.startswith("https://"):
                    require(resolve(name, url) in files, (name, url))
                    count += 1
    return count


def gather(head, wheels):
    require(not git("status", "--porcelain"), "仅打包干净的 R1 提交")
    audit = git_check()
    names = (ROOT / MANIFEST).read_text().splitlines()
    current = [
        d for d in ALLOWED if d not in ("artifacts/pic_core_r1/", "docs/pic_core_r1/")
    ]
    current.extend(["docs/pic_core_r1/licenses/", "docs/pic_core_r1/conventions.md"])
    tracked = git("ls-tree", "-r", "--name-only", head, "--", *current).splitlines()
    require(sorted(set(names)) == names == sorted(tracked), "请逐项审查发布清单")
    files = {}
    for name in names:
        p = ROOT / name
        require(name.startswith(ALLOWED) and not p.is_symlink() and p.is_file(), name)
        files[name] = p.read_bytes()
    for line in files[ART + "evidence.sha256"].decode().splitlines():
        h, name = line.split("  ", 1)
        require(digest(files[name]) == h, name)
    proof = json.loads(files[ART + "records/verification.json"])
    fresh = json.loads(files[ART + "fresh/verification.json"])
    require(
        proof["mode"] == "records"
        and not proof["executed_backend"]
        and not proof["production"]
        and fresh["mode"] == "fresh"
        and fresh["executed_backend"]
        and len(fresh["production"]) == 3
        and fresh["exit_code"] == proof["exit_code"] == 0,
        "fresh/records",
    )
    require(
        proof["producer_receipt_sha256"]
        == digest(files[ART + "fresh/verification.json"])
        and proof["manifest_sha256"] == digest(files[ART + "fresh/manifest.sha256"]),
        "receipt binding",
    )
    for name, h in fresh["inputs"].items():
        require(digest(files[name]) == h, name)
    for name, h in fresh["evidence"].items():
        require(digest(files[ART + "fresh/" + name]) == h, name)
    mutations = json.loads(files[ART + "mutations/probes.json"])
    require(
        not mutations["manifest_used"]
        and mutations["checks"] == len(mutations["rejections"]) == 17
        and all(m["rejected"] for m in mutations["rejections"]),
        "semantic tests",
    )
    require(list(proof["gates"]) == ["G" + str(i) for i in range(7)], "missing gates")
    require(all(v["state"] == "PASS" for v in proof["gates"].values()), "verification")
    require(sha(legacy_path()) == ZIP_SHA, "原始 ZIP 已改变")
    files["legacy/" + LEGACY] = legacy_path().read_bytes()

    # 两个顶层入口与内部页面使用相同内容，只按位置重定位相对链接。
    html = render()
    require(html.encode() == files[ART + "index.html"], "HTML 与证据不对应")
    html = re.sub(
        r'href="([^"#]+)"',
        lambda m: 'href="' + resolve(ART + "index.html", m[1]) + '"',
        html,
    )
    files["index.html"] = html.replace(
        "</nav>", '<a href="README.md">安装与复核</a></nav>'
    ).encode()
    files["README.md"] = re.sub(
        r"\]\(([^)]+)\)",
        lambda m: "](" + resolve(DOC + "README.md", m[1]) + ")",
        files[DOC + "README.md"].decode(),
    ).encode()
    inventory = files["packages/pic_core/wheels.csv"]
    deps = {"wheels.csv": inventory}
    for row in csv.DictReader(StringIO(inventory.decode())):
        name = row["wheel"]
        require(Path(name).name == name and name.endswith(".whl"), name)
        if row["name"] == "pic-core":
            data = files[ART + "wheels/" + name]
        else:
            require(not (wheels / name).is_symlink(), name)
            data = deps[name] = (wheels / name).read_bytes()
        require(len(data) == int(row["bytes"]) and digest(data) == row["sha256"], name)
    require(len(deps) == 40, "需要 39 个第三方 wheel")
    notice = "docs/pic_core_r1/licenses/scikit-rf-1.13.0.txt"
    deps[notice] = files[notice]
    deps["README.md"] = (
        "# R1 修订版 1.0.1 运行依赖\n\n仅验收 macOS arm64 CPython 3.13.13。"
        "与主包并排解压，在主包中按 README.md 安装。"
        "39 个第三方 wheel 保留原始许可和声明。wheels.csv 还列出位于主包的 pic-core。"
        "另见 docs/pic_core_r1/licenses/scikit-rf-1.13.0.txt。\n"
    ).encode()
    meta = dict(
        project="OptoBench PIC Core R1 修订版",
        revision_base=audit["revision_base"],
        pic_core="1.0.1",
        commit=head,
        base=BASE,
        source_archive=LEGACY,
        source_sha256=ZIP_SHA,
        platform=proof["platform"],
        python=proof["python"],
        dependency_directory=DEPS,
        third_party_wheels=39,
        git_audit=audit,
        local_links_checked=check_links(files),
    )
    files["BUILD.json"] = (
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n"
    ).encode()
    print(json.dumps(meta, ensure_ascii=False))
    return files, deps


def archive(path, folder, files, stamp):
    lines = "".join(f"{digest(files[k])}  {k}\n" for k in sorted(files))
    members = {**files, "SHA256SUMS.txt": lines.encode()}
    with ZipFile(path, "x") as z:
        for name, data in sorted(members.items()):
            entry = ZipInfo(folder + "/" + name, stamp)
            entry.external_attr = 0o100644 << 16
            entry.compress_type = (
                ZIP_STORED if name.endswith((".whl", ".zip")) else ZIP_DEFLATED
            )
            z.writestr(entry, data)
    with ZipFile(path) as z:
        require(len(z.namelist()) == len(members), "重复项")
        for name, data in members.items():
            require(z.read(folder + "/" + name) == data, name)
    return f"{sha(path)}  {path.name}\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wheelhouse", type=Path, required=True)
    p.add_argument("--dest", type=Path, required=True)
    args = p.parse_args()
    head = git("rev-parse", "HEAD")
    stamp = time.gmtime(int(git("show", "-s", "--format=%ct", head)))[:6]
    dest = args.dest.resolve()
    require(not dest.is_relative_to(ROOT), "选择工作树外的发布目录")
    dest.mkdir(exist_ok=True, parents=True)
    folder = "OptoBench-PIC-Core-R1-rev1-" + head[:9]
    main_zip = dest / (folder + ".zip")
    dep_zip = dest / ("OptoBench-" + DEPS + "-" + head[:9] + ".zip")
    hashes = dest / (folder + ".sha256")
    for dst in (main_zip, dep_zip, hashes):
        require(not dst.exists() and not dst.is_symlink(), dst)
    files, deps = gather(head, args.wheelhouse.resolve())
    lines = archive(main_zip, folder, files, stamp) + archive(
        dep_zip, DEPS, deps, stamp
    )
    with hashes.open("x") as f:
        f.write(lines)
    print(lines, end="")


if __name__ == "__main__":
    main()
