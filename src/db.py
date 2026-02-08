from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from .utils import info


def load_env(env_path: Path | None = None) -> None:
    # Loads .env from repo root
    load_dotenv(dotenv_path=env_path)

def get_engine() -> Engine:
    host = os.getenv('DB_HOST', 'localhost')
    port = os.getenv('DB_PORT', '5432')
    name = os.getenv('DB_NAME')
    user = os.getenv('DB_USER')
    password = os.getenv('DB_PASSWORD')



    missing = [k for k, v in [("DB_NAME", name), ("DB_USER", user), ("DB_PASSWORD", password)] if not v]
    if missing:
        raise ValueError(f"Missing env vars in .env: {missing}")

    url = f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{name}"
    return create_engine(
        url, 
        future=True,
        pool_pre_ping=True,
        hide_parameters=True,
        )

def test_connection(engine: Engine) -> None:
    with engine.connect() as conn:
        conn.execute(text('SELECT 1'))
    info('Postgres SQL connection OK.')