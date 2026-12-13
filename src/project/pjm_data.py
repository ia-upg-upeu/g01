"""Preparación de la demanda horaria de PJM para el CP2."""

from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd


SOURCE_URL = (
    "https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/"
    "EIA930_BALANCE_2025_Jul_Dec.csv"
)
START = pd.Timestamp("2025-07-01", tz="UTC")
END = pd.Timestamp("2026-01-01", tz="UTC")


def load_pjm_series(csv_path=None):
    """Carga la demanda en MW, en una serie regular por hora en UTC."""
    if csv_path is None:
        request = Request(SOURCE_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(request, timeout=60) as response:
            payload = response.read()
    else:
        payload = Path(csv_path).read_bytes()

    headers = ["Balancing Authority", "UTC Time at End of Hour", "Demand (MW)"]
    raw = pd.read_csv(BytesIO(payload), usecols=headers)
    pjm = raw.loc[raw[headers[0]].eq("PJM"), headers[1:]].copy()
    pjm.columns = ["timestamp_utc", "demand_mw"]
    pjm["timestamp_utc"] = pd.to_datetime(
        pjm["timestamp_utc"], format="%m/%d/%Y %I:%M:%S %p", utc=True
    )
    pjm["demand_mw"] = pd.to_numeric(pjm["demand_mw"]).replace(
        [np.inf, -np.inf], np.nan
    )
    pjm = pjm.loc[pjm["timestamp_utc"].between(START, END, inclusive="left")]
    timestamps = pjm["timestamp_utc"]
    if pjm.empty or not timestamps.eq(timestamps.dt.floor("h")).all():
        raise ValueError("Revisar la cobertura o la frecuencia horaria de PJM.")

    duplicates = pjm.loc[pjm.duplicated("timestamp_utc", keep=False)]
    counts = duplicates.groupby("timestamp_utc")["demand_mw"].nunique(dropna=False)
    if counts.gt(1).any():
        raise ValueError("Hay horas duplicadas con valores distintos.")

    observed = pjm.drop_duplicates("timestamp_utc").set_index("timestamp_utc")
    hourly_index = pd.date_range(START, END, freq="h", inclusive="left")
    return observed["demand_mw"].reindex(hourly_index).rename_axis("timestamp_utc")


def split_pjm_series(series):
    """Devuelve las particiones de ajuste, validación y prueba en orden temporal."""
    november = pd.Timestamp("2025-11-01", tz="UTC")
    december = pd.Timestamp("2025-12-01", tz="UTC")
    return (
        series.loc[series.index < november],
        series.loc[(series.index >= november) & (series.index < december)],
        series.loc[series.index >= december],
    )
