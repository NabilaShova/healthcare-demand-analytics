import os

import pytest
from sqlalchemy import text

from src.db import get_engine


@pytest.mark.skipif(
    os.getenv("SKIP_DB_TESTS", "").lower() in {"1", "true", "yes"},
    reason="SKIP_DB_TESTS set",
)
def test_postgres_selectable():
    engine = get_engine()
    with engine.connect() as conn:
        value = conn.execute(text("SELECT 1")).scalar_one()
    assert value == 1
