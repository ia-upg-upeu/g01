"""Reconstruye la serie PJM con los dos CSV oficiales archivados de EIA-930."""
import argparse
from hashlib import sha256
from pathlib import Path

import pandas as pd

from forecast import ROOT

COLUMNS = ["Balancing Authority", "UTC Time at End of Hour", "Demand (MW)"]
SOURCES = [
    ("2025-01-01", "2025-07-01", "fac4bb991dfa1dab3b4b35300ccab54ac99be13a40ce91954db8ddafb2816242"),
    ("2025-07-01", "2026-01-01", "1146158b972439db7c7f4cc7d0491e07644ddbf244d03b8ecb44cb2c833d10f1"),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("enero_junio", type=Path)
    parser.add_argument("julio_diciembre", type=Path)
    args = parser.parse_args()
    reports = []
    for path, (start, end, checksum) in zip((args.enero_junio, args.julio_diciembre), SOURCES):
        if sha256(path.read_bytes()).hexdigest() != checksum:
            raise ValueError(f"El CSV {path.name} difiere de la copia utilizada.")
        raw = pd.read_csv(path, usecols=COLUMNS)
        part = raw.loc[raw[COLUMNS[0]].eq("PJM"), COLUMNS[1:]].copy()
        part.columns = ["timestamp_utc", "demanda_mw"]
        part.timestamp_utc = pd.to_datetime(part.timestamp_utc, format="%m/%d/%Y %I:%M:%S %p", utc=True)
        part = part.loc[part.timestamp_utc.between(start, end, inclusive="left")]
        if part.groupby("timestamp_utc").demanda_mw.nunique(dropna=False).gt(1).any():
            raise ValueError("Fechas duplicadas con demanda distinta.")
        reports.append(part.drop_duplicates("timestamp_utc"))
    target = ROOT / "data/pjm_2025.csv"
    pd.concat(reports).sort_values("timestamp_utc").to_csv(target, index=False)
    print(target)


if __name__ == "__main__":
    main()
