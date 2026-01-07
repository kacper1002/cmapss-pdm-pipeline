from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np 
import pandas as pd

from .utils import info,warn

ID_COLS = ['unit_id', 'cycle']

def load_raw_csvs(dataset: str, processed_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    train_path = processed_dir / f'{dataset}_train_raw.csv'
    test_path = processed_dir / f'{dataset}_test_raw.csv'
    rul_path = processed_dir / f'{dataset}_rul_raw.csv'

    for p in [train_path, test_path, rul_path]:
        if not p.exists():
            raise FileNotFoundError(f'Missing file: {p}')
        
    train_df = pd.read_csv(train_path)
    test_df = pd.read_csv(test_path)
    rul_df = pd.read_csv(rul_path)

    return train_df, test_df, rul_df

def standardize_dtypes(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df['unit_id'] = df['unit_id'].astype(int)
    df['cycle'] = df['cycle'].astype(int)

    for c in df.columns:
        if c not in ID_COLS:
            df[c] = pd.to_numeric(df[c], errors='coerce')

    return df

def drop_constant_columns(train_df: pd.DataFrame, test_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    """
    Drop columns that are constant in TRAIN set.
    (Using train to decide keeps it honest; Apply the same drop to test)
    """

    numer_cols = [c for c in train_df.columns if c not in ID_COLS]
    nunique = train_df[numer_cols].nunique(dropna=False)

    constant_cols = nunique[nunique <= 1].index.tolist()

    if constant_cols:
        train_df = train_df.drop(columns=constant_cols)
        test_df = test_df.drop(columns=constant_cols)
    
    return train_df, test_df, constant_cols


def compute_rul_for_train(train_df: pd.DataFrame) -> pd.DataFrame:
    """
    RUL at each row = max_cycle(unit_id) - cycle
    """
    df = train_df.copy()
    max_cycle = df.groupby('unit_id')['cycle'].max()
    df['rul'] = (max_cycle.loc[df['unit_id']].to_numpy() - df['cycle'].to_numpy()).astype(int)
    
    return df


def summarize(df: pd.DataFrame, name:str) -> None:
    info(f'{name}')
    info(f'shape: {df.shape[0]:,} rows x {df.shape[1]} cols')
    info('dtype counts: ')
    info(str(df.dtypes.value_counts()))
    info(f'nulls (total): {int(df.isna().sum().sum()):,}')



def transform(dataset: str, processed_dir: Path) -> None:
    info(f"Starting transform for {dataset}")
    train_df, test_df, rul_df = load_raw_csvs(dataset, processed_dir)

    info("Standardizing dtypes...")
    train_df = standardize_dtypes(train_df)
    test_df = standardize_dtypes(test_df)

    info("Dropping constant columns (based on train)...")
    train_df, test_df, constant_cols = drop_constant_columns(train_df, test_df)
    if constant_cols:
        warn(f"Dropped {len(constant_cols)} constant columns: {constant_cols}")
    else:
        info("No constant columns detected.")

    info("Computing RUL for training rows...")
    train_df = compute_rul_for_train(train_df)

    out_train = processed_dir / f"{dataset}_train_clean.csv"
    out_test = processed_dir / f"{dataset}_test_clean.csv"
    out_rul = processed_dir / f"{dataset}_rul_truth.csv"

    info("Writing outputs...")
    train_df.to_csv(out_train, index=False)
    test_df.to_csv(out_test, index=False)
    rul_df.to_csv(out_rul, index=False)

    summarize(train_df, "TRAIN (clean + RUL)")
    summarize(test_df, "TEST (clean)")
    summarize(rul_df, "RUL truth (per test unit)")

    info("Wrote:")
    info(f"  {out_train}")
    info(f"  {out_test}")
    info(f"  {out_rul}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="FD001", help="FD001, FD002, FD003, FD004")
    parser.add_argument("--processed-dir", default="data/processed", help="Folder with *_raw.csv inputs")
    args = parser.parse_args()

    transform(dataset=args.dataset, processed_dir=Path(args.processed_dir))


if __name__ == "__main__":
    main()


