"""Ajusta el modelo, calibra en noviembre y evalúa diciembre."""
import copy
import json
import math
import platform
from sys import platform as sys_platform
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import GradientBoostingRegressor

from forecast import ROOT, QUANTILES, make_features, predict_quantiles, read_history

CONFIG = {
    "version": "pjm-cp3-cp4-v1.0.0",
    "seed": 42, "base_trees": 100, "extra_trees": 65, "learning_rate": 0.045,
    "max_depth": 2, "min_samples_leaf": 32, "target_coverage": 0.80,
}
PERIODS = [
    ("2025-01-01", "2025-07-01"), ("2025-07-01", "2025-11-01"),
    ("2025-11-01", "2025-12-01"), ("2025-12-01", "2026-01-01"),
]


def windows(series, lower, upper):
    lower, upper = pd.Timestamp(lower, tz="UTC"), pd.Timestamp(upper, tz="UTC")
    block = series.loc[(series.index >= lower) & (series.index < upper)]
    features, target, dates = [], [], []
    for start in pd.date_range(lower + pd.Timedelta(days=7), upper, inclusive="left"):
        hours = pd.date_range(start, periods=24, freq="h")
        observed = block.reindex(hours)
        if observed.isna().any():
            continue
        try:
            daily_features = make_features(block, start)
        except ValueError:
            continue
        features.append(daily_features)
        target.extend(observed.tolist())
        dates.extend(hours)
    return np.vstack(features), np.array(target), pd.DatetimeIndex(dates)


def metrics(real, median, intervals=None):
    error = real - median
    row = {"horas": len(real), "mae_mw": np.abs(error).mean(), "rmse_mw": np.sqrt(np.mean(error**2))}
    if intervals is not None:
        lower, upper = intervals[:, 0], intervals[:, 2]
        covered = (real >= lower) & (real <= upper)
        row.update(cubiertas=int(covered.sum()), cobertura=covered.mean(), ancho_mw=(upper-lower).mean(),
                   bajo_p10=int((real < lower).sum()), sobre_p90=int((real > upper).sum()))
        for q, col in zip(QUANTILES, intervals.T):
            residual = real - col
            row[f"pinball_p{int(q*100)}"] = np.maximum(q * residual, (q-1) * residual).mean()
    return row


def peak_rss_mib():
    if sys_platform == "win32":
        return None
    import resource
    maximum = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return maximum / (1024**2 if sys_platform == "darwin" else 1024)


