"""Ajusta Chronos-T5 Tiny y congela la selección antes de evaluar diciembre."""
import argparse
from dataclasses import replace
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
from threading import Event, Thread
from time import perf_counter
from urllib.request import Request, urlopen
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import psutil
import torch
from chronos import BaseChronosPipeline

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from pjm_data import SOURCE_URL, load_pjm_series, split_pjm_series

LEVELS = (0.1, 0.5, 0.9)
TINY = "Tiny sin ajuste"
FITTED = "Tiny ajustado"
WEEKLY = "Referencia semanal"


def windows(block, context, horizon):
    result = []
    for i in range(context, len(block) - horizon + 1):
        if block.index[i].hour != 0:
            continue
        past, future = block.iloc[i-context:i], block.iloc[i:i+horizon]
        if past.notna().all() and future.notna().all():
            result.append((past, future))
    return result


def tensors(day_windows):
    return tuple(torch.tensor(np.stack([pair[i].to_numpy() for pair in day_windows]),
                              dtype=torch.float32) for i in (0, 1))


def tokenize(tokenizer, inputs, device):
    past, target = inputs
    tokens, mask, scale = tokenizer.context_input_transform(past)
    labels, label_mask = tokenizer.label_input_transform(target, scale)
    labels = labels.masked_fill(~label_mask.bool(), -100)
    return tuple(array.to(device) for array in (tokens, mask, labels))


def loss(model, items, indices):
    tokens, mask, labels = (item[indices] for item in items)
    return model(input_ids=tokens, attention_mask=mask, labels=labels).loss


def weight_signature(model):
    digest = sha256()
    for name, tensor in model.state_dict().items():
        digest.update(name.encode())
        digest.update(tensor.detach().cpu().contiguous().numpy().tobytes())
    return digest.hexdigest()


def fit(pipe, train, valid, cfg, device, out):
    torch.manual_seed(cfg["seed"])
    generator = torch.Generator().manual_seed(cfg["seed"])
    model = pipe.model.model
    total_params = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    initial_signature = weight_signature(model)
    # Configure only the training tokenizer for 24 targets. Keep the published
    # tokenizer vocabulary, scaling and inference configuration.
    tokenizer = replace(pipe.tokenizer.config, prediction_length=cfg["horizon"]).create_tokenizer()
    train = tokenize(tokenizer, train, device)
    valid = tokenize(tokenizer, valid, device)
    batch_size = cfg["batch_size"]
    optimizer = torch.optim.AdamW(model.parameters(), lr=cfg["learning_rate"],
                                  weight_decay=cfg["weight_decay"])
    logs = []

    def validate():
        model.eval()
        values = []
        with torch.no_grad():
            for start in range(0, len(valid[0]), batch_size):
                end = min(start + batch_size, len(valid[0]))
                batch = slice(start, end)
                weight = int((valid[2][batch] != -100).sum())
                values.append((float(loss(model, valid, batch)), weight))
        model.train()
        return float(np.average([x for x, _ in values], weights=[n for _, n in values]))

    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)
    peak_rss = [psutil.Process().memory_info().rss]
    stop_sampling = Event()

    def sample_rss():
        process = psutil.Process()
        while not stop_sampling.wait(0.02):
            peak_rss[0] = max(peak_rss[0], process.memory_info().rss)

    sampler = Thread(target=sample_rss, daemon=True)
    sampler.start()
    start = perf_counter()
    step10 = None
    last = []
    order = torch.empty(0, dtype=torch.long)
    best_state = None
    initial_validation = validate()
    best = float("inf")
    selected = None
    logs.append({"step": 0, "validation_loss": initial_validation, "seconds": 0.0})
    try:
        for step in range(1, cfg["steps"] + 1):
            if len(order) < batch_size:
                order = torch.cat((order, torch.randperm(len(train[0]), generator=generator)))
            indices, order = order[:batch_size].to(device), order[batch_size:]
            optimizer.zero_grad(set_to_none=True)
            train_loss = loss(model, train, indices)
            if not torch.isfinite(train_loss):
                raise RuntimeError(f"Pérdida no finita en el paso {step}")
            train_loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            train_value = float(train_loss.detach())
            last.append(train_value)
            if step == 10:
                step10 = perf_counter() - start
            row = {"step": step, "train_loss": train_value}
            if step % cfg["validation_every"] == 0 or step == cfg["steps"]:
                score = validate()
                row.update(validation_loss=score, train_mean=float(np.mean(last)))
                last.clear()
                if score < best:
                    best, selected = score, step
                    best_state = {n: t.detach().cpu().clone() for n, t in model.state_dict().items()}
                print(f"Paso {step:3d} | pérdida ajuste {row['train_mean']:.5f} | "
                      f"validación {score:.5f}", flush=True)
            row["seconds"] = perf_counter() - start
            logs.append(row)
    finally:
        stop_sampling.set()
        sampler.join()
    seconds = perf_counter() - start
    model.load_state_dict(best_state)
    model.eval()
    final_signature = weight_signature(model)
    if final_signature == initial_signature:
        raise RuntimeError("El checkpoint seleccionado no modificó los pesos.")
    model.save_pretrained(out / "pesos", safe_serialization=True)
    pd.DataFrame(logs).to_csv(out / "training_log.csv", index=False)
    return {
        "total_parameters": total_params, "trainable_parameters": trainable,
        "selected_step": selected, "selection": "mínima entropía cruzada en noviembre entre pasos ajustados",
        "validation_loss_initial": initial_validation, "validation_loss_selected": best,
        "training_with_validation_seconds": seconds, "first_10_steps_elapsed_seconds": step10,
        "peak_process_rss_gib": peak_rss[0] / 1024**3,
        "peak_cuda_allocated_gib": (torch.cuda.max_memory_allocated(device) / 1024**3
                                    if device.type == "cuda" else None),
        "initial_weights_fingerprint": initial_signature,
        "selected_weights_fingerprint": final_signature,
    }


