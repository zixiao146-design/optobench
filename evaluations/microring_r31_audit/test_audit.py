"""人工输入只含协议字段和标量分数，不创建器件、题面、拟合或模型请求。"""

import json
import math
import unittest

from evaluations.microring_physical_reasoning_r3 import messages
from .core import SETS, canon, pair, holm
from .fits import select, split_terms, judge_summary
from .probability import extract


def packet(old=False):
    if old:
        return dict(verdict="under", model="single_sufficient", p_under=0.5)
    return dict(
        shape=False,
        adequate="yes",
        mechanisms=["split", "single"],
        branch="under",
        p=0.5,
        width=0,
        center=0,
    )


def parse_text(old, s, reason="stop", tokens=50):
    # 仅读本地解析函数需要的三个元数据和字符串。
    w = dict(
        done=True, done_reason=reason, message={"content": s}, prompt_eval_count=tokens, eval_count=10
    )
    config = dict(
        format=messages.SCHEMA if old else messages.schema(False),
        options=dict(num_ctx=256, num_predict=32),
    )
    return messages.parse(dict(error=None, seconds=0, raw=json.dumps(w)), config)


class Parser(unittest.TestCase):
    def test_range_both_versions(self):
        for old, k in ((False, "p"), (True, "p_under")):
            for x in (0, 0.01, 0.5, 0.99, 1):
                with self.subTest(old=old, x=x):
                    text = json.dumps({**packet(old), k: x})
                    self.assertEqual(parse_text(old, text)["decision"]["p"], x)
                    self.assertEqual(extract(text, k)[0], "明写半数" if x == 0.5 else "其他数值")

    def test_no_defaults(self):
        for old, k in ((False, "p"), (True, "p_under")):
            v = packet(old)
            v.pop(k)
            self.assertEqual(extract(json.dumps(v), k)[0], "缺字段")
            for s in [
                json.dumps(v),
                "null",
                "{",
                "",
                json.dumps(packet(old))[:-1] + ',"' + k + '":0}',
            ] + [
                json.dumps({**v, k: x})
                for x in (None, True, "0.5", -0.01, 1.01, float("nan"), float("inf"), [], {})
            ]:
                with self.subTest(old=old, s=s):
                    result = parse_text(old, s)
                    self.assertIsNone(result["decision"])
                    self.assertTrue(result["error"])

    def test_labels_and_conflict_survive(self):
        for old, k, b in ((False, "p", "branch"), (True, "p_under", "verdict")):
            for direction, p in (
                ("under", 0),
                ("over", 1),
                ("under", 0.5),
                ("over", 0.5),
                ("undetermined" if old else "both", 0.99),
            ):
                r = parse_text(old, json.dumps({**packet(old), b: direction, k: p}))["decision"]
                self.assertEqual(r["p"], p)
                self.assertEqual(r["branch"], "both" if direction == "undetermined" else direction)
            self.assertIsNone(parse_text(old, json.dumps({**packet(old), b: "unknown"}))["decision"])
        for label, expected in (
            ("undetermined", "unknown"),
            ("mismatch", "no"),
            ("single_sufficient", "yes"),
        ):
            r = parse_text(True, json.dumps({**packet(True), "model": label}))["decision"]
            self.assertEqual(r["adequate"], expected)

    def test_structure_truncation_context(self):
        for old in (True, False):
            text = json.dumps(packet(old))
            for r in (parse_text(old, text, reason="length"), parse_text(old, text, tokens=224)):
                self.assertIsNone(r["decision"])
                self.assertEqual(r["raw"], text)
        self.assertEqual(extract("", "p")[0], "空正文")
        self.assertEqual(extract('{"p":0.5,"p":0.5}', "p")[0], "非法正文")
        self.assertEqual(extract('{"p":0.500000000000000001}', "p")[0], "其他数值")

    def test_array_contract(self):
        for bad in (["single", "single"], ["wrong"]):
            self.assertIsNone(parse_text(False, json.dumps({**packet(), "mechanisms": bad}))["decision"])
        for items in ([], ["split", "neighbor"], ["neighbor", "single", "split"]):
            r = parse_text(False, json.dumps({**packet(), "mechanisms": items}))["decision"]
            self.assertEqual(r["mechanisms"], sorted(items))


class Measures(unittest.TestCase):
    def test_sets(self):
        self.assertEqual(len(set(SETS)), 7)
        self.assertEqual(canon(["split", "neighbor"]), "neighbor|split")
        self.assertNotEqual(canon(["single", "split", "neighbor"]), "neighbor|split")
        self.assertEqual(canon([]), "")
        for bad in ("single|single", "|split", "foo"):
            with self.assertRaises(ValueError):
                canon(bad)

    def test_paired_counts_and_multiplicity(self):
        r = pair([1, 1, 1, 0], [0, 0, 1, 0])
        self.assertEqual([r[k] for k in ("left_only", "right_only", "both", "neither")], [2, 0, 1, 1])
        self.assertEqual(r["p_exact"], 0.5)
        self.assertEqual(pair([1], [1])["p_exact"], 1.0)
        self.assertEqual(r, pair([0, 1, 1, 1], [0, 1, 0, 0]))
        v = [dict(p_exact=x) for x in (0.5, 0.01, 0.012)]
        holm(v)
        self.assertEqual([z["p_holm"] for z in v], [0.5, 0.03, 0.03])
        with self.assertRaises(ValueError):
            pair([0, 1], [1])

    def test_winner_must_be_recomputed(self):
        fit = {
            k: dict(chi2=x, k=n, bic=x + n * math.log(49))
            for k, x, n in (("single", 10, 5), ("split", 10, 6), ("neighbor", 5, 8))
        }
        self.assertEqual(select(fit, "bic"), ("single", {"single"}))
        self.assertEqual(select(fit, "chi2"), ("neighbor", {"neighbor"}))
        self.assertAlmostEqual(split_terms(fit, "single", "split", 49)["d_bic"], math.log(49))
        fit["split"]["chi2"] = 8
        self.assertEqual(select(fit, "chi2")[1], {"split", "neighbor"})

    def test_judge_thresholds(self):
        g = dict(
            kind="single",
            distance=dict(single=0, split=3.29, neighbor=5),
            log_odds=dict(single=0, split=9, neighbor=math.log(19)),
            support=["split", "single"],
            evidence="ambiguous",
            adequate="yes",
        )
        self.assertEqual(judge_summary(g), set(g["support"]))
        g["distance"]["split"] = 4
        g["log_odds"]["neighbor"] = 2
        g["support"].append("neighbor")
        g["evidence"] = "insufficient"
        self.assertEqual(judge_summary(g), set(g["support"]))


if __name__ == "__main__":
    unittest.main()
