"""按冻结分组和正式排程核对公开记录。绝不靠两张表的行号配对。"""

from collections import Counter, defaultdict
import gzip
import json

from .core import DOMAINS, LEGACY, PLANS, PRIMARY, R3, RESULTS, canon, check, digest, read, rows, sha

MODEL = ("Qold", "Q-A", "Q-B", "Q-C", "Q-D", "Q-E")
NUM = tuple(f"B{i}" for i in range(7))
JOINT = tuple("J-" + a[-1] for a in MODEL[1:])
ARMS = NUM + MODEL + JOINT
VARIANTS = ("swap", "wording", "unit", "shift", "reverse", "repeat", "noise", "rescan", "thinking")
LABELS = (
    "kind",
    "direction",
    "support",
    "eligible",
    "visible",
    "gold_shape",
    "gold_adequate",
    "evidence",
    "evidence_hash",
)


def validate(r):
    y = canon(r["support"])
    check(y and y == r["support"] and r["kind"] in y.split("|"), "支持集")
    pred = canon(r["mechanisms"])
    check(pred == r["mechanisms"], "提交集合未标准化")
    ok = r["valid"] == "1"
    if r["arm"] in LEGACY:
        check(not pred and not r["set_exact"] and not r["mechanism_ok"], "旧接口")
    else:
        check(int(r["set_exact"]) == int(ok and y == pred), "严格匹配")
        check(
            int(r["mechanism_ok"])
            == int(ok and (y == pred or (r["evidence"] == "insufficient" and not pred))),
            "原评分",
        )
    if r["kind"] == "single":
        goal = r["direction"] if int(r["sufficient"]) else "both"
        check(int(r["branch_ok"]) == int(ok and r["branch"] == goal), "原生方向")
    check(int(r["alarm"]) == int(r["adequate"] == "no"), "失配报警")


def same(r, b):
    keys = LABELS + (() if r["arm"] in LEGACY else ("sufficient", "phase", "input_hash"))
    check(all(r[k] == b[k] for k in keys), (r["group"], r["arm"], "跨臂标签或输入不等"))


def jobs():
    with gzip.open(RESULTS / "responses.jsonl.gz", "rt") as f:
        for line in f:
            yield json.loads(line)


class Archive:
    def __init__(self):
        self.ids = {}
        self.main = []
        self.numeric = {}
        self.decisions = defaultdict(dict)
        self.dev = Counter()
        self.models = {}
        self.joint = {}
        self.roster = []
        self.audit = {}
        self.load_numeric("development", {"development": 2000})
        self.load_numeric("sealed", {"sealed": 5000, **dict.fromkeys(DOMAINS, 120)})
        freeze = read(R3 / "freeze.json")
        committed = [(key, g) for g, key in self.ids.items() if key[0] != "development"]
        check(digest(committed) == freeze["private"]["group_assignment"], "分组顺序")
        self.load_jobs(freeze)
        self.audit.update(
            main=len(self.main),
            groups=len(committed),
            roster=len(self.roster),
            schedule_sha256=digest(self.roster),
            groups_sha256=digest(committed),
        )

    def load_numeric(self, stage, sizes):
        it = rows(stage + "-numeric")
        n = 0
        for panel, size in sizes.items():
            for i in range(size):
                main = panel == "sealed" and i < 1200
                plans = (PRIMARY,) if panel in DOMAINS else PLANS
                if panel == "sealed" and i < 80:
                    plans += ("noise", "rescan")
                for plan in plans:
                    for arm in NUM + (("B7",) if plan == "M7-1025" else ()):
                        r = next(it)
                        n += 1
                        check((r["panel"], r["plan"], r["arm"]) == (panel, plan, arm), (n, "数值顺序"))
                        if plan == PRIMARY and arm == "B0":
                            g = r["group"]
                            check(g not in self.ids, "组重复")
                            self.ids[g] = (panel, i)
                            if main:
                                self.main.append(g)
                        check(g == r["group"], "数值组错位")
                        if arm == "B0":
                            b = r
                        validate(r)
                        same(r, b)
                        if stage == "development":
                            if plan == PRIMARY and arm == "B6":
                                self.dev[r["support"]] += 1
                        elif arm == "B6":
                            self.numeric[g, plan] = {
                                k: r[k]
                                for k in LABELS
                                + (
                                    "phase",
                                    "sufficient",
                                    "input_hash",
                                    "mechanisms",
                                    "set_exact",
                                    "mechanism_ok",
                                    "validation_hash",
                                )
                            }
                        if main and plan == PRIMARY:
                            self.decisions[g][arm] = r
        check(next(it, None) is None, "多余数值行")
        self.audit[stage + "_rows"] = n

    def load_jobs(self, freeze):
        ledger = read(RESULTS / "ledger.json")
        check(
            ledger["replies_sha256"] == sha(RESULTS / "responses.jsonl.gz")
            and ledger["scored_sha256"] == sha(RESULTS / "models.csv.gz"),
            "公开响应",
        )
        it = rows("models")
        count = 0
        calls = 0
        seen = set()
        for job in jobs():
            g, p, plan, a, v, o = (job[k] for k in ("group", "panel", "plan", "arm", "variant", "order"))
            panel, i = self.ids[g]
            key = (g, plan, a, v)
            check(p == panel and key not in seen and 0 <= o < 6, "排程重复或域错位")
            seen.add(key)
            self.roster.append((p, i, plan, a, v, o))
            b = self.numeric[g, v if v in ("noise", "rescan") else plan]
            check(job["input_hash"] == b["input_hash"], "输入摘要")
            names = ("Q-D0", "Q-D") if a == "Q-D" else (a,)
            check(tuple(job["replies"]) == names, "缺答")
            calls += job["replies"][a]["calls"]
            if not v and a != "Qold" and plan == PRIMARY:
                names += ("J-" + a[-1],)
            for label in names:
                r = next(it)
                count += 1
                check(
                    (r["group"], r["panel"], r["plan"], r["arm"], r["variant"], int(r["order"]))
                    == (g, p, plan, label, v, o),
                    ("终端顺序", count),
                )
                validate(r)
                same(r, b)
                if not label.startswith("J-"):
                    reply = job["replies"][label]
                    self.models[g, plan, label, v] = r
                    ans = reply["decision"]
                    check(
                        int(r["valid"]) == int(ans is not None)
                        and all(reply[k] == r[k] for k in ("request_hash", "reply_hash")),
                        "答卷摘要",
                    )
                    check(
                        (not ans and r["p"] == "")
                        or (
                            ans
                            and canon(ans["mechanisms"]) == r["mechanisms"]
                            and ans["branch"] == r["branch"]
                            and ans["p"] == float(r["p"])
                            and ans["adequate"] == r["adequate"]
                            and r["shape"] == ("" if ans["shape"] is None else str(ans["shape"]))
                        ),
                        "入库决定",
                    )
                else:
                    self.joint[g, label] = r
                if panel == "sealed" and plan == PRIMARY and not v and label in ARMS:
                    self.decisions[g][label] = r
        check(
            next(it, None) is None and count == ledger["rows"] and calls == ledger["requests"],
            "模型行数",
        )
        check(digest(self.roster) == freeze["schedule"]["roster_sha256"], "冻结排程")
        check(
            set(self.decisions) == set(self.main)
            and all(set(x) == set(ARMS) for x in self.decisions.values()),
            "主组缺臂",
        )
        check(
            all((g, PRIMARY, "Q-C", v) in self.models for g in self.main[:80] for v in VARIANTS),
            "配对缺失",
        )
        self.audit.update(scored_rows=count, calls=calls, model_rows=len(self.models))