def forecast(pipe, contexts, cfg):
    torch.manual_seed(cfg["seed"])
    start = perf_counter()
    quantiles, _ = pipe.predict_quantiles(contexts, prediction_length=cfg["horizon"],
                                          quantile_levels=list(LEVELS),
                                          num_samples=cfg["num_samples"])
    return quantiles.detach().cpu().numpy().reshape(-1, 3), perf_counter() - start


def point_metrics(observed, prediction):
    residual = observed - prediction
    return {"horas": len(residual), "mae_mw": np.abs(residual).mean(),
            "rmse_mw": np.sqrt(np.mean(residual**2))}


def summarize(frame, pred, prefix):
    actual = frame["real_mw"].to_numpy()
    result = point_metrics(actual, pred[:, 1])
    result["coverage"] = np.mean((actual >= pred[:, 0]) & (actual <= pred[:, 2]))
    for q, column in zip(LEVELS, pred.T):
        residual = actual - column
        result[f"pinball_p{round(q*100)}_mw"] = np.maximum(q*residual, (q-1)*residual).mean()
    frame[[f"{prefix}_p10", f"{prefix}_p50", f"{prefix}_p90"]] = pred
    return result


def error_analysis(frame, out):
    frame = frame.copy()
    frame["error_abs_base"] = (frame["base_p50"] - frame["real_mw"]).abs()
    frame["error_abs_ajuste"] = (frame["ajuste_p50"] - frame["real_mw"]).abs()
    frame["mejora_mw"] = frame["error_abs_base"] - frame["error_abs_ajuste"]
    choices = [
        ("mayor_mejora", frame[frame["mejora_mw"] > 0].nlargest(2, "mejora_mw")),
        ("mayor_deterioro", frame[frame["mejora_mw"] < 0].nsmallest(2, "mejora_mw")),
        ("mayor_error_ajustado", frame.nlargest(2, "error_abs_ajuste")),
    ]
    pd.concat([rows.assign(caso=label) for label, rows in choices]).to_csv(out / "casos_error.csv")
    records = []
    groups = np.where(frame.index.dayofweek < 5, "Lunes a viernes UTC", "Fin de semana UTC")
    for label, rows in frame.groupby(groups):
        for method, column in [(WEEKLY,"semanal_mw"),(TINY,"base_p50"),(FITTED,"ajuste_p50")]:
            records.append({"grupo": label, "metodo": method,
                            **point_metrics(rows["real_mw"], rows[column])})
    pd.DataFrame(records).to_csv(out / "errores_por_grupo.csv", index=False)
    return int((frame["mejora_mw"] > 0).sum())


