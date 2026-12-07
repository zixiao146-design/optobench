import unittest

from benchmarks.microring_v02.common import CONFIG, encode
from benchmarks.microring_v02.grade import grade
from benchmarks.microring_v02.methods import Estimator
from benchmarks.microring_v02.physics import regression
from benchmarks.microring_v02.protocol import Session, perform, replay
from benchmarks.microring_v02.simulate import cases_for_group, oracle, sampling


class OptoBenchV02(unittest.TestCase):
    def test_physics_and_block_guard(self):
        self.assertLess(regression()["max_swapped_power_diff"],1e-12)
        coarse,axes,holdout=sampling()
        for x in [*coarse,*(x for points in axes.values() for x in points)]:
            self.assertGreaterEqual(min(abs(x-y) for y in holdout),CONFIG["block_guard_rad"]-1e-7)

    def test_strict_twins_have_identical_numeric_exchange(self):
        a,b=cases_for_group(229,0,32)
        self.assertNotEqual(a.truth["branch"],b.truth["branch"])
        self.assertEqual(encode(a.start),encode(b.start))
        self.assertEqual(encode(a.observed),encode(b.observed))
        for case in (a,b):
            session=perform(case,4,"fixed")
            result=grade(replay(case,session.events),oracle(case))
            self.assertTrue(result["strict"])
            self.assertEqual(result["p_under"],.5)
            self.assertFalse(result["unsupported_unique"])

    def test_over_budget_cache_and_tamper(self):
        case=cases_for_group(229,1,32)[0]
        s=Session(case,0)
        solver=Estimator(s.start)
        req=solver.forecast_message("phase_near",solver.posterior({}))
        result=s.exchange(req)
        self.assertEqual(result["code"],"over_budget")
        self.assertNotIn("data",result)
        paid=Session(case,2)
        first=paid.exchange(req)
        cached=paid.exchange(req)
        self.assertEqual(first["data"],cached["data"])
        self.assertEqual(paid.spent,2)
        self.assertTrue(cached["cached"])
        paid.exchange({"type":"stop"})
        paid.exchange(solver.final(paid.history,paid.spent))
        self.assertEqual(replay(case,paid.events).answer,paid.answer)
        paid.events[2]["spent"]=8
        with self.assertRaises(ValueError):
            replay(case,paid.events)

    def test_nominal_good_case_and_fixed_observation_ablation(self):
        case=cases_for_group(25110713,1,32)[0]
        s=perform(case,2,"fixed")
        fixed=perform(case,2,"fixed_single",fixed_actions=list(s.history))
        self.assertEqual(s.history,fixed.history)
        self.assertTrue(grade(s,oracle(case))["joint_success"])
        private_keys={"mechanism","difficulty","group","truth","split_injected","device"}
        self.assertFalse(private_keys & s.start.keys())
