"""Chronological waiting-list forecasting models and metrics.

Forecasting is limited to NTPF monthly national waiting-list totals.
XGBoost is not used: RandomForest is optional only when train length >= threshold.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from sklearn.ensemble import RandomForestRegressor
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX

from src.paths import CONFIGS_DIR, DATA_PROCESSED_DIR, FIGURES_DIR, REPORTS_DIR, ensure_dirs

logger = logging.getLogger(__name__)


@dataclass
class SplitSpec:
    train_end: pd.Timestamp
    validation_end: pd.Timestamp


def load_forecast_config() -> dict[str, Any]:
    with open(CONFIGS_DIR / "forecast.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_national_op_series(adult_child: str = "All") -> pd.Series:
    path = DATA_PROCESSED_DIR / "ntpf_op_national.parquet"
    df = pd.read_parquet(path)
    df = df[df["adult_child"] == adult_child].copy()
    df["month"] = df["archive_date"].dt.to_period("M").dt.to_timestamp()
    # One value per month (latest archive date within month if duplicates)
    df = df.sort_values("archive_date").groupby("month", as_index=True)["total_waiting"].last()
    df = df.asfreq("MS")
    return df


def chronological_splits(series: pd.Series, cfg: dict[str, Any]) -> dict[str, pd.Series]:
    train_end = pd.Period(cfg["splits"]["train_end"], freq="M").to_timestamp()
    val_end = pd.Period(cfg["splits"]["validation_end"], freq="M").to_timestamp()
    train = series.loc[:train_end].dropna()
    validation = series.loc[train_end + pd.offsets.MonthBegin(1) : val_end].dropna()
    test = series.loc[val_end + pd.offsets.MonthBegin(1) :].dropna()
    return {"train": train, "validation": validation, "test": test}


def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(np.abs(y_true - y_pred)))


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    mask = y_true != 0
    if not np.any(mask):
        return float("nan")
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)


def metric_dict(y_true: pd.Series, y_pred: pd.Series) -> dict[str, float]:
    yt = y_true.astype(float).to_numpy()
    yp = y_pred.astype(float).to_numpy()
    return {"mae": mae(yt, yp), "rmse": rmse(yt, yp), "mape": mape(yt, yp), "n": int(len(yt))}


def seasonal_naive_forecast(history: pd.Series, horizon: int, season: int = 12) -> pd.Series:
    vals = []
    hist = history.astype(float).tolist()
    for i in range(horizon):
        if len(hist) >= season:
            vals.append(hist[-season])
        else:
            vals.append(hist[-1])
        hist.append(vals[-1])
    idx = pd.date_range(history.index[-1] + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
    return pd.Series(vals, index=idx, name="seasonal_naive")


def moving_average_forecast(history: pd.Series, horizon: int, window: int = 3) -> pd.Series:
    vals = []
    hist = history.astype(float).tolist()
    for _ in range(horizon):
        vals.append(float(np.mean(hist[-window:])))
        hist.append(vals[-1])
    idx = pd.date_range(history.index[-1] + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
    return pd.Series(vals, index=idx, name="moving_average")


def ets_forecast(history: pd.Series, horizon: int) -> pd.Series:
    y = history.astype(float).asfreq("MS")
    # Use additive trend; seasonal if enough history
    seasonal = "add" if len(y.dropna()) >= 24 else None
    model = ExponentialSmoothing(
        y,
        trend="add",
        seasonal=seasonal,
        seasonal_periods=12 if seasonal else None,
        initialization_method="estimated",
    )
    fit = model.fit(optimized=True)
    fc = fit.forecast(horizon)
    fc.name = "ets"
    return fc


def sarima_forecast(history: pd.Series, horizon: int, order, seasonal_order) -> pd.Series:
    y = history.astype(float).asfreq("MS")
    # If short history, drop seasonal component
    so = tuple(seasonal_order)
    if len(y.dropna()) < 36:
        so = (0, 0, 0, 0)
    model = SARIMAX(
        y,
        order=tuple(order),
        seasonal_order=so,
        enforce_stationarity=False,
        enforce_invertibility=False,
    )
    fit = model.fit(disp=False)
    fc = fit.forecast(horizon)
    fc.name = "sarima"
    return fc


def _make_lag_frame(series: pd.Series, lags: list[int]) -> pd.DataFrame:
    df = pd.DataFrame({"y": series.astype(float)})
    for lag in lags:
        df[f"lag_{lag}"] = df["y"].shift(lag)
    df["month_num"] = df.index.month
    return df


def rf_forecast(history: pd.Series, horizon: int, cfg: dict[str, Any]) -> pd.Series:
    lags = cfg.get("lags", [1, 2, 3, 12])
    frame = _make_lag_frame(history, lags).dropna()
    x_cols = [c for c in frame.columns if c != "y"]
    model = RandomForestRegressor(
        n_estimators=int(cfg.get("n_estimators", 200)),
        max_depth=cfg.get("max_depth"),
        random_state=42,
        n_jobs=-1,
    )
    model.fit(frame[x_cols], frame["y"])
    hist = history.astype(float).copy()
    preds = []
    for _ in range(horizon):
        row = {f"lag_{lag}": float(hist.iloc[-lag]) if len(hist) >= lag else float(hist.iloc[-1]) for lag in lags}
        next_idx = hist.index[-1] + pd.offsets.MonthBegin(1)
        row["month_num"] = next_idx.month
        pred = float(model.predict(pd.DataFrame([row])[x_cols])[0])
        preds.append(pred)
        hist.loc[next_idx] = pred
    idx = pd.date_range(history.index[-1] + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
    return pd.Series(preds, index=idx, name="random_forest")


def evaluate_on_split(
    train: pd.Series, holdout: pd.Series, cfg: dict[str, Any]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Fit using train only; predict the holdout horizon length; score overlapping months."""
    if holdout.empty:
        return pd.DataFrame(), pd.DataFrame()
    horizon = len(holdout)
    models_cfg = cfg["models"]
    forecasts: dict[str, pd.Series] = {}

    if models_cfg["seasonal_naive"]["enabled"]:
        forecasts["seasonal_naive"] = seasonal_naive_forecast(
            train, horizon, models_cfg["seasonal_naive"].get("season_length", 12)
        )
    if models_cfg["moving_average"]["enabled"]:
        forecasts["moving_average"] = moving_average_forecast(
            train, horizon, models_cfg["moving_average"].get("window", 3)
        )
    if models_cfg["ets"]["enabled"]:
        try:
            forecasts["ets"] = ets_forecast(train, horizon)
        except Exception as exc:  # noqa: BLE001 — record failure honestly
            logger.warning("ETS failed: %s", exc)
    if models_cfg["sarima"]["enabled"]:
        try:
            forecasts["sarima"] = sarima_forecast(
                train,
                horizon,
                models_cfg["sarima"]["order"],
                models_cfg["sarima"]["seasonal_order"],
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("SARIMA failed: %s", exc)
    rf_cfg = models_cfg.get("random_forest", {})
    if rf_cfg.get("enabled") and len(train.dropna()) >= int(rf_cfg.get("min_train_months", 36)):
        try:
            forecasts["random_forest"] = rf_forecast(train, horizon, rf_cfg)
        except Exception as exc:  # noqa: BLE001
            logger.warning("RandomForest failed: %s", exc)
    else:
        logger.info(
            "RandomForest skipped (train months=%d, required=%s)",
            len(train.dropna()),
            rf_cfg.get("min_train_months"),
        )

    metric_rows = []
    pred_rows = []
    for name, fc in forecasts.items():
        aligned = fc.reindex(holdout.index)
        # If forecast index drifted, align by position
        if aligned.isna().all():
            aligned = pd.Series(fc.to_numpy()[: len(holdout)], index=holdout.index, name=name)
        m = metric_dict(holdout, aligned)
        m["model"] = name
        metric_rows.append(m)
        for dt, yt, yp in zip(holdout.index, holdout.to_numpy(), aligned.to_numpy(), strict=False):
            pred_rows.append(
                {
                    "model": name,
                    "month": dt,
                    "y_true": float(yt),
                    "y_pred": float(yp) if yp == yp else None,
                    "residual": float(yt - yp) if yp == yp else None,
                }
            )
    return pd.DataFrame(metric_rows), pd.DataFrame(pred_rows)


def run_forecasting() -> dict[str, Path]:
    ensure_dirs()
    cfg = load_forecast_config()
    series = load_national_op_series(cfg["target"].get("adult_child", "All"))
    # Forward-fill only for modelling continuity of a single missing month (Jun 2021),
    # while retaining an explicit gap flag elsewhere. Decision documented in cleaning_decisions.md.
    series_model = series.interpolate(method="time", limit=1)

    splits = chronological_splits(series_model, cfg)
    logger.info(
        "Series months=%d (non-null=%d); train=%d val=%d test=%d",
        len(series),
        series.notna().sum(),
        len(splits["train"]),
        len(splits["validation"]),
        len(splits["test"]),
    )

    all_metrics = []
    all_preds = []

    # Validation: train only through train_end
    m_val, p_val = evaluate_on_split(splits["train"], splits["validation"], cfg)
    if not m_val.empty:
        m_val["split"] = "validation"
        p_val["split"] = "validation"
        all_metrics.append(m_val)
        all_preds.append(p_val)

    # Test: train+validation history, score test
    train_plus_val = pd.concat([splits["train"], splits["validation"]]).sort_index()
    m_test, p_test = evaluate_on_split(train_plus_val, splits["test"], cfg)
    if not m_test.empty:
        m_test["split"] = "test"
        p_test["split"] = "test"
        all_metrics.append(m_test)
        all_preds.append(p_test)

    metrics_df = pd.concat(all_metrics, ignore_index=True) if all_metrics else pd.DataFrame()
    preds_df = pd.concat(all_preds, ignore_index=True) if all_preds else pd.DataFrame()

    metrics_path = REPORTS_DIR / "forecast_metrics.csv"
    preds_path = REPORTS_DIR / "forecast_predictions.csv"
    series_path = DATA_PROCESSED_DIR / "samples" / "op_national_monthly_series.csv"
    metrics_df.to_csv(metrics_path, index=False)
    preds_df.to_csv(preds_path, index=False)
    series.to_frame("total_waiting").to_csv(series_path)

    summary = {
        "series_start": str(series.index.min().date()) if len(series) else None,
        "series_end": str(series.index.max().date()) if len(series) else None,
        "n_months_raw": int(len(series)),
        "n_months_non_null": int(series.notna().sum()),
        "n_missing": int(series.isna().sum()),
        "train_end": cfg["splits"]["train_end"],
        "validation_end": cfg["splits"]["validation_end"],
        "train_n": int(len(splits["train"])),
        "validation_n": int(len(splits["validation"])),
        "test_n": int(len(splits["test"])),
        "best_validation_by_mae": None,
        "best_test_by_mae": None,
    }
    if not metrics_df.empty:
        for split in ("validation", "test"):
            sub = metrics_df[metrics_df["split"] == split].sort_values("mae")
            if not sub.empty:
                best = sub.iloc[0]
                summary[f"best_{split}_by_mae"] = {
                    "model": best["model"],
                    "mae": float(best["mae"]),
                    "rmse": float(best["rmse"]),
                    "mape": float(best["mape"]),
                    "n": int(best["n"]),
                }

    summary_path = REPORTS_DIR / "forecast_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Residual / forecast figure
    _plot_forecast(series, preds_df, FIGURES_DIR / "forecast_op_national.png")

    return {
        "metrics": metrics_path,
        "predictions": preds_path,
        "summary": summary_path,
        "series": series_path,
    }


def _plot_forecast(series: pd.Series, preds: pd.DataFrame, path: Path) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(series.index, series.values, label="Actual (OP national total)", color="#1f4e79", lw=2)
    if not preds.empty:
        for model, grp in preds[preds["split"] == "test"].groupby("model"):
            ax.plot(grp["month"], grp["y_pred"], label=f"Test: {model}", alpha=0.85)
    ax.set_title("NTPF outpatient national waiting list — actual vs test forecasts")
    ax.set_ylabel("Patients waiting")
    ax.legend(loc="best", fontsize=8)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=140)
    plt.close(fig)
