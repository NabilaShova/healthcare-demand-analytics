import pandas as pd

from src.cleaning.ntpf import _parse_number, aggregate_national


def test_parse_number_strips_commas():
    assert _parse_number("1,001") == 1001.0
    assert _parse_number("709") == 709.0
    assert _parse_number("") is None


def test_aggregate_national_all():
    df = pd.DataFrame(
        {
            "archive_date": pd.to_datetime(["2025-01-30", "2025-01-30", "2025-01-30", "2025-01-30"]),
            "adult_child": ["Adult", "Child", "Adult", "Child"],
            "hospital_name": ["A", "A", "B", "B"],
            "care_type": ["OP"] * 4,
            "schema_version": ["opendata_v1"] * 4,
            "waiting_0_6": [10, 2, 5, 1],
            "waiting_6_12": [0, 0, 0, 0],
            "waiting_12_18": [0, 0, 0, 0],
            "waiting_18_plus": [0, 0, 0, 0],
            "total_waiting": [10, 2, 5, 1],
        }
    )
    out = aggregate_national(df)
    all_row = out[(out["adult_child"] == "All") & (out["grain"] == "national")].iloc[0]
    assert all_row["total_waiting"] == 18
