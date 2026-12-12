"""R3.1 离线独立复算。"""

import argparse
from pathlib import Path
import sys

from .core import HERE, R3, SEED, DRAWS, check, inventory, sha, write


def guard(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.bind", "subprocess.Popen", "os.system"}:
        raise PermissionError("禁用网络和子进程")
    if (
        event == "import"
        and args[0].startswith("evaluations.microring_physical_reasoning_r3.")
        and args[0].split(".")[-1]
        in {"physics", "matrix", "ledger", "blind", "trial", "judge", "pilot", "schedule", "review"}
    ):
        raise PermissionError("禁用生成、推理和重新裁判入口")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--state", type=Path)
    mode.add_argument("--public-only", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    state = args.state.resolve(strict=True) if args.state else None
    out = args.out.resolve()
    check(
        not out.is_relative_to(R3) and (not state or not out.is_relative_to(state)), "输出不能写入输入"
    )
    out.mkdir(parents=True, exist_ok=True)
    check(not any(out.iterdir()), "请使用新目录")
    sys.addaudithook(guard)
    from .archive import Archive
    from .decisions import describe

    n = inventory(state)
    arc = Archive()
    chosen = describe(arc, out)
    info = dict(
        scope="全量" if state else "公开",
        published_files=n,
        input_manifest=sha(HERE / "inputs.json"),
        bootstrap=dict(draws=DRAWS, seed=SEED),
        archive=arc.audit,
        dev_choice=chosen,
    )
    if state:
        from .fits import decompose
        from .probability import trace

        info["b6"] = decompose(arc, out, state)
        info["probability"] = trace(arc, out, state)
    check(inventory(state) == n, "输入再验")
    info["hashes"] = {p.name: sha(p) for p in sorted(out.iterdir())}
    write(out / "verification.json", info)
    print("复算完成", info["scope"], len(info["hashes"]), "份表", out)


if __name__ == "__main__":
    main()
