"""Regression checks for the standalone publication verifier."""

import tempfile
from pathlib import Path
import unittest

from benchmarks.v11.review.public import verify_csv
from benchmarks.v11.review.archive import hashes


class Publication(unittest.TestCase):
    def test_csv_uses_header_order_without_losing_values_or_rows(self):
        rows = [{"hits": 2, "n": 3, "who": "a,b"}, {"hits": 0, "n": 1, "who": None}]
        valid = 'who,n,hits\n"a,b",3,2\n,1,0\n'
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "table.csv"
            file.write_text(valid)
            verify_csv(rows, file)
            for changed in (
                valid.replace("hits", "n"),
                valid.replace(",n,", ","),
                valid.replace(",3,2", ",2,3"),
                valid + ",1,0\n",
                valid.replace(",1,0\n", ""),
            ):
                file.write_text(changed)
                with self.assertRaises(ValueError):
                    verify_csv(rows, file)

    def test_manifest_does_not_follow_links(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "first"
            file.write_text("one")
            original = hashes(file.parent)
            file.write_text("two")
            self.assertNotEqual(original, hashes(file.parent))
            (file.parent / "copy").symlink_to(file)
            with self.assertRaisesRegex(ValueError, "link"):
                hashes(file.parent)
