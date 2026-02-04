from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

from .utils import info

@dataclass(frozen=True)
class DatasetSplit:
    """
    Container for leakage-safe train/validation data splot.

    It is splitted by unit_id so that the same engine never appears in both sets.
    """

    X_train: pd.DataFrame
    y_train: pd.Series
    X_val: pd.DataFrame
    y_val: pd.Series
    train_unit_ids: np.ndarray
    val_unit_ids: np.ndarray

def fetch_train_rows(engine: Engine, dataset: str) -> pd.DataFrame:
    """
    Fetch row-level training data from Postgres.

    We only use split='train' because only train has known RUL labels.
    Returns one row per (unit_id, cycle).

    Parameters
    -----------
    engine: Engine
        SQLAlchemy engine connected to Postgres.
    dataset: str
        Dataset name, e.g. 'FD001'.

    Returns
    ----------
    pd.DataFrame
        Training rows with columns: unit_id, cycle, op_setting_*, sensor_*, rul
    """
    
    sql = text(
        """
        SELECT
          unit_id, cycle,
          op_setting_1, op_setting_2,
          sensor_2, sensor_3, sensor_4, sensor_6, sensor_7, sensor_8, sensor_9,
          sensor_11, sensor_12, sensor_13, sensor_14, sensor_15, sensor_17, sensor_20, sensor_21,
          rul
        FROM measurements
        WHERE dataset = :dataset AND split = 'train'
        ORDER BY unit_id, cycle
        """
    )

    with engine.connect() as conn:
        df = pd.read_sql(sql, conn, params={'dataset': dataset})

    info(f'Fetched train rows from DB: {df.shape[0]:,} rows x {df.shape[1]} cols')
    return df

def get_feature_columns() -> list[str]:
    """
    Define which columns are used as model inputs X.

    Returns
    --------
    list[str]
        Feature column names.
    """

    return [
        "op_setting_1", "op_setting_2",
        "sensor_2", "sensor_3", "sensor_4", "sensor_6", "sensor_7", "sensor_8", "sensor_9",
        "sensor_11", "sensor_12", "sensor_13", "sensor_14", "sensor_15", "sensor_17", "sensor_20", "sensor_21",
    ]

def split_by_engine(
        df:pd.DataFrame,
        val_frac: float = 0.2,
        seed: int = 42,
) -> DatasetSplit:
    """
    Splot row-level data into train/val sets by unit_id (engine), not by rows.

    Avoids leakage where cycles from the same engine end up in both splits.

    Parameters
    -----------
    df : pd.DataFrame
        DataFrame containing unit_id and rul plus feature columns.
    val_frac : float
        Fraction of engines to reserve for validation.
    seed : int
        Random seed for repreducible splits.


    Returns
    --------
    DataSplit
        Train/val split with X/y and unit_id lists. 
    """

    if 'unit_id' not in df.columns or 'rul' not in df.columns:
        raise ValueError('df must contain "unit_id" and "rul" columns.')
    
    unit_ids = np.array(sorted(df['unit_id'].unique()))
    rng = np.random.default_rng(seed)
    rng.shuffle(unit_ids)

    n_val = max(1, int(round(val_frac * len(unit_ids))))
    val_unit_ids = unit_ids[:n_val]
    train_unit_ids = unit_ids[n_val:]

    train_df = df[df['unit_id'].isin(train_unit_ids)].copy()
    val_df = df[df['unit_id'].isin(val_unit_ids)].copy()

    feat_cols = get_feature_columns()

    X_train = train_df[feat_cols]
    y_train = train_df['rul']
    X_val = val_df[feat_cols]
    y_val = val_df['rul']

    info(f'Engine-split: train engines= {len(train_unit_ids)}, val engines = {len(val_unit_ids)}')
    info(f'Row counts: X_train= {len(X_train):,} X_val={len(X_val)}')

    return DatasetSplit(
        X_train = X_train,
        y_train = y_train,
        X_val = X_val,
        y_val = y_val,
        train_unit_ids = train_unit_ids,
        val_unit_ids = val_unit_ids
    )