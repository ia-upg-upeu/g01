"""Pronóstico diario de PJM con árboles de gradiente por cuantiles."""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
QUANTILES = (0.10, 0.50, 0.90)
DEFAULT_MODEL = ROOT / "results/modelo.joblib"
LOOKBACK = 168
HORIZON = 24


def read_history(path):
    frame = pd.read_csv(path)
    required = {"timestamp_utc", "demanda_mw"}
    if not required.issubset(frame.columns):
        raise ValueError("El CSV requiere las columnas timestamp_utc y demanda_mw.")
    times = pd.to_datetime(frame["timestamp_utc"], utc=True, errors="raise", format="mixed")
    if times.isna().any() or times.duplicated().any() or (times != times.dt.floor("h")).any():
        raise ValueError("Las fechas deben ser horas válidas y sin duplicados.")
    demand = pd.to_numeric(frame["demanda_mw"], errors="raise")
    if np.isinf(demand).any() or (demand.dropna() <= 0).any():
        raise ValueError("La demanda disponible debe ser positiva y finita.")
    return pd.Series(demand.to_numpy(), index=pd.DatetimeIndex(times)).sort_index()


def make_features(history, start):
    index = pd.date_range(start - pd.Timedelta(hours=LOOKBACK), periods=LOOKBACK, freq="h")
    values = history.reindex(index).to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("Se requieren las 168 horas previas completas.")
    daily = values.reshape(7, HORIZON)
    hour = np.arange(HORIZON)
    angle = 2 * np.pi * hour / HORIZON
    weekday = start.dayofweek
    return np.column_stack([
        np.sin(angle), np.cos(angle), hour,
        np.full(HORIZON, weekday), np.full(HORIZON, int(weekday >= 5)),
        daily[-1], daily[-2], daily[0], daily[-3:].mean(axis=0),
        daily.mean(axis=0), np.full(HORIZON, daily[-1].mean()),
        np.full(HORIZON, daily[-1].max()),
        np.full(HORIZON, daily[-2].mean()),
        np.full(HORIZON, daily[-1].mean() - daily[-2].mean()),
    ])


def predict_quantiles(models, features):
    # Los modelos estiman la diferencia frente a la misma hora del día anterior.
    forecasts = np.column_stack([model.predict(features) for model in models])
    return np.sort(forecasts + features[:, [5]], axis=1)


def forecast(history, start, bundle):
    features = make_features(history, start)
    raw = predict_quantiles(bundle["models"], features)
    final = raw + np.array([-bundle["radius"], 0, bundle["radius"]])
    hours = pd.date_range(start, periods=HORIZON, freq="h")
    return pd.DataFrame(final, index=hours, columns=["p10", "p50", "p90"])


def load_model(path=DEFAULT_MODEL):
    return joblib.load(path)
