"""All records and terminal replies in these tests are synthetic format fixtures."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path


from evaluations.microring_real_chips.acquire import atomic
from evaluations.microring_real_chips.binding import digest
from evaluations.microring_real_chips.checks.intake import artifact, prepare, public_case, SCHEMA
from evaluations.microring_real_chips.checks.intake_demo import fixture_case, fixture_claim
from evaluations.microring_real_chips.checks.requests import forbidden_keys
from evaluations.microring_real_chips.checks.scoring_r1 import score
from evaluations.microring_real_chips.checks.public_statistics_r1 import recount


def read(path):
    return json.loads(path.read_text())


class Intake(unittest.TestCase):
    def test_symlinked_packet_root_preserves_file_boundary(self):
        packet = self.root / "packet"
        packet.mkdir()
        alias = self.root / "packet-alias"
        alias.symlink_to(packet, target_is_directory=True)
        payload = b"fixture measurement"
        (packet / "trace.csv").write_bytes(payload)
        ref = {"file": "trace.csv", "sha256": hashlib.sha256(payload).hexdigest()}
        self.assertEqual(artifact(alias, ref), (packet / "trace.csv").resolve())
        outside = self.root / "other.csv"
        outside.write_bytes(payload)
        (packet / "escape.csv").symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "outside the packet"):
            artifact(alias, {**ref, "file": "escape.csv"})

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.study = dict(schema=SCHEMA, purpose="synthetic-format-fixture", target_split_mhz=5., cases=[])

    def case(self, centers=(-7., 4.)):
        c = fixture_case(self.root, len(self.study["cases"]) + 1, centers)
        self.study["cases"].append(c)
        return c

    def claim(self, c, key, method, value, **kwargs):
        return fixture_claim(self.root, c, key, method, value, **kwargs)

    def bind(self, name):
        manifest = self.root/"packet.json"
        atomic(manifest, self.study)
        return prepare(manifest, self.root/name)

    def test_pipeline_with_sufficient_insufficient_visible_and_negative(self):
        for direction in ("under", "over"):
            c = self.case()
            self.claim(c, "branch", "independent_coupling_calibration", direction)
            obs, _ = public_case(self.root, c)
            self.claim(c, "sufficiency", "calibrated_candidate_separation", True, input_sha256=digest(obs))
        third = self.case()
        obs, _ = public_case(self.root, third)
        self.claim(third, "sufficiency", "calibrated_candidate_equivalence", False, input_sha256=digest(obs))
        fourth = self.case()
        self.claim(fourth, "split", "registered_independent_repeat", "natural", centers_mhz=[-7, 4],
                   registration_tolerance_mhz=1.7)
        fifth = self.case((2.,))
        self.claim(fifth, "split", "independent_mode_resolved_port", "negative",
                   reference_resolution_mhz=.5, exclusion_limit_mhz=2)
        secondary = self.case()
        self.claim(secondary, "branch", "independent_coupling_calibration", "under")
        unknown = self.case()
        hidden = self.case((-30, 30))
        self.claim(hidden, "split", "registered_independent_repeat", "natural", centers_mhz=[-30, 30],
                   registration_tolerance_mhz=1.7)
        r = self.bind("bound")
        self.assertEqual(r["endpoint_counts"], {"E1": 3, "E2": 1, "negative": 1, "direction_only": 3})
        self.assertEqual(r["endpoint_clusters"]["E1"]["chip"], 3)
        self.assertEqual(r["admitted"], 6)
        bound = self.root/"bound"
        self.assertFalse((bound/"inputs"/(unknown["id"]+".json")).exists())
        self.assertEqual(r["cases"][-1]["endpoints"]["E2"], "registered pair not visible")
        for c in read(bound/"map.json"):
            uid = c["id"]
            obs = read(bound/"inputs"/(uid+".json"))
            self.assertFalse(forbidden_keys(obs))
            self.assertNotIn("fixture-", json.dumps(obs))
            n = len(obs["start"]["holdout_x"])
            answer = dict(p_under=.2, verdict="over", model="single_sufficient", power=[1.]*n, phase=[0.]*n,
                          field=[[1., 0.]]*n, cost=0)
            arm = dict(answer=answer, error=None, fit_failed=False, seconds=0, packet_sha256=digest(obs))
            atomic(self.root/"runs"/uid/"group.json", dict(input=digest(obs),
                   arms={k: arm for k in ("Qold", "Rold", "Min", "Qextra", "Rextra")}))
        bound_sha = hashlib.sha256((bound/"binding.json").read_bytes()).hexdigest()
        summary = score(bound, self.root/"runs", self.root/"results", expected_binding=bound_sha)
        self.assertEqual(summary["purpose"], "synthetic-format-fixture")
        self.assertEqual(summary["direction_only"]["windows"], 3)
        self.assertEqual(summary["E1"]["windows"], 3)
        self.assertEqual(summary["E2"]["windows"], 1)
        self.assertEqual(summary["negative_guard"]["Rextra"]["independent_chips_n"], 1)
        recount(self.root/"results", self.root/"recount")
        with self.assertRaises(FileExistsError):
            self.bind("bound")

    def test_rejected_certificates_and_historical_sources(self):
        reasons = []
        for variant in ("same_channel", "same_bytes", "misregistered", "tampered", "historical", "underresolved",
                        "wrong_observation", "wrong_method", "wrong_role"):
            c = self.case()
            cl = self.claim(c, "branch", "independent_coherent_port", "over")
            if variant == "same_channel":
                cl["evidence"].update(acquisition=c["measurement"]["acquisition"], channel="power")
            elif variant == "same_bytes":
                cl["evidence"] = {**c["measurement"], "channel": "other"}
            elif variant == "misregistered":
                cl["scope"]["condition"] = "other temperature"
            elif variant == "tampered":
                (self.root/cl["evidence"]["file"]).write_text("changed")
            elif variant == "historical":
                c["source"] = "5083349"
            elif variant == "underresolved":
                self.claim(c, "split", "independent_mode_resolved_port", "negative",
                           reference_resolution_mhz=8, exclusion_limit_mhz=2)
            elif variant == "wrong_observation":
                self.claim(c, "sufficiency", "calibrated_candidate_equivalence", False, input_sha256="wrong")
            elif variant == "wrong_method":
                cl["method"] = "minimum_residual_of_visible_spectrum"
            elif variant == "wrong_role":
                cl["role"] = "participant"
            reasons.append(variant)
        r = self.bind("excluded")
        self.assertEqual(r["admitted"], 0)
        self.assertEqual(len([c for c in r["cases"] if c.get("excluded")]), len(reasons))

    def test_chip_clusters_have_canonical_identity_and_one_primary_team(self):
        first = self.case()
        second = self.case()
        first["chip"] = "chip1"
        with self.assertRaisesRegex(ValueError, "globally namespaced"):
            self.bind("invalid-local-name")
        first["chip"] = second["chip"]
        second["lab"] = "other-team"
        with self.assertRaisesRegex(ValueError, "one primary source/team"):
            self.bind("two-teams-one-chip")

    def test_demo_cannot_be_promoted_by_just_changing_study_purpose(self):
        c = self.case()
        self.claim(c, "branch", "independent_coherent_port", "over")
        self.study["purpose"] = "prospective"
        report = self.bind("relabeled-example")
        self.assertEqual(report["admitted"], 0)
        self.assertIn("synthetic", report["cases"][0]["excluded"])

    def test_duplicate_cases_refused(self):
        c = self.case()
        self.study["cases"].append(copy.deepcopy(c))
        with self.assertRaisesRegex(ValueError, "unique"):
            self.bind("duplicate")
        self.assertFalse((self.root/"duplicate").exists())


if __name__ == "__main__":
    unittest.main()
