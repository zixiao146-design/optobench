import json
import unittest
from unittest.mock import patch
import numpy as np
from benchmarks.microring_v03 import model_trial
from benchmarks.microring_v03.devices import devices,capabilities
from benchmarks.microring_v03.matrix import selection
from benchmarks.microring_v03.participant import Fitter
from benchmarks.microring_v03.protocol import Session
from evaluations.microring_qwen.adjudicate import parsed,row
from evaluations.microring_qwen.experiment import check_numeric_transform
from evaluations.microring_qwen.history import demo
from evaluations.microring_qwen.messages import payload,ORIGINAL
from evaluations.microring_qwen.statistics import Groups


class PublicInterface(unittest.TestCase):
    def setUp(self):
        self.case=devices(454,("S3","mid","independent"),4)[0]
        self.fit=Fitter(self.case.start,selection()["rule"])
        self.s=Session(self.case,3,"public-test")
        self.s.exchange(self.fit.request("phase_near",{}))

    def test_original_request_including_system_and_tools(self):
        for choose in (False,True):
            legal=["reference"] if choose else []
            reply={"action":"stop"} if choose else {"model":"undetermined","verdict":"undetermined","p_under":.5}
            response={"message":{"content":json.dumps(reply)}}
            with patch.object(model_trial,"api",return_value=response) as call:
                model_trial.model(self.s.start,self.s.history,legal,self.fit,choose,[])
            baseline=call.call_args.args[1]
            self.assertEqual(baseline,payload(self.s.start,self.s.history,self.fit,"select" if choose else "B",ORIGINAL,legal))

    def test_candidate_order_and_placebo(self):
        check_numeric_transform(self.s.start,self.s.history,self.fit)
        for order in (ORIGINAL,tuple(reversed(ORIGINAL))):
            views={}
            for arm in ("B","C","D"):
                body=payload(self.s.start,self.s.history,self.fit,arm,order)
                content=json.loads(body["messages"][1]["content"])
                self.assertEqual(list(content["templates"]),list(order))
                self.assertEqual(content["paid"],self.s.history)
                views[arm]=content
            self.assertNotIn("supplement",views["B"])
            c,d=[views[a]["supplement"] for a in ("C","D")]
            self.assertEqual(set(c),{"columns","frame","coherent","units","rows"})
            self.assertEqual([r[:5] for r in c["rows"]],[r[:5] for r in d["rows"]])
            self.assertEqual(d["rows"][0][1:],d["rows"][2][1:])
            for line in c["rows"]:
                self.assertIn(line[2],("opening","phase_near"))
                if line[2]=="phase_near":
                    self.assertIsNone(line[7])
                    self.assertEqual(line[5],[None])
            self.assertNotIn("holdout",json.dumps(c))

    def test_stop_denominator_and_failure_retention(self):
        scores=demo()
        self.assertTrue(scores["stop"]["score"]["abstained"])
        mark=row(self.s,capabilities(self.case),valid=False)
        self.assertFalse(mark["valid"] or mark["joint"])
        self.assertTrue(mark["protocol_fail"])
        self.assertEqual(mark["cost"],2)
        for p in (True,float("nan"),1.1):
            with self.assertRaises(ValueError):
                parsed({"verdict":"under","p_under":p,"model":"mismatch"})

    def test_stratified_pairing(self):
        rows=[{"group":str(i),"cell":"S1/low/spectrum"} for i in range(4)]
        group=Groups(rows)
        shared=group.effect(np.zeros(4),np.ones(4))
        self.assertEqual([shared[k] for k in ("estimate","ci_low","ci_high")],[0.,0.,0.])
        self.assertIsNone(group.effect(np.ones(4),np.zeros(4))["estimate"])
        with self.assertRaises(ValueError):
            Groups(rows+rows[:1])
