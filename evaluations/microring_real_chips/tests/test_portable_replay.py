import json
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from evaluations.microring_real_chips.checks.portable_example import (
    CV_ATOL, NAMES, PREDICTION_ATOL, RESULTS, check_request, compare, replay,
)


class PortableReplayTest(unittest.TestCase):
    def test_frozen_examples(self):
        for name in NAMES:
            with self.subTest(name=name):
                result = replay(name)
                self.assertEqual(set(result["arms"]), {"Qold", "Min", "Rold", "Qextra", "Rextra"})

    def test_changed_model_reply_fails_whole_file_hash(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "verification.json").write_bytes((RESULTS / "verification.json").read_bytes())
            folder = root / "examples"
            folder.mkdir()
            example = json.loads((RESULTS / "examples/coherent.json").read_bytes())
            example["wire"]["Qold.json"]["raw"] += " "
            (folder / "coherent.json").write_text(json.dumps(example))
            with self.assertRaisesRegex(ValueError, "archived file digest"):
                replay("coherent", root)

    def test_regenerated_request_validates_inputs_order_and_fit(self):
        example = json.loads((RESULTS / "examples/coherent.json").read_bytes())
        request = example["wire"]["Qextra.intent.json"]["request"]

        def compare_edit(edit):
            modified = deepcopy(request)
            view = json.loads(modified["messages"][1]["content"])
            edit(view)
            modified["messages"][1]["content"] = json.dumps(view)
            check_request(request, modified)

        def shift_amplitude(view, delta):
            view["templates"]["under"]["amplitude"][0] += delta

        def shift_cv(view, delta):
            view["appendix"]["rows"][0][4] += delta

        def shift_observation(view):
            view["start"]["initial"]["values"][0] += 1e-12

        def swap_candidates(view):
            view["templates"] = dict(reversed(view["templates"].items()))

        compare_edit(lambda v: shift_amplitude(v, PREDICTION_ATOL / 2))
        compare_edit(lambda v: shift_cv(v, CV_ATOL / 2))
        for edit, field in ((lambda v: shift_amplitude(v, PREDICTION_ATOL * 2), "amplitude"),
                            (lambda v: shift_cv(v, CV_ATOL * 2), "appendix"),
                            (shift_observation, "initial"), (swap_candidates, "display order")):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                compare_edit(edit)

    def test_answers_require_exact_decisions_probability_and_shape(self):
        for before, after in [
            ({"verdict": "under"}, {"verdict": "over"}),
            ({"model": "mismatch"}, {"model": "single_sufficient"}),
            ({"p_under": 0.5}, {"p_under": 0.50000000001}),
            ({"field": [[0.3, -0.1]]}, {"field": [[0.3]]}),
            ({"power": [1.0]}, {"power": [True]}),
            ({"phase": [0.0]}, {"phase": [float("nan")]}),
        ]:
            with self.subTest(before=before), self.assertRaises(ValueError):
                compare(before, after)


if __name__ == "__main__":
    unittest.main()