def synthetic_alerts(frame, out, cfg):
    """Evalúa perturbaciones artificiales sobre objetivos; el historial queda intacto."""
    rng = np.random.default_rng(cfg["seed"])
    horizon = cfg["synthetic_stride"]
    positions = np.arange(0, len(frame), horizon) + rng.integers(0, horizon, size=len(frame)//horizon)
    observed = frame["real_mw"].to_numpy().copy()
    direction = rng.choice([-1, 1], size=len(positions))
    observed[positions] *= 1 + cfg["synthetic_change_fraction"] * direction
    inserted = np.zeros(len(frame), dtype=bool)
    inserted[positions] = True
    details = pd.DataFrame({"real_mw": frame["real_mw"], "valor_simulado_mw": observed,
                            "perturbacion_insertada": inserted}, index=frame.index)
    metrics = []
    for name, prefix in [(TINY, "base"), (FITTED, "ajuste")]:
        flagged = (observed < frame[f"{prefix}_p10"]) | (observed > frame[f"{prefix}_p90"])
        details[f"{prefix}_alerta"] = flagged
        tp, fp, fn = [int(x.sum()) for x in (flagged & inserted, flagged & ~inserted, ~flagged & inserted)]
        metrics.append({"metodo":name,"vp":tp,"fp":fp,"fn":fn,
                        "precision":tp/(tp+fp) if tp+fp else 0,
                        "exhaustividad":tp/(tp+fn) if tp+fn else 0,
                        "f1":2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0})
    pd.DataFrame(metrics).to_csv(out / "alertas_sinteticas.csv", index=False)
    details.to_csv(out / "casos_alertas_sinteticas.csv")


def plot_outputs(frame, out):
    log = pd.read_csv(out / "training_log.csv")
    points = log.dropna(subset=["validation_loss"])
    fig, ax = plt.subplots(figsize=(9, 4.2), layout="constrained")
    ax.plot(log["step"], log["train_loss"], color="#8cc8c1", alpha=.6, label="Entrenamiento por lote")
    ax.plot(points["step"], points["validation_loss"], "o-", color="#182f46", label="Validación (noviembre)")
    ax.set(xlabel="Paso", ylabel="Entropía cruzada", title="Ajuste fino de Chronos-T5 Tiny")
    ax.legend(frameon=False)
    fig.savefig(out / "curvas_ajuste.png", dpi=160)
    plt.close(fig)

    sample = frame.tail(7 * 24)
    fig, ax = plt.subplots(figsize=(9, 4.2), layout="constrained")
    ax.plot(sample.index, sample["real_mw"], label="Real", color="#182f46")
    ax.plot(sample.index, sample["base_p50"], label="Tiny sin ajuste", color="#b86548", alpha=.8)
    ax.plot(sample.index, sample["ajuste_p50"], label="Tiny ajustado", color="#008073")
    ax.set(ylabel="Demanda (MW)", title="Últimos siete días evaluados en diciembre de 2025 UTC")
    ax.legend(frameon=False)
    ax.tick_params(axis="x", rotation=25)
    fig.savefig(out / "pronosticos_diciembre.png", dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--model-dir", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    args = parser.parse_args()
    cfg_file = HERE / "config.json"
    cfg = json.loads(cfg_file.read_text())
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise SystemExit("Utiliza una carpeta nueva o vacía de resultados.")
    csv_path = args.csv
    if csv_path is None:
        csv_path = out.parent / "EIA930_BALANCE_2025_Jul_Dec.csv"
        if not csv_path.exists():
            with urlopen(Request(SOURCE_URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=90) as response:
                payload = response.read()
            csv_path.write_bytes(payload)
    source_hash = sha256(csv_path.read_bytes()).hexdigest()
    if source_hash != cfg["eia_csv_sha256"]:
        raise SystemExit(f"El CSV difiere del CP2 (SHA-256 {source_hash}). Usa la copia documentada.")
    train_block, val_block, test_block = split_pjm_series(load_pjm_series(csv_path))
    train_days, val_days = (windows(block, cfg["context"], cfg["horizon"])
                            for block in (train_block, val_block))
    if (len(train_days), len(val_days)) != (115, 20):
        raise RuntimeError("El recuento de ajuste y validación no coincide con CP2.")
    device = torch.device(("cuda" if torch.cuda.is_available() else "cpu") if args.device == "auto" else args.device)
    if device.type == "cuda" and not torch.cuda.is_available():
        raise SystemExit("Se solicitó CUDA, pero el entorno no tiene GPU disponible.")
    torch.set_num_threads(cfg["threads"])
    torch.manual_seed(cfg["seed"])
    model_source = str(args.model_dir) if args.model_dir else cfg["model"]
    model_args = {} if args.model_dir else {"revision": cfg["revision"]}
    start = perf_counter()
    pipe = BaseChronosPipeline.from_pretrained(model_source, device_map=str(device), **model_args)
    load_seconds = perf_counter() - start
    print(f"CP3 | dispositivo {device} | {len(train_days)} días de ajuste y {len(val_days)} de validación", flush=True)
    run = fit(pipe, tensors(train_days), tensors(val_days), cfg, device, out)
    del pipe
    test_days = windows(test_block, cfg["context"], cfg["horizon"])
    if len(test_days) != 24:
        raise RuntimeError("El recuento de prueba no coincide con CP2.")
    contexts, _ = tensors(test_days)
    frame = pd.concat([pd.DataFrame({"real_mw": target,
                                     "semanal_mw": context.iloc[:cfg["horizon"]].to_numpy()})
                       for context, target in test_days])
    base_pipe = BaseChronosPipeline.from_pretrained(model_source, device_map=str(device), **model_args)
    if weight_signature(base_pipe.model.model) != run["initial_weights_fingerprint"]:
        raise RuntimeError("Los pesos de inferencia base difieren de los pesos iniciales.")
    base_pred, base_seconds = forecast(base_pipe, contexts, cfg)
    del base_pipe
    adjusted_pipe = BaseChronosPipeline.from_pretrained(out / "pesos", device_map=str(device))
    if weight_signature(adjusted_pipe.model.model) != run["selected_weights_fingerprint"]:
        raise RuntimeError("La recarga no reprodujo los pesos seleccionados.")
    fitted_pred, fitted_seconds = forecast(adjusted_pipe, contexts, cfg)
    metrics = pd.DataFrame([
        {"metodo": WEEKLY, **point_metrics(frame["real_mw"].to_numpy(), frame["semanal_mw"].to_numpy())},
        {"metodo": TINY, **summarize(frame, base_pred, "base")},
        {"metodo": FITTED, **summarize(frame, fitted_pred, "ajuste")},
    ])
    metrics.to_csv(out / "metricas_diciembre.csv", index=False)
    frame.to_csv(out / "pronosticos_horarios.csv")
    improved = error_analysis(frame, out)
    synthetic_alerts(frame, out, cfg)
    plot_outputs(frame, out)
    run.update({
        "configuration": cfg, "device": str(device),
        "cpu": platform.processor(), "python": platform.python_version(),
        "gpu": torch.cuda.get_device_name(device) if device.type == "cuda" else None,
        "libraries": {p: version(p) for p in ("torch", "chronos-forecasting", "transformers",
                                             "huggingface-hub", "numpy", "pandas", "matplotlib", "psutil")},
        "load_base_seconds": load_seconds, "forecast_base_seconds": base_seconds,
        "forecast_adjusted_seconds": fitted_seconds, "train_windows": len(train_days),
        "validation_windows": len(val_days), "test_windows": len(test_days), "test_hours": len(frame),
        "test_start_utc": frame.index.min().isoformat(), "test_end_utc": frame.index.max().isoformat(),
        "test_hours_adjustment_reduced_abs_error": improved,
        "adjusted_safetensors_sha256": sha256((out/"pesos"/"model.safetensors").read_bytes()).hexdigest(),
        "code_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "data_sha256": source_hash,
    })
    (out/"ejecucion.json").write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n")
    print(metrics.round(4).to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
