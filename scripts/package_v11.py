"""Build an offline v1.1 release from a clean commit and its Python wheel.

For local maintainers only. Needs git and pandoc. Public use needs only Python.
"""

import argparse
import datetime
import hashlib
import html
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import posixpath
import re
import subprocess
from urllib.parse import urlsplit, unquote
import zipfile

ALLOW = (
    ".gitignore",
    "README.md",
    "STATUS.md",
    "LICENSE",
    "pyproject.toml",
    "src/optobench",
    "benchmarks/v1",
    "benchmarks/v11",
    "docs/v1",
    "docs/v1.1",
    "tests",
    "examples/v11_client.py",
    "examples/v1_client.py",
    "examples/third_party.py",
    "benchmarks/microring/run.py",
    "benchmarks/microring/freeze.json",
    "scripts/verify_v1.py",
    "scripts/verify_v11.py",
    "scripts/package_v11.py",
)
DENY = (
    "__pycache__",
    ".env",
    ".sqlite",
    "/private",
    "/sessions/",
    "/official/",
    "/seed",
    "/test.jsonl",
    "/first.json",
    "/requests",
    "/archive.json",
    "/validation.json",
)
NAV = (
    ("index.html", "OptoBench 1.1"),
    ("README.html", "快速入门"),
    ("docs/v1.1/report.html", "研究结论"),
    ("docs/v1.1/examples.html", "六类例题"),
    ("docs/v1.1/protocol.html", "工具协议"),
    ("docs/v1.1/data.html", "数据与核验"),
    ("docs/v1.1/preregistration.html", "预注册"),
)
CSS = """
:root{color:#153344;background:#f7faf9}
*{box-sizing:border-box}
body{font:16px/1.75 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;margin:0}
main,.top,footer{max-width:1160px;margin:auto;padding:18px 36px}
.top{display:flex;flex-wrap:wrap;gap:10px 26px;align-items:center;border-bottom:1px solid #d3e2df}
.top a{font-size:15px;text-decoration:none}.top a:first-child{font-size:21px;font-weight:740;color:#153344;margin-right:auto}
a{color:#00685f;text-underline-offset:4px}a:hover{text-decoration:underline}
footer{font:13px/1.85 ui-monospace,monospace;color:#506374;overflow-wrap:anywhere}
h1{font-size:clamp(28px,4vw,38px);line-height:1.3;letter-spacing:-.8px;margin:16px 0 24px}
h2{font-size:23px;line-height:1.4;margin:36px 0 16px}h3{font-size:19px}
p,li,td{overflow-wrap:anywhere}
pre{overflow:auto;padding:16px;background:#113347;color:white;border-radius:8px}
code{font:14px/1.5 ui-monospace,monospace}
p>code,li>code{background:#e3eeec;color:#164550;padding:1px 4px;border-radius:4px}
.wrap{overflow:auto;border-top:2px solid #143347}
table{border-collapse:collapse;font-size:14px;width:100%;font-variant-numeric:tabular-nums;line-height:1.5}
th,td{padding:10px 12px;text-align:left;border-bottom:1px solid #dbe6e5;min-width:5em}
th{background:#e7f1ef;white-space:nowrap}td[style*="right"]{white-space:nowrap}
@media(max-width:720px){main,.top,footer{padding:14px}.top{gap:8px 16px}.top a:first-child{width:100%}}
@media print{.top{display:none}main{padding:0}table{font-size:10px}.wrap{overflow:visible}h2{break-after:avoid}}
"""


def ensure(test, why):
    if not test:
        raise ValueError(why)


def git(*args):
    return subprocess.check_output(["git", *args])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def take_snapshot(head, wheel):
    ensure(not git("status", "--porcelain"), "请先从干净工作树构建")
    raw = git("archive", "--format=zip", head, *ALLOW)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        files = {n: archive.read(n) for n in archive.namelist() if not n.endswith("/")}
    for n in files:
        ensure(not any(t in n for t in DENY), n)
    files["STATUS.md"] = files["STATUS.md"].split(b"<!-- V11-NEXT -->")[0].rstrip() + b"\n"
    for n, b in files.items():
        ensure(b"/" + b"Users/" not in b and b"/private" + b"/tmp" not in b, n)
    ensure(wheel.name == "optobench-1.1.0-py3-none-any.whl", "wrong wheel")
    info = "optobench-1.1.0.dist-info/"
    with zipfile.ZipFile(wheel) as z:
        ensure(len(z.namelist()) == len(set(z.namelist())), "duplicate entries")
        for n in z.namelist():
            if n.startswith("optobench/"):
                ensure(z.read(n) == files["src/" + n], n)
            else:
                ensure(n.startswith(info) and ".." not in n, n)
        ensure(
            z.read(info + "METADATA").rstrip().endswith(files["README.md"].rstrip()), "wheel README"
        )
        ensure(
            {k[4:] for k in files if k.startswith("src/optobench/")}
            == {n for n in z.namelist() if n.startswith("optobench/")},
            "incomplete wheel",
        )
    proof = json.loads(files["benchmarks/v11/results/verification.json"])
    for n, d in proof["files"].items():
        ensure(sha(files["benchmarks/v11/results/" + n]) == d, n)
    files[wheel.name] = wheel.read_bytes()
    return files


