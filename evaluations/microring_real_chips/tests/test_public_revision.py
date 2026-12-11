import csv
import hashlib
import json
from pathlib import Path
import unittest

from evaluations.microring_real_chips.checks.verdict_consistency import counts

CHIPS = Path(__file__).resolve().parents[1]
ROOT = CHIPS.parents[1]


class PublicRevisionTests(unittest.TestCase):
    def test_archive_code_and_registered_inputs(self):
        config = json.loads((CHIPS / "freeze.json").read_text())
        exam = ROOT / "docs/microring-exam/freeze.json"
        self.assertEqual(hashlib.sha256(exam.read_bytes()).hexdigest(), config["history"])
        for folder, items in ((CHIPS, config["code"]), (CHIPS, config["inputs"]),
                              (ROOT, json.loads(exam.read_text())["sha256"])):
            for name, expected in items.items():
                with self.subTest(name=name):
                    self.assertEqual(hashlib.sha256((folder / name).read_bytes()).hexdigest(), expected)

    def test_released_verdict_counts(self):
        with (CHIPS / "results/sessions.csv").open(newline="") as source:
            result = counts(csv.DictReader(source))
        for arm, unique, tied in (("Qold", 90, 75), ("Rold", 0, 0),
                                  ("Qextra", 195, 188), ("Rextra", 0, 0)):
            with self.subTest(arm=arm):
                self.assertEqual(result[arm], dict(windows=304, valid=304, unique=unique, tied_unique=tied))

    def test_public_release_files_match_original_receipt(self):
        results = CHIPS / "results"
        receipt = json.loads((results / "verification.json").read_text())
        files = dict(receipt["verified_output_hashes"])
        for folder, entries in receipt["supplemental_output_sha256"].items():
            files.update({f"{folder}/{name}": checksum for name, checksum in entries.items()})
        for name, expected in files.items():
            with self.subTest(name=name):
                self.assertEqual(hashlib.sha256((results / name).read_bytes()).hexdigest(), expected)


if __name__ == "__main__":
    unittest.main()
