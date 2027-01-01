"""Generación acotada de notas de revisión a partir del pronóstico."""
from functools import lru_cache
from pathlib import Path
from threading import Lock
from time import perf_counter
from urllib.request import urlretrieve

import numpy as np

ROOT = Path(__file__).resolve().parent
REVISION = "12fd25f77366fa6b3b4b768ec3050bf629380bac"
MODEL_ID = "HuggingFaceTB/SmolLM2-135M-Instruct"
ASSETS = {"tokenizer.json": "tokenizer.json", "model_int8.onnx": "onnx/model_int8.onnx"}
CAP = 0.15
LOCK = Lock()


def download():
    dest = ROOT / ".llm"
    dest.mkdir(exist_ok=True)
    for name, remote in ASSETS.items():
        target = dest / name
        if not target.exists():
            partial = target.with_suffix(".part")
            print(f"Descargando {name}…", flush=True)
            urlretrieve(f"https://huggingface.co/{MODEL_ID}/resolve/{REVISION}/{remote}", partial)
            partial.replace(target)


@lru_cache(maxsize=1)
def resources():
    import onnxruntime as ort
    from tokenizers import Tokenizer

    dest = ROOT / ".llm"
    if any(not (dest / asset).exists() for asset in ASSETS):
        raise RuntimeError("Faltan archivos del redactor. Ejecuta python narrative.py y vuelve a intentar.")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(str(dest / "model_int8.onnx"), sess_options=options,
                                   providers=["CPUExecutionProvider"])
    return session, Tokenizer.from_file(str(dest / "tokenizer.json"))


def guided_completion(prompt, sentences):
    """Decodifica una frase elegible. En cada paso restringe los tokens válidos."""
    with LOCK:
        session, tokenizer = resources()
        options = [tokenizer.encode(sentence, add_special_tokens=False).ids for sentence in sentences]
        scope = list(range(len(options)))
        generated = []
        request = tokenizer.encode(prompt, add_special_tokens=False).ids
        cache_names = [meta.name for meta in session.get_inputs()[3:]]
        past = [np.zeros((1, 3, 0, 64), dtype=np.float32) for _ in cache_names]
        seen = 0
        while True:
            allowed = {options[i][len(generated)] for i in scope if len(options[i]) > len(generated)}
            if not allowed:
                return sentences[scope[0]]
            feed = {
                "input_ids": np.array([request], dtype=np.int64),
                "attention_mask": np.ones((1, seen + len(request)), dtype=np.int64),
                "position_ids": np.arange(seen, seen + len(request), dtype=np.int64)[None, :],
                **dict(zip(cache_names, past)),
            }
            logits, *past = session.run(None, feed)
            token = max(sorted(allowed), key=lambda item: float(logits[0, -1, item]))
            scope = [i for i in scope if len(options[i]) > len(generated)
                     and options[i][len(generated)] == token]
            generated.append(token)
            seen += len(request)
            request = [token]


def facts(frame):
    peak = frame.iloc[int(frame.p50.to_numpy().argmax())]
    widest = (frame.p90-frame.p10).idxmax()
    width = float(frame.loc[widest, "p90"] - frame.loc[widest, "p10"])
    return {
        "fecha": str(frame.index[0].date()), "horas": len(frame),
        "hora_pico_utc": peak.name.strftime("%H:%M"), "p50_pico": round(float(peak.p50)),
        "inferior_pico": round(float(peak.p10)), "superior_pico": round(float(peak.p90)),
        "hora_intervalo_mas_ancho_utc": widest.strftime("%H:%M"),
        "ancho_maximo": round(width), "ancho_relativo": width/float(frame.loc[widest, "p50"]),
    }


def options_for(info):
    if info["ancho_relativo"] >= CAP:
        return [
            "Prioriza una revisión manual en la hora de mayor incertidumbre antes de usar el pronóstico.",
            "Revisa el pico previsto y verifica por separado la hora que presenta el intervalo más ancho.",
            "Consulta el intervalo más ancho antes de comunicar las cifras a otras personas.",
        ]
    return [
        "Prioriza la revisión del pico previsto y registra la hora para el siguiente turno.",
        "Revisa la franja del pico previsto y acompaña el valor central con su intervalo.",
        "Incluye la hora del pico previsto y su intervalo en la nota para el siguiente turno.",
    ]


def explain(info):
    prompt = (
        "<|im_start|>system\nEres asistente de un analista de demanda eléctrica. Redacta en español una "
        "recomendación breve que facilite la revisión humana. Usa solo los hechos disponibles. "
        "Cuando la incertidumbre sea alta, resalta su revisión; en otro caso prioriza el pico.\n"
        "<|im_end|>\n<|im_start|>user\n"
        f"Pico a las {info['hora_pico_utc']} UTC. Intervalo más ancho a las "
        f"{info['hora_intervalo_mas_ancho_utc']} UTC. Amplitud relativa "
        f"{info['ancho_relativo']:.0%}. Incertidumbre "
        f"{'alta' if info['ancho_relativo'] >= CAP else 'moderada'}."
        "\n<|im_end|>\n<|im_start|>assistant\n"
    )
    start = perf_counter()
    recommendation = guided_completion(prompt, options_for(info))
    return recommendation, perf_counter()-start


if __name__ == "__main__":
    download()
