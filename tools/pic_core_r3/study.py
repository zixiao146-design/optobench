from pathlib import Path
import argparse
from pic_models.r3.real import study
from pic_models.r3.io import read

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("phase", choices=["preflight", "holdout"])
    p.add_argument("raw", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--prior", type=Path)
    a = p.parse_args()
    cal = read(a.prior) if a.phase == "holdout" else None
    study(
        Path("artifacts/pic_core_r3/catalog"),
        a.raw,
        a.out,
        ["holdout"] if cal else ["dev", "selection"],
        cal,
    )
