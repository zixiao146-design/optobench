"""Run the OptoBench microring task from the repository root."""

from pathlib import Path

from optobench.microring.run import main

if __name__ == "__main__":
    raise SystemExit(main(Path(__file__).resolve().parents[2]))
