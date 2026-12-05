"""SQLAlchemy engine helpers for PostgreSQL."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from src.paths import ROOT, SQL_DIR

load_dotenv(ROOT / ".env")

DEFAULT_URL = "postgresql+psycopg2://healthcare:healthcare@localhost:5432/healthcare_demand"


def get_database_url() -> str:
    return os.getenv("DATABASE_URL", DEFAULT_URL)


def get_engine(echo: bool = False) -> Engine:
    return create_engine(get_database_url(), echo=echo, future=True)


def run_sql_file(engine: Engine, relative_path: str) -> None:
    sql_path = SQL_DIR / relative_path
    sql = sql_path.read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.execute(text(sql))


def execute_sql(engine: Engine, sql: str, params: dict | None = None):
    with engine.begin() as conn:
        return conn.execute(text(sql), params or {})


def read_sql(engine: Engine, sql: str, params: dict | None = None):
    import pandas as pd

    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params or {})


def apply_ddl(engine: Engine) -> None:
    for name in sorted(Path(SQL_DIR / "ddl").glob("*.sql")):
        run_sql_file(engine, f"ddl/{name.name}")
    views = Path(SQL_DIR / "views")
    if views.exists():
        for name in sorted(views.glob("*.sql")):
            run_sql_file(engine, f"views/{name.name}")
