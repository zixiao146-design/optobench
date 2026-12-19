"""Public Python-only verifier with opt-in full archive replay for the curator."""

import os
from pathlib import Path
import argparse
import sys

root = Path(__file__).resolve().parents[1]
os.chdir(root)
sys.path[:0] = [str(root), str(root / "src")]
sys.dont_write_bytecode = True
from benchmarks.v11.review.__main__ import main  # noqa: E402

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--full", action="store_true", help="需本机只读裁判档案")
    full = cli.parse_args().full
    sys.argv = [sys.argv[0]] + ([] if full else ["--public"])
    main()
