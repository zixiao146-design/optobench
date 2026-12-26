"""Small regressions. Heavier, installed-package checks are in tools/pic_workbench_r4/qualify.py."""

import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from pic_workbench import Workbench
from pic_workbench.project import check, example, load, binding, edit
from pic_workbench.numerics import grids, verification_cost
from pic_workbench.storage import get


class Contract(unittest.TestCase):
    def test_identity(self):
        p = example()
        a = binding(p)
        b = binding(edit(p, "minimum", 0.9, "normalized"))
        self.assertNotEqual(a["requirements"], b["requirements"])
        self.assertEqual(a["response"], b["response"])
        for k, v, unit in (
            ("front.trim", 0.2, "rad"),
            ("points", 80, "count"),
            ("start_nm", 1549, "nm"),
        ):
            self.assertNotEqual(a["response"], binding(edit(p, k, v, unit))["response"])
        self.assertEqual(p, example())
        for k, v, unit in (
            ("front.ng", 4, "1"),
            ("front.trim", 0.2, "V"),
            ("minimum", True, "normalized"),
        ):
            with self.assertRaises(ValueError):
                edit(p, k, v, unit)

    def test_unknown(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.json"
            path.write_text('{"a":1,"a":2}')
            with self.assertRaisesRegex(ValueError, "DUPLICATE"):
                load(path)
            wb = Workbench(Path(tmp) / "work")
            event = wb.call("project.import", document=example(template="hybrid"))
            self.assertEqual(event["model_scope"], "UNKNOWN")
            self.assertEqual(
                wb.call("memory.record", name="bad")["execution"], "REJECTED"
            )
            self.assertEqual(
                wb.call("project.import", document=example())["execution"], "REJECTED"
            )
            self.assertEqual(wb.call("budget.plan")["execution"], "REJECTED")
            self.assertEqual(wb.call("task.resume")["audit"]["spent"]["forward"], 0)
            self.assertEqual(get(wb.path / "state.json")["head"], event["revision"])

    def test_grid(self):
        p = edit(example(), "points", 49, "count")
        self.assertEqual(grids(p), (49, 257, 513, 1025, 2049))
        self.assertEqual(verification_cost(p)["points"], 7786)
        p["wavelength"]["stop_nm"] = 1549.9400000000003
        with self.assertRaises(ValueError):
            check(p)

    def test_no_mutable_discovery(self):
        wb = Workbench(".")
        a = wb.call("capabilities")["data"]
        a["ports"]["ring"].clear()
        self.assertTrue(wb.call("capabilities")["data"]["ports"]["ring"])
