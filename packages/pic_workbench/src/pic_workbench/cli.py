"""Small public control surface. All heavy results stay in the workspace."""

import argparse
import json
from pathlib import Path
from pic_models.r3.io import encode
from .workbench import Workbench
from .storage import rejected


def parser():
    p = argparse.ArgumentParser(
        prog="pic-workbench", description="本地 PIC 设计。全局参数放在子命令前。"
    )
    p.add_argument("--work", type=Path, default=Path("pic-work"), help="独立工程目录")
    p.add_argument("--library", type=Path, help="显式共享的方法目录，默认工程私有")
    commands = p.add_subparsers(dest="verb", required=True)
    for name in ["capabilities", "schema", "verify", "demo"]:
        commands.add_parser(name)
    ev = commands.add_parser("evaluate")
    ev.add_argument(
        "--only", choices=["response", "requirements"], default="requirements"
    )
    ev.add_argument("--fresh", action="store_true")
    tree = {}
    for title, group in dict(
        project="import show check export update",
        candidate="list save compare checkout",
        catalog="list show",
        study="sweep optimize sensitivity",
        budget="registry plan execute",
        memory="record query apply review",
        task="status resume",
    ).items():
        sub = commands.add_parser(title).add_subparsers(dest="method", required=True)
        for method in group.split():
            tree[title + "." + method] = sub.add_parser(method)
    for op in ["project.import", "project.export"]:
        tree[op].add_argument("file")
    u = tree["project.update"]
    u.add_argument(
        "key", help="实例.trim、minimum、maximum、points、start_nm 或 stop_nm"
    )
    u.add_argument("value", type=json.loads)
    u.add_argument("unit", choices=["rad", "normalized", "count", "nm"])
    for op in (
        "catalog.show",
        "candidate.save",
        "candidate.checkout",
        "memory.apply",
        "memory.review",
        "memory.record",
    ):
        tree[op].add_argument("name")
    tree["memory.query"].add_argument("--name")
    tree["memory.record"].add_argument(
        "--scope",
        dest="scope_name",
        choices=["user", "task", "project"],
        default="user",
    )
    c = tree["candidate.compare"]
    c.add_argument("left")
    c.add_argument("right", nargs="?")
    tree["study.sweep"].add_argument("--count", type=int, default=17)
    s = tree["study.sensitivity"]
    s.add_argument("--metric", choices=["minimum", "maximum", "mean"], default="mean")
    s.add_argument("--parameters", nargs="+", help="实例.trim 实例.ng 等")
    b = tree["budget.execute"]
    b.add_argument("plan", help="budget plan 返回的哈希")
    b.add_argument("--action", help="显式选择可用动作")
    return p


def main():
    args = vars(parser().parse_args())
    wb = Workbench(args.pop("work"), args.pop("library"))
    op = args.pop("verb")
    if "method" in args:
        op += "." + args.pop("method")
    event = wb.call(op, **args)
    if len(event.get("artifacts", [])) > 6:
        event.update(artifact_count=len(event.pop("artifacts")))
    try:
        line = encode(event)
    except (TypeError, ValueError) as e:
        event = rejected(op, e)
        line = encode(event)
    print(line.decode())
    return {"COMPLETED": 0, "REJECTED": 2, "BUDGET_EXHAUSTED": 3}.get(
        event["execution"], 4
    )
