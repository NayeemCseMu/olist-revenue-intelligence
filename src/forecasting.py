"""Daily delivered-product-sales benchmark with rolling validation and future forecast."""
from __future__ import annotations

from pathlib import Path
import warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import HistGradientBoostingRegressor
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX
from feature_engineering import TARGET, add_features, build

ROOT = Path(__file__).resolve().parents[1]
HORIZON = 28
FEATURES = ["day_of_week", "week_of_year", "month", "quarter", "year", "trend", "lag_1", "lag_7", "lag_14", "lag_28", "rolling_mean_7", "rolling_mean_14", "rolling_mean_28", "rolling_std_28"]


def evaluate(actual: np.ndarray, forecast: np.ndarray) -> dict[str, float]:
    error = np.asarray(actual) - np.asarray(forecast)
    return {"mae": float(np.abs(error).mean()), "rmse": float(np.sqrt(np.mean(error ** 2))),
            "wape_pct": float(100 * np.abs(error).sum() / np.abs(actual).sum()),
            "smape_pct": float(np.mean(200 * np.abs(error) / (np.abs(actual) + np.abs(forecast) + 1e-9)))}


def _recursive_ml(train: pd.DataFrame, horizon: int) -> np.ndarray:
    usable = train.dropna(subset=FEATURES)
    model = HistGradientBoostingRegressor(max_iter=200, max_leaf_nodes=15, l2_regularization=2.0,
                                          learning_rate=0.06, random_state=42).fit(usable[FEATURES], usable[TARGET])
    history = train[[TARGET]].copy()
    predictions = []
    for date in pd.date_range(history.index.max() + pd.Timedelta(days=1), periods=horizon, freq="D"):
        provisional = history.reindex(pd.date_range(history.index.min(), date, freq="D"))
        row = add_features(provisional).iloc[[-1]]
        prediction = max(0.0, float(model.predict(row[FEATURES])[0]))
        predictions.append(prediction)
        history.loc[date, TARGET] = prediction
    return np.asarray(predictions)


def predict(model_name: str, train: pd.DataFrame, horizon: int) -> np.ndarray:
    target = train[TARGET]
    if model_name == "naive":
        return np.repeat(target.iloc[-1], horizon)
    if model_name == "seasonal_naive_7_day":
        return np.resize(target.iloc[-7:].to_numpy(), horizon)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if model_name == "holt_winters":
            fit = ExponentialSmoothing(target, trend="add", seasonal="add", seasonal_periods=7,
                                       initialization_method="estimated").fit(optimized=True)
            return np.maximum(0, fit.forecast(horizon).to_numpy())
        if model_name == "sarima_111_101_7":
            fit = SARIMAX(target, order=(1, 1, 1), seasonal_order=(1, 0, 1, 7),
                          enforce_stationarity=False, enforce_invertibility=False).fit(disp=False, maxiter=100)
            return np.maximum(0, fit.forecast(horizon).to_numpy())
    if model_name == "hist_gradient_boosting_lags":
        return _recursive_ml(train, horizon)
    raise ValueError(model_name)