def main():
    begin = perf_counter()
    result = ROOT / "results"
    result.mkdir(exist_ok=True)
    data = read_history(ROOT / "data/pjm_2025.csv")
    base, train, valid, test = [windows(data, *period) for period in PERIODS]
    assert [len(block[1]) for block in (train, valid, test)] == [115*24, 20*24, 576]
    assert str(test[2][0]) == "2025-12-08 00:00:00+00:00"
    prev = pd.read_csv(ROOT / "data/chronos_cp3.csv", parse_dates=["timestamp_utc"])
    assert list(prev.timestamp_utc) == list(test[2])
    assert np.array_equal(prev.real_mw.to_numpy(), test[1])
    assert np.array_equal(prev.semanal_mw.to_numpy(), test[0][:, 7])

    models, adapted, log = [], [], []
    pretrain_seconds, adaptation_seconds = 0.0, 0.0
    for quantile in QUANTILES:
        fit_start = perf_counter()
        model = GradientBoostingRegressor(
            loss="quantile", alpha=quantile, n_estimators=CONFIG["base_trees"],
            learning_rate=CONFIG["learning_rate"], max_depth=CONFIG["max_depth"],
            min_samples_leaf=CONFIG["min_samples_leaf"], random_state=CONFIG["seed"], warm_start=True,
        )
        model.fit(base[0], base[1] - base[0][:, 5])
        pretrain_seconds += perf_counter() - fit_start
        models.append(model)
        fit_start = perf_counter()
        continued = copy.deepcopy(model)
        continued.n_estimators += CONFIG["extra_trees"]
        continued.fit(train[0], train[1] - train[0][:, 5])
        adaptation_seconds += perf_counter() - fit_start
        adapted.append(continued)
        for step, loss in enumerate(continued.train_score_, 1):
            log.append({"cuantil": quantile, "arbol": step, "perdida_pinball": loss,
                        "fase": "preentrenamiento" if step <= CONFIG["base_trees"] else "ajuste"})

    # CQR agrupado por hora de pronóstico. Se fija exclusivamente con noviembre.
    fit_start = perf_counter()
    validation_raw = predict_quantiles(adapted, valid[0])
    scores = np.maximum(validation_raw[:, 0] - valid[1], valid[1] - validation_raw[:, 2])
    ordinal = min(len(scores), math.ceil((len(scores)+1)*CONFIG["target_coverage"]))
    radius = float(max(0, np.partition(scores, ordinal-1)[ordinal-1]))
    offset = np.array([-radius, 0, radius])
    calibration_seconds = perf_counter() - fit_start
    bundle = {"models": adapted, "radius": radius, "version": CONFIG["version"]}
    joblib.dump(bundle, result / "modelo.joblib", compress=3)
    joblib.dump({"models": models, "radius": 0., "version": CONFIG["version"]}, result / "modelo_base.joblib", compress=3)
    fit_start = perf_counter()
    x_test, y, dates = test
    raw = predict_quantiles(adapted, x_test)
    calibrated = raw + offset
    inference_seconds = perf_counter() - fit_start
    variants = {
        "Chronos Tiny sin ajuste": prev[["base_p10", "base_p50", "base_p90"]].to_numpy(),
        "Chronos Tiny ajustado": prev[["ajuste_p10", "ajuste_p50", "ajuste_p90"]].to_numpy(),
        "GB por cuantiles preentrenado": predict_quantiles(models, x_test),
        "GB por cuantiles ajustado": raw,
        "GB por cuantiles ajustado y calibrado": calibrated,
    }
    weekly = x_test[:, 7]
    scores_test = [{"metodo": "Referencia semanal", **metrics(y, weekly)}]
    scores_test.extend({"metodo": name, **metrics(y, array[:, 1], array)} for name, array in variants.items())
    pd.DataFrame(scores_test).to_csv(result / "metricas.csv", index=False)
    pd.DataFrame([
        {"metodo": "GB ajustado", **metrics(valid[1], validation_raw[:, 1], validation_raw)},
        {"metodo": "GB ajustado y calibrado", **metrics(valid[1], validation_raw[:, 1], validation_raw + offset)},
    ]).to_csv(result / "calibracion_noviembre.csv", index=False)
    pd.DataFrame(log).to_csv(result / "entrenamiento.csv", index=False)
    daily = pd.DataFrame({"timestamp_utc": dates, "real": y, "semanal": weekly,
                          "p10": calibrated[:, 0], "p50": calibrated[:, 1], "p90": calibrated[:, 2]})
    daily["cubierta"] = (daily.real >= daily.p10) & (daily.real <= daily.p90)
    daily["error_abs"] = (daily.real - daily.p50).abs()
    daily.to_csv(result / "pronosticos_diciembre.csv", index=False)
    subgroups = []
    for name, mask in {
        "Laborable": dates.dayofweek < 5, "Fin de semana": dates.dayofweek >= 5,
        "Madrugada 00–05": dates.hour < 6, "Mañana 06–11": (dates.hour >= 6)&(dates.hour < 12),
        "Tarde 12–17": (dates.hour >= 12)&(dates.hour < 18), "Noche 18–23": dates.hour >= 18,
    }.items():
        subgroups.append({"grupo": name, **metrics(y[mask], calibrated[mask, 1], calibrated[mask])})
    pd.DataFrame(subgroups).to_csv(result / "subgrupos.csv", index=False)
    run = {**CONFIG, "preentrenamiento_horas": len(base[1]), "ajuste_horas": len(train[1]),
           "validacion_horas": len(valid[1]), "prueba_horas": len(y), "correccion_por_lado_mw": radius,
           "orden_calibracion": ordinal, "preentrenamiento_s": pretrain_seconds,
           "ajuste_s": adaptation_seconds, "calibracion_s": calibration_seconds,
           "inferencia_576_s": inference_seconds, "pipeline_s": perf_counter()-begin,
           "pico_rss_mib": peak_rss_mib(),
           "python": platform.python_version(), "sklearn": sklearn.__version__,
           "plataforma": platform.platform(), "dispositivo": "CPU"}
    (result / "ejecucion.json").write_text(json.dumps(run, ensure_ascii=False, indent=2)+"\n")
    print(pd.DataFrame(scores_test).to_string(index=False))
    print(json.dumps(run, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
