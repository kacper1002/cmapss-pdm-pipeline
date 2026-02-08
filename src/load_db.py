from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .db import get_engine, load_env, test_connection
from .utils import info

# Columns expected by the measurements table (must match schema.sql)
DB_COLS = [
    "dataset", "split", "unit_id", "cycle",
    "op_setting_1", "op_setting_2",
    "sensor_2", "sensor_3", "sensor_4",
    "sensor_6", "sensor_7", "sensor_8", "sensor_9",
    "sensor_11", "sensor_12", "sensor_13", "sensor_14", "sensor_15",
    "sensor_17", "sensor_20", "sensor_21",
    "rul",
]


def upsert_engines(engine, dataset: str, split: str, unit_ids: pd.Series) -> None:
    """
    Insert unique engine identifiers into the `engines` table.

    Each engine is uniquely identified by (dataset, split, unit_id).
    If an engine already exists, it will NOT be duplicated.
    """
    rows = [{"dataset": dataset, "split": split, "unit_id": int(u)} for u in sorted(unit_ids.unique())]

    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO engines (dataset, split, unit_id)
                VALUES (:dataset, :split, :unit_id)
                ON CONFLICT (dataset, split, unit_id) DO NOTHING
            """),
            rows,
        )

    info(f"Upserted engines: {len(rows)}")


def insert_measurements(engine, df: pd.DataFrame) -> None:
    """
    Insert engine cycle measurements into the `measurements` table.

    The DataFrame must contain all columns defined in DB_COLS.
    Data is appended in batches for performance.
    """
    missing = [c for c in DB_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns for DB insert: {missing}")

    df[DB_COLS].to_sql(
        "measurements",
        engine,
        if_exists="append",
        index=False,
        method="multi",
        chunksize=5000,
    )

    info(f"Inserted measurements: {len(df):,}")


def replace_dataset(engine, dataset: str) -> None:
    """
    Delete existing rows for a dataset from measurements and engines.

    This makes the loader idempotent: you can safely re-run loads without
    duplicate key errors.
    """
    info(f"Replacing existing rows for dataset={dataset} ...")
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM measurements WHERE dataset = :ds"), {"ds": dataset})
        conn.execute(text("DELETE FROM engines WHERE dataset = :ds"), {"ds": dataset})


def main() -> None:
    """
    Load cleaned C-MAPSS data into PostgreSQL.

    Workflow:
    1. Load database credentials from .env
    2. Connect to PostgreSQL
    3. Read cleaned train and test CSVs
    4. Insert engines into `engines` table
    5. Insert measurements into `measurements` table
    """
    parser = argparse.ArgumentParser(description="Load C-MAPSS data into PostgreSQL")
    parser.add_argument("--dataset", default="FD001", help="Dataset name (FD001–FD004)")
    parser.add_argument("--processed-dir", default="data/processed", help="Folder with cleaned CSVs")
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Delete existing rows for dataset before load (safe re-runs)",
    )
    args = parser.parse_args()

    debug = os.getenv("DEBUG_SQL", "0") == "1"

    load_env(".env")
    engine = get_engine()
    test_connection(engine)

    dataset = args.dataset
    processed_dir = Path(args.processed_dir)

    try:
        # Optional: delete old rows to avoid duplicates
        if args.replace:
            replace_dataset(engine, dataset)

        train = pd.read_csv(processed_dir / f"{dataset}_train_clean.csv")
        test = pd.read_csv(processed_dir / f"{dataset}_test_clean.csv")

        # Add dataset/split columns required by DB schema
        train["dataset"] = dataset
        train["split"] = "train"

        test["dataset"] = dataset
        test["split"] = "test"

        # Test set has no true RUL values
        if "rul" not in test.columns:
            test["rul"] = pd.NA

        # Ensure engines table contains all units
        upsert_engines(engine, dataset, "train", train["unit_id"])
        upsert_engines(engine, dataset, "test", test["unit_id"])

        info("Loading TRAIN data...")
        insert_measurements(engine, train)

        info("Loading TEST data (rul=NULL)...")
        insert_measurements(engine, test)

        info("Data load completed successfully.")

    except SQLAlchemyError as e:
        # Print only the useful DBAPI error by default (no full SQL spam).
        orig = getattr(e, "orig", None)
        msg = str(orig).strip() if orig is not None else str(e).strip()
        msg = msg.strip().splitlines()[0]  # keep it one line

        print("ERROR: load_db failed.")
        print(f"ERROR: {msg}")
    
        if debug:
            raise  # full traceback + SQL for debugging
        sys.exit(1)
    
    except Exception as e:
        # Catches ValueError/KeyError/etc. (prevents giant tracebacks)
        msg = str(e).strip().splitlines()[0]
        print("ERROR: load_db failed (Python).")
        print(f"ERROR: {msg}")

        if debug:
            raise  # full traceback + SQL for debugging
        sys.exit(1)




if __name__ == "__main__":
    main()
