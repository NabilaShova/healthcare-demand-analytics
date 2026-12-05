# Pipeline results (executed run)

Artefacts produced by `python -m src.pipeline` on 2026-12-05 (UTC).

## Forecast summary

```json
{
  "series_start": "2021-04-01",
  "series_end": "2026-10-01",
  "n_months_raw": 67,
  "n_months_non_null": 66,
  "n_missing": 1,
  "train_end": "2024-12",
  "validation_end": "2025-12",
  "train_n": 45,
  "validation_n": 12,
  "test_n": 10,
  "best_validation_by_mae": {
    "model": "seasonal_naive",
    "mae": 19355.333333333332,
    "rmse": 27166.338371226993,
    "mape": 3.133791388983621,
    "n": 12
  },
  "best_test_by_mae": {
    "model": "ets",
    "mae": 3772.4728313791215,
    "rmse": 4023.4270285599778,
    "mape": 0.5655567405009349,
    "n": 10
  }
}
```

## Metrics

See `reports/forecast_metrics.csv` for the full table. Validation MAE ranking: seasonal_naive < sarima < random_forest < ets < moving_average. Test MAE ranking: ets < sarima < moving_average < seasonal_naive < random_forest.

## Waiting-list quality excerpt

- Distinct months (OP national All): 66
- Span: 2021-04 to 2026-10
- Missing months in span: 2021-06
- Latest total waiting: 699992
