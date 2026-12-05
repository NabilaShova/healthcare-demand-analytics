from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_sql_artifacts_present():
    assert (ROOT / "sql" / "ddl" / "001_schema.sql").exists()
    assert (ROOT / "sql" / "views" / "010_waiting_views.sql").exists()
    assert (ROOT / "sql" / "analysis" / "020_activity_diagnostics.sql").exists()


def test_configs_present():
    assert (ROOT / "configs" / "sources.yaml").exists()
    assert (ROOT / "configs" / "forecast.yaml").exists()