def reader(files, head):
    def nav(prefix=""):
        return (
            '<nav class="top">'
            + "".join(f'<a href="{prefix}{url}">{text}</a>' for url, text in NAV)
            + "</nav>"
        )

    footer = (
        f"<footer>OptoBench v1.1　·　{head}<br>MIT　·　Copyright © 2026 zixiao146-design</footer>"
    )
    for name, b in list(files.items()):
        if not name.endswith(".md"):
            continue
        body = subprocess.check_output(
            ["pandoc", "--from=gfm", "--to=html5", "--syntax-highlighting=none", "--wrap=none"],
            input=b,
        ).decode()
        body = re.sub(r'href="([^"]+)\.md(["#])', r'href="\1.html\2', body)
        body = re.sub(r'<a href="https?://[^"]+">(.+?)</a>', r"\1", body)
        body = body.replace("<table", '<div class="wrap"><table').replace(
            "</table>", "</table></div>"
        )
        prefix = "../../" if name.startswith("docs/") else ""
        title = html.escape(b.decode().splitlines()[0].lstrip("# "))
        files[
            name[:-3] + ".html"
        ] = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
        <meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · OptoBench</title>
        <style>{CSS}</style></head><body>{nav(prefix)}<main>{body}</main>{footer}</body></html>""".encode()
    # Preserve the exact original report under benchmarks/. This copy adds relative navigation.
    report = files["benchmarks/v11/results/index.html"].decode()
    links = """<p><a href="benchmarks/v11/results/cells.csv">六格 CSV</a>　·　
    <a href="benchmarks/v11/results/intervals.csv">母组配对区间</a>　·　
    <a href="benchmarks/v11/results/verification.json">复评收据</a>　·　
    <a href="STATUS.html">执行记录</a>　·　<a href="SHA256SUMS.txt">文件校验表</a></p>"""
    short = (
        CSS[CSS.index(".top{display:") : CSS.index("h1{")]
        + ".top{padding:8px 0 16px;margin-bottom:16px}"
    )
    report = report.replace("</style>", short + "</style>").replace("<main>", "<main>" + nav())
    report = report.replace("</header>", "</header>" + links).replace("</main>", footer + "</main>")
    files["index.html"] = report.encode()


class OfflineLinks(HTMLParser):
    def __init__(self, name, files):
        super().__init__()
        self.name, self.files = name, files

    def handle_starttag(self, tag, attrs):
        ensure(tag not in ("iframe", "script", "link", "object"), self.name)
        for key, value in attrs:
            if key not in ("href", "src"):
                continue
            url = urlsplit(value)
            ensure(not url.netloc and not url.scheme, value)
            if url.path:
                n = posixpath.normpath(
                    posixpath.join(posixpath.dirname(self.name), unquote(url.path))
                )
                ensure(
                    n in self.files or any(f.startswith(n + "/") for f in self.files),
                    (self.name, value),
                )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("wheel", type=Path)
    p.add_argument("destination", type=Path)
    args = p.parse_args()
    head = git("rev-parse", "HEAD").decode().strip()
    base = "OptoBench-v1.1-" + head[:9]
    out = args.destination / (base + ".zip")
    files = take_snapshot(head, args.wheel)
    reader(files, head)
    files["SHA256SUMS.txt"] = "".join(
        sha(files[n]) + "  " + n + "\n" for n in sorted(files)
    ).encode()
    for n, b in files.items():
        if n.endswith(".html"):
            parser = OfflineLinks(n, files)
            parser.feed(b.decode())
            parser.close()
    stamp = int(git("show", "-s", "--format=%ct", head))
    when = datetime.datetime.fromtimestamp(stamp, datetime.timezone.utc).timetuple()[:6]
    with zipfile.ZipFile(out, "x") as z:
        for n, b in sorted(files.items()):
            flags = zipfile.ZipInfo(base + "/" + n, when)
            flags.external_attr = 0o100644 << 16
            z.writestr(flags, b, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    print(out, len(files), out.stat().st_size, sha(out.read_bytes()))


if __name__ == "__main__":
    main()
