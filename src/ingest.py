from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def cmapss_columns() -> list[str]:
    # 26 columns total: 2 ids + 3 operating settings + 21 sensors
    cols = ["unit_id", "cycle"]
    cols += [f"op_setting_{i}" for i in range(1, 4)]
    cols += [f"sensor_{i}" for i in range(1, 22)]
    return cols


def read_cmapss_txt(path: Path) -> pd.DataFrame:
    """
    C-MAPSS txt files are space-separated with occasional extra spaces.
    Use delim_whitespace=True and drop any empty columns if they appear.
    """
    df = pd.read_csv(path, delim_whitespace=True, header=None)
    # Some versions include trailing empty column due to spacing; drop if present
    df = df.dropna(axis=1, how="all")

    expected_cols = cmapss_columns()
    if df.shape[1] != len(expected_cols):
        raise ValueError(
            f"{path.name}: expected {len(expected_cols)} columns, got {df.shape[1]}. "
            "Check that you're using standard C-MAPSS files (train/test)."
        )

    df.columns = expected_cols
    return df


def ingest(dataset: str, raw_dir: Path, out_dir: Path) -> None:
    train_path = raw_dir / f"train_{dataset}.txt"
    test_path = raw_dir / f"test_{dataset}.txt"
    rul_path = raw_dir / f"RUL_{dataset}.txt"

    for p in [train_path, test_path, rul_path]:
        if not p.exists():
            raise FileNotFoundError(f"Missing file: {p}")

    out_dir.mkdir(parents=True, exist_ok=True)

    train_df = read_cmapss_txt(train_path)
    test_df = read_cmapss_txt(test_path)

    # RUL file has 1 column (RUL per unit in test set)
    rul_df = pd.read_csv(rul_path, header=None, names=["rul"])

    train_out = out_dir / f"{dataset}_train_raw.csv"
    test_out = out_dir / f"{dataset}_test_raw.csv"
    rul_out = out_dir / f"{dataset}_rul_raw.csv"

    train_df.to_csv(train_out, index=False)
    test_df.to_csv(test_out, index=False)
    rul_df.to_csv(rul_out, index=False)

    print("Ingestion complete:")
    print(f"  Train: {train_out}  rows={len(train_df):,} cols={train_df.shape[1]}")
    print(f"  Test : {test_out}  rows={len(test_df):,} cols={test_df.shape[1]}")
    print(f"  RUL  : {rul_out}  rows={len(rul_df):,} cols={rul_df.shape[1]}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="FD001", help="FD001, FD002, FD003, FD004")
    parser.add_argument("--raw-dir", default="data/raw", help="Folder with NASA txt files")
    parser.add_argument("--out-dir", default="data/processed", help="Output folder for readable raw CSVs")
    args = parser.parse_args()

    ingest(
        dataset=args.dataset,
        raw_dir=Path(args.raw_dir),
        out_dir=Path(args.out_dir),
    )


if __name__ == "__main__":
    main()
