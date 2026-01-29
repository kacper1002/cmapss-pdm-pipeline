from __future__ import annotations

from pathlib import Path

import pandas as pd
from sqlalchemy import text

from .db import get_engine, load_env, test_connection
from .utils import info


def run_query(engine, sql: str) -> pd.DataFrame:
    """
    Execute a SQL query and return the result as a pandas DataFrame.

    Parameters
    ----------
    engine :
        SQLAlchemy engine connected to PostgreSQL.
    sql : str
        SQL query to run.

    Returns
    -------
    pandas.DataFrame
        Query result.
    """
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn)


def split_sql_file(sql_text: str) -> dict[str, str]:
    """
    Split a SQL file into named queries based on '-- Qn: name' headers.

    Example header:
        -- Q1: Dataset + split summary

    Parameters
    ----------
    sql_text : str
        Full contents of a .sql file.

    Returns
    -------
    dict[str, str]
        Mapping of query_name -> query_sql.
    """
    queries: dict[str, str] = {}
    current_name: str | None = None
    current_lines: list[str] = []

    for line in sql_text.splitlines():
        if line.strip().startswith("-- Q"):
            # Save previous query if exists
            if current_name and current_lines:
                queries[current_name] = "\n".join(current_lines).strip()
            # Start new query
            current_name = line.strip().lstrip("-").strip()
            current_lines = []
        else:
            current_lines.append(line)

    # Save last query
    if current_name and current_lines:
        queries[current_name] = "\n".join(current_lines).strip()

    return queries


def main() -> None:
    """
    Run all queries from sql/queries.sql and export each to outputs/tables/.

    Returns
    -------
    None
    """
    load_env(".env")
    engine = get_engine()
    test_connection(engine)

    sql_path = Path("sql/queries.sql")
    out_dir = Path("outputs/tables")
    out_dir.mkdir(parents=True, exist_ok=True)

    sql_text = sql_path.read_text(encoding="utf-8")
    queries = split_sql_file(sql_text)

    info(f"Found {len(queries)} queries in {sql_path}")

    for name, sql in queries.items():
        df = run_query(engine, sql)

        # Safe filename
        fname = (
            name.replace(":", "")
            .replace("/", "_")
            .replace("\\", "_")
            .replace(" ", "_")
        )
        out_path = out_dir / f"{fname}.csv"
        df.to_csv(out_path, index=False)

        info(f"Wrote {out_path}  rows={len(df):,} cols={df.shape[1]}")

    info("All queries completed.")


if __name__ == "__main__":
    main()
