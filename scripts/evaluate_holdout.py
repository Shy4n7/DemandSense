"""
scripts/evaluate_holdout.py: Honest one-day-ahead accuracy check for DemandSense

The metrics shown in the app come from models that were trained on every row,
including the rows used for scoring, and their rolling features include the day
being predicted. This script avoids both problems:

  - it trains on the first 80% of each product's days and scores the last 20%
  - its rolling features only use earlier days

Nothing is saved, so the models in models/ are not affected.

Run from the project root:

    python scripts/evaluate_holdout.py
"""

import os
import sys

import numpy as np
import pandas as pd
import xgboost as xgb

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _PROJECT_ROOT)

from lib.predict_forecast import FEATURE_COLS, compute_metrics


def past_only_features(df: pd.DataFrame) -> pd.DataFrame:
    """Recompute lag and rolling features without using the current day."""
    df = df.sort_values("date").reset_index(drop=True)
    past = df["quantity"].shift(1)
    df["rolling_7d_mean"] = past.rolling(7, min_periods=1).mean()
    df["rolling_30d_mean"] = past.rolling(30, min_periods=1).mean()
    df["rolling_7d_std"] = past.rolling(7, min_periods=1).std()
    for lag in (1, 7, 14):
        df[f"lag_{lag}"] = df["quantity"].shift(lag)
    return df.fillna(0)


def score(actual: np.ndarray, predicted: np.ndarray) -> tuple:
    mape = np.mean(np.abs(actual - predicted) / np.maximum(actual, 1.0)) * 100
    return mape, np.sqrt(np.mean((actual - predicted) ** 2))


def main() -> None:
    data = pd.read_json(os.path.join(_PROJECT_ROOT, "data", "clean.json"), convert_dates=["date"])
    rows = []
    for product_id, history in data.groupby("stock_code"):
        shown = compute_metrics(product_id, history)
        df = past_only_features(history)
        split = int(len(df) * 0.8)
        train, test = df.iloc[:split], df.iloc[split:]
        model = xgb.XGBRegressor(
            n_estimators=200, learning_rate=0.05, max_depth=4,
            subsample=0.8, colsample_bytree=0.8, random_state=42,
        ).fit(train[FEATURE_COLS].values, train["quantity"].values)
        actual = test["quantity"].values.astype(float)
        rows.append([
            shown["mape"], shown["rmse"],
            *score(actual, model.predict(test[FEATURE_COLS].values)),
            *score(actual, test["lag_7"].values),
            *score(actual, test["rolling_7d_mean"].values),
        ])

    result = np.array(rows)
    print(f"{len(result)} products, average across products")
    print(f"{'Method':<42}{'MAPE':>8}{'RMSE':>8}")
    for i, name in enumerate([
        "Shown in the app (scored on training rows)",
        "XGBoost, held-out days",
        "Same day last week",
        "Mean of the last 7 days",
    ]):
        mape, rmse = result[:, 2 * i: 2 * i + 2].mean(axis=0)
        print(f"{name:<42}{mape:>7.1f}%{rmse:>8.1f}")


if __name__ == "__main__":
    main()
