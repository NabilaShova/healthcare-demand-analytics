import numpy as np
import pandas as pd

from src.forecasting.models import mae, mape, metric_dict, rmse, seasonal_naive_forecast


def test_error_metrics_known_values():
    y = np.array([100.0, 200.0, 300.0])
    p = np.array([110.0, 190.0, 330.0])
    assert abs(mae(y, p) - (10 + 10 + 30) / 3) < 1e-9
    assert abs(rmse(y, p) - np.sqrt((100 + 100 + 900) / 3)) < 1e-9
    assert mape(y, p) > 0


def test_seasonal_naive_length():
    idx = pd.date_range("2022-01-01", periods=24, freq="MS")
    hist = pd.Series(np.arange(24, dtype=float) + 100, index=idx)
    fc = seasonal_naive_forecast(hist, horizon=3, season=12)
    assert len(fc) == 3
    assert fc.iloc[0] == hist.iloc[-12]


def test_metric_dict_n():
    y = pd.Series([1.0, 2.0, 3.0])
    p = pd.Series([1.0, 2.5, 2.5])
    m = metric_dict(y, p)
    assert m["n"] == 3
