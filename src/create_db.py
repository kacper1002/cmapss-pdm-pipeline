from __future__ import annotations

import os

from sqlalchemy import create_engine, text

from .utils import info


def main() -> None:
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    dbname = os.getenv("DB_NAME")

    if not all([user, password, dbname]):
        raise ValueError("Missing DB_USER / DB_PASSWORD / DB_NAME in .env")

    # Connect to default 'postgres' database to create the target DB
    admin_url = f"postgresql+psycopg2://{user}:{password}@{host}:{port}/postgres"
    engine = create_engine(admin_url, future=True, isolation_level="AUTOCOMMIT")

    with engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": dbname},
        ).scalar()

        if exists:
            info(f"Database already exists: {dbname}")
            return

        conn.execute(text(f'CREATE DATABASE "{dbname}"'))
        info(f"Created database: {dbname}")


if __name__ == "__main__":
    # IMPORTANT: load_env is in db.py, but to keep this file minimal,
    # just rely on environment already loaded by python-dotenv in your terminal,
    # OR run: python -m src.create_db after setting env vars.
    from .db import load_env  # local import to avoid circular
    load_env(".env")
    main()
