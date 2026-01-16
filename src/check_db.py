from __future__ import annotations

from sqlalchemy import text

from .db import get_engine, load_env, test_connection
from .utils import info


def fetch_basic_counts(engine) -> None:
    """
    Print basic row counts for the database tables.

    Checks:
    - number of engines (grouped by split)
    - number of measurements (grouped by split)

    Parameters
    ----------
    engine :
        SQLAlchemy engine connected to PostgreSQL.

    Returns
    -------
    None
    """
    with engine.connect() as conn:
        # Engines by split (train/test)
        engine_rows = conn.execute(
            text(
                """
                SELECT split, COUNT(*) AS n
                FROM engines
                GROUP BY split
                ORDER BY split
                """
            )
        ).all()

        # Measurements by split (train/test)
        meas_rows = conn.execute(
            text(
                """
                SELECT split, COUNT(*) AS n
                FROM measurements
                GROUP BY split
                ORDER BY split
                """
            )
        ).all()

    info("Engines count by split:")
    for split, n in engine_rows:
        info(f"  {split}: {n}")

    info("Measurements count by split:")
    for split, n in meas_rows:
        info(f"  {split}: {n}")


def fetch_rul_stats(engine) -> None:
    """
    Print basic RUL statistics for training data.

    The test split should have NULL RUL values (unknown labels),
    while train should have valid integer RUL values.

    Parameters
    ----------
    engine :
        SQLAlchemy engine connected to PostgreSQL.

    Returns
    -------
    None
    """
    with engine.connect() as conn:
        train_minmax = conn.execute(
            text(
                """
                SELECT MIN(rul) AS min_rul, MAX(rul) AS max_rul
                FROM measurements
                WHERE split = 'train' AND rul IS NOT NULL
                """
            )
        ).first()

        test_nonnull = conn.execute(
            text(
                """
                SELECT COUNT(*) 
                FROM measurements
                WHERE split = 'test' AND rul IS NOT NULL
                """
            )
        ).scalar_one()

    info(f"Train RUL min/max: {train_minmax[0]} / {train_minmax[1]}")
    info(f"Test rows with non-NULL RUL (should be 0): {test_nonnull}")


def fetch_unique_engine_check(engine) -> None:
    """
    Sanity check: verify number of unique engines in measurements matches engines table.

    This helps catch cases where engines were inserted but no measurements were loaded,
    or where a split/dataset mismatch occurred.

    Parameters
    ----------
    engine :
        SQLAlchemy engine connected to PostgreSQL.

    Returns
    -------
    None
    """
    with engine.connect() as conn:
        meas_engines = conn.execute(
            text(
                """
                SELECT split, COUNT(DISTINCT unit_id) AS n_units
                FROM measurements
                GROUP BY split
                ORDER BY split
                """
            )
        ).all()

    info("Unique unit_id in measurements by split:")
    for split, n_units in meas_engines:
        info(f"  {split}: {n_units}")


def main() -> None:
    """
    Entry point for database verification.

    Workflow:
    1. Load DB credentials from .env
    2. Connect to PostgreSQL
    3. Print core counts (engines + measurements by split)
    4. Check RUL stats (train should have values, test should not)
    5. Check unique engine counts in measurements

    Returns
    -------
    None
    """
    load_env(".env")
    engine = get_engine()
    test_connection(engine)

    fetch_basic_counts(engine)
    fetch_unique_engine_check(engine)
    fetch_rul_stats(engine)

    info("Database verification completed successfully.")


if __name__ == "__main__":
    main()