def main() -> None:
    daily, _ = build()
    if len(daily) < HORIZON * 5 + 28:
        raise ValueError("Insufficient daily history for 28-day split and rolling validation")
    test = daily.iloc[-HORIZON:]
    test_start = len(daily) - HORIZON
    models = ["naive", "seasonal_naive_7_day", "holt_winters", "sarima_111_101_7", "hist_gradient_boosting_lags"]
    # Origins all end before final test: three 28-day validation folds, chronological only.
    origins = [test_start - HORIZON * n for n in (3, 2, 1)]
    fold_rows, residuals = [], {name: [] for name in models}
    for model_name in models:
        for fold, origin in enumerate(origins, start=1):
            train, validation = daily.iloc[:origin], daily.iloc[origin:origin + HORIZON]
            forecast = predict(model_name, train, HORIZON)
            residuals[model_name].extend((validation[TARGET].to_numpy() - forecast).tolist())
            fold_rows.append({"model": model_name, "fold": fold, "train_end": train.index.max().date(),
                              "validation_start": validation.index.min().date(), "validation_end": validation.index.max().date(),
                              **evaluate(validation[TARGET].to_numpy(), forecast)})
    folds = pd.DataFrame(fold_rows)
    comparison = (folds.groupby("model", as_index=False)[["mae", "rmse", "wape_pct", "smape_pct"]].mean()
                  .sort_values(["wape_pct", "mae"]).reset_index(drop=True))
    comparison["validation_rank"] = range(1, len(comparison) + 1)
    selected = comparison.iloc[0]["model"]
    # Final holdout was never used for selection.
    test_forecast = predict(selected, daily.iloc[:test_start], HORIZON)
    test_metrics = evaluate(test[TARGET].to_numpy(), test_forecast)
    lower_residual, upper_residual = np.quantile(residuals[selected], [0.05, 0.95])
    backtest = pd.DataFrame({"date": test.index, "actual": test[TARGET].to_numpy(), "forecast": test_forecast,
                             "lower_bound": np.maximum(0, test_forecast + lower_residual),
                             "upper_bound": test_forecast + upper_residual, "model": selected})
    # Fit the selected approach to every observed day and forecast the next 28 calendar days.
    future_forecast = predict(selected, daily, HORIZON)
    future_dates = pd.date_range(daily.index.max() + pd.Timedelta(days=1), periods=HORIZON, freq="D")
    future = pd.DataFrame({"date": future_dates, "actual": np.nan, "forecast": future_forecast,
                           "lower_bound": np.maximum(0, future_forecast + lower_residual),
                           "upper_bound": future_forecast + upper_residual, "model": selected})
    output, figures = ROOT / "outputs", ROOT / "outputs" / "figures"
    (output / "forecasts").mkdir(parents=True, exist_ok=True); (output / "tables").mkdir(parents=True, exist_ok=True); figures.mkdir(parents=True, exist_ok=True)
    folds.to_csv(output / "tables" / "forecast_fold_metrics.csv", index=False)
    comparison.to_csv(output / "tables" / "forecast_model_comparison.csv", index=False)
    pd.DataFrame([{**test_metrics, "model": selected, "test_start": test.index.min().date(), "test_end": test.index.max().date(),
                   "horizon_days": HORIZON}]).to_csv(output / "tables" / "forecast_test_metrics.csv", index=False)
    backtest.to_csv(output / "forecasts" / "holdout_backtest.csv", index=False)
    future.to_csv(output / "forecasts" / "future_28_day_forecast.csv", index=False)
    # Backward-compatible canonical output; replaces the earlier prototype holdout export.
    future.to_csv(output / "forecasts" / "overall_forecast.csv", index=False)
    plt.figure(figsize=(12, 5)); plt.plot(backtest["date"], backtest["actual"], label="Actual", color="#1f4e79"); plt.plot(backtest["date"], backtest["forecast"], label="Forecast", color="#d95f02"); plt.fill_between(backtest["date"], backtest["lower_bound"], backtest["upper_bound"], color="#d95f02", alpha=.18, label="90% empirical interval"); plt.title(f"Holdout forecast: {selected}"); plt.ylabel("BRL delivered product sales"); plt.legend(); plt.tight_layout(); plt.savefig(figures / "forecast_holdout.png", dpi=160); plt.close()
    plt.figure(figsize=(12, 5)); plt.plot(daily.index[-90:], daily[TARGET].iloc[-90:], label="Observed", color="#1f4e79"); plt.plot(future["date"], future["forecast"], label="Future forecast", color="#d95f02"); plt.fill_between(future["date"], future["lower_bound"], future["upper_bound"], color="#d95f02", alpha=.18, label="90% empirical interval"); plt.title(f"Next {HORIZON} days: {selected}"); plt.ylabel("BRL delivered product sales"); plt.legend(); plt.tight_layout(); plt.savefig(figures / "forecast_future.png", dpi=160); plt.close()
    print(f"Selected={selected}; test WAPE={test_metrics['wape_pct']:.2f}%; future={future_dates.min().date()} to {future_dates.max().date()}")


if __name__ == "__main__":
    main()
