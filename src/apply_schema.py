from __future__ import annotations

import argparse
from pathlib import Path

from sqlalchemy import text

from .db import get_engine, load_env, test_connection
from .utils import info

def apply_schema(schema_path: Path) -> None:
    sql = schema_path.read_text(encoding='utf-8')
    engine = get_engine()
    test_connection(engine)

    # Execute schema SQL (Simple split by semicols since the files are in simple format)
    statements = [s.strip() for s in sql.split(';') if s.strip()]
    with engine.begin() as conn:
        for stmt in statements:
            conn.execute(text(stmt))
    info(f'Applied schema: {schema_path}')

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('-- schema', default='sql/schema.sql')
    parser.add_argument('--env', default='.env')
    args = parser.parse_args()

    load_env(Path(args.env))
    apply_schema(Path(args.schema))

if __name__ == '__main__':
    main()