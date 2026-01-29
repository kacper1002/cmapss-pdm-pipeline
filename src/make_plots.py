from __future__ import annotations

import argparse
from pathlib import Path

from .plotting import (
    ensure_dir,
    plot_engine_total_cycles_hist,
    plot_measurement_counts_by_split,
    plot_rul_hist_from_clean,
    plot_sensor_trend_normalized_life,
)
from .utils import info


def main() -> None:
    """
    Generate Step 5 plots from:
    - query outputs in outputs/tables/
    - cleaned training CSV in data/processed/

    Returns
    -------
    None
    """
    parser = argparse.ArgumentParser(description="Generate plots for C-MAPSS project")
    parser.add_argument("--dataset", default="FD001", help="Dataset name (FD001–FD004)")
    parser.add_argument("--tables-dir", default="outputs/tables", help="Folder with query output CSVs")
    parser.add_argument("--processed-dir", default="data/processed", help="Folder with cleaned CSVs")
    parser.add_argument("--figures-dir", default="figures", help="Output folder for figures")
    parser.add_argument("--max-engines", type=int, default=30, help="Max engines to overlay on sensor plots")
    args = parser.parse_args()

    dataset = args.dataset
    tables_dir = Path(args.tables_dir)
    processed_dir = Path(args.processed_dir)
    figures_dir = Path(args.figures_dir)

    ensure_dir(figures_dir)

    # You may have slightly different filenames depending on how you sanitized query names.
    # Adjust here if needed.
    counts_csv = tables_dir / "Q1_Dataset_+_split_summary.csv"
    lifetimes_csv = tables_dir / "Q3_Lifecycle_length_per_engine_(train).csv"

    train_clean_csv = processed_dir / f"{dataset}_train_clean.csv"

    info("Making plots...")

    if counts_csv.exists():
        out = plot_measurement_counts_by_split(counts_csv, figures_dir)
        info(f"Wrote {out}")
    else:
        info(f"Skipped counts plot; missing file: {counts_csv}")

    if lifetimes_csv.exists():
        out = plot_engine_total_cycles_hist(lifetimes_csv, figures_dir)
        info(f"Wrote {out}")
    else:
        info(f"Skipped lifetimes plot; missing file: {lifetimes_csv}")

    if train_clean_csv.exists():
        out = plot_rul_hist_from_clean(train_clean_csv, figures_dir)
        info(f"Wrote {out}")

        # Two starter sensors that usually show some structure
        out = plot_sensor_trend_normalized_life(train_clean_csv, figures_dir, "sensor_2", max_engines=args.max_engines)
        info(f"Wrote {out}")

        out = plot_sensor_trend_normalized_life(train_clean_csv, figures_dir, "sensor_15", max_engines=args.max_engines)
        info(f"Wrote {out}")
    else:
        info(f"Skipped clean-data plots; missing file: {train_clean_csv}")

    info("Done.")


if __name__ == "__main__":
    main()
