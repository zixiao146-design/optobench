import copy
import tempfile
import unittest
from pathlib import Path
from benchmarks.microring_v02.common import encode
from benchmarks.microring_v02.simulate import AXES
from benchmarks.microring_v03.devices import capabilities,devices,reference_checks
from benchmarks.microring_v03.matrix import selection
from benchmarks.microring_v03.participant import Fitter
from benchmarks.microring_v03.protocol import Session,perform,replay
from benchmarks.microring_v03.settings import BUDGETS,allocation,sequences,weight,strata
from benchmarks.microring_v03.judge import score


class BenchmarkTests(unittest.TestCase):
    def scalar(self,mode="shared",level="mid"):
        return devices(44,("S3",level,mode),5)

    def test_symmetry_and_reference_thresholds(self):
        reference_checks()
        a,b=self.scalar()
        self.assertEqual(a.start,b.start)
        for act in ("phase_near","power_detail"):
            self.assertEqual(a.observed[act],b.observed[act])
        self.assertNotEqual(a.observed["reference"],b.observed["reference"])
        for mode,near,joint in (("known",True,True),("shared",False,True),("independent",False,False)):
            c=self.scalar(mode)[0]
            o=capabilities(c)
            self.assertEqual(o[("phase_near",)][1]>=3.29,near)
            self.assertEqual(o[("phase_near","reference")][1]>=3.29,joint)
            self.assertEqual(o[("reference",)][1],0)
        self.assertLess(capabilities(self.scalar("shared","high")[0])[("phase_near","reference")][1],3.29)

    def test_legacy_axes_and_masked_zero_field(self):
        a=devices(35,("S3","high","spectrum"),3)[0]
        self.assertEqual(a.start["actions"]["phase_near"]["x"],AXES["phase_near"])
        self.assertEqual(a.start["actions"]["phase_wing"]["x"],AXES["phase_wing"])
        a=self.scalar()[0]
        a.truth["a"]=a.truth["t"]
        a.observed["phase_near"]["values"]=[None]
        self.assertEqual(capabilities(a)[("phase_near","reference")][1],0)
        f=Fitter(a.start)
        self.assertEqual(f.raw(a.observed),.5)

    def test_private_fields_and_paired_replay(self):
        c=self.scalar()[0]
        f=Fitter(c.start,selection()["rule"])
        s=Session(c,3,"unit")
        for a in ("phase_near","reference","reference"):
            obs=s.exchange(f.request(a,s.history))
            self.assertEqual(obs["type"],"observation")
        self.assertTrue(obs["cached"])
        self.assertEqual(s.spent,3)
        s.exchange({"type":"stop"})
        s.exchange(f.answer(s.history,3))
        self.assertEqual(score(s),score(replay(c,s.events)))
        bad=copy.deepcopy(s.events)
        bad[2]["data"]["values"]=[10.]
        with self.assertRaises(ValueError):
            replay(c,bad)
        keys={"a","t","truth","branch","difficulty","mechanism","group","seed","index","ordinal","binding"}
        def fields(value):
            if isinstance(value,dict):
                return set(value).union(*(fields(v) for v in value.values()))
            if isinstance(value,list):
                return set().union(*(fields(v) for v in value))
            return set()
        self.assertFalse(fields(s.start)&keys)
        fail=Session(c,1,"unit").exchange(f.request("phase_near",{}))
        self.assertEqual(fail,{"type":"error","code":"over_budget","remaining":1})

    def test_precommit_and_cold_start(self):
        c=self.scalar()[0]
        f=Fitter(c.start)
        s=Session(c,3,"test")
        self.assertEqual(s.exchange({"type":"commit","order":["reference","phase_near"]})["type"],"committed")
        self.assertEqual(s.exchange(f.request("phase_near",{}))["code"],"order_mismatch")
        self.assertEqual(s.spent,0)
        scores=[]
        for order in ("reference,phase_near","phase_near,reference"):
            z,_=perform(c,3,"probe:"+order,f,{},"test")
            scores.append(score(z))
        self.assertEqual(scores[0]["field_rmse"],scores[1]["field_rmse"])
        self.assertEqual(scores[0]["p_under"],scores[1]["p_under"])
        self.assertAlmostEqual(sum(map(weight,strata())),1)
        self.assertEqual([len(sequences(b)) for b in BUDGETS],[1,3,7,15,29])
        self.assertEqual(len(allocation("sealed")),1408)
