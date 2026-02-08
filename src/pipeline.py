from __future__ import annotations

import argparse
import subprocess
import sys
from typing import Iterable

from .utils import info, warn


def run_step(module: str, args: list[str]) -> None:
    cmd = [sys.executable, "-m", f"src.{module}", *args]
    info("RUN: " + " ".join(cmd))

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        # Print only the tail to avoid terminal spam
        if result.stdout:
            print("\n--- STDOUT (tail) ---")
            print(result.stdout[-2000:])
        if result.stderr:
            print("\n--- STDERR (tail) ---")
            print(result.stderr[-4000:])

        raise RuntimeError(f"Step failed: src.{module} (exit code {result.returncode})")



def run_pipeline(datasets: Iterable[str]) -> None:
    """
    For each dataset, run: ingest -> transform -> load_db
    """
    for ds in datasets:
        info(f"=== PIPELINE START: {ds} ===")
        run_step("ingest", ["--dataset", ds])
        run_step("transform", ["--dataset", ds])
        run_step("load_db", ["--dataset", ds, '--replace'])
        info(f"=== PIPELINE DONE: {ds} ===")


def main() -> None:
    """
    Orchestrate the full pipeline for one or many CMAPSS datasets.

    Examples:
      python -m src.pipeline --dataset FD001
      python -m src.pipeline --datasets FD001 FD002 FD003 FD004
    """
    parser = argparse.ArgumentParser(description="Run ingest->transform->load_db for datasets")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dataset", help="Single dataset, e.g. FD001")
    group.add_argument("--datasets", nargs="+", help="Multiple datasets, e.g. FD001 FD002 FD003 FD004")
    args = parser.parse_args()

    datasets = [args.dataset] if args.dataset else args.datasets
    run_pipeline(datasets)


if __name__ == "__main__":
    main()
