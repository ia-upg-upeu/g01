"""Aplicación local CP4. Servidor HTTP y API para la demostración."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
from time import perf_counter

import numpy as np
import pandas as pd

from forecast import ROOT, forecast, load_model, read_history
from narrative import explain, facts


def run_forecast(payload, bundle):
    if not isinstance(payload, dict):
        raise ValueError("La solicitud debe contener una fecha y, opcionalmente, un CSV.")
    chosen = pd.Timestamp(payload.get("fecha"), tz="UTC")
    if pd.isna(chosen) or chosen != chosen.normalize():
        raise ValueError("Selecciona una fecha válida.")
    start = perf_counter()
    contents = payload.get("csv")
    if contents is not None and not isinstance(contents, str):
        raise ValueError("El CSV debe enviarse como texto.")
    history = (read_history(StringIO(contents)) if contents else
               read_history(ROOT / "data/pjm_2025.csv"))
    frame = forecast(history, chosen, bundle)
    if not np.isfinite(frame.to_numpy()).all() or (frame.p50 <= 0).any():
        raise ValueError("El modelo produjo valores fuera del rango esperado.")
    info = facts(frame)
    forecast_seconds = perf_counter() - start
    status = "generada"
    generation_seconds = None
    try:
        note, generation_seconds = explain(info)
    except (ImportError, RuntimeError, OSError, ValueError):
        status = "no disponible"
        note = "El redactor no está disponible. La tabla y los intervalos están disponibles para revisión."
    forecast_rows = frame.round(1).assign(hora=frame.index.strftime("%H:%M"))
    return {
        "datos": info, "nota": note, "estado_ia": status,
        "segundos_pronostico": round(forecast_seconds, 3),
        "segundos_llm": round(generation_seconds, 3) if generation_seconds is not None else None,
        "modelo": bundle["version"], "filas": forecast_rows.to_dict(orient="records"),
    }


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, status=200, content_type="application/json; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def json_reply(self, item, status=200):
        self.reply(json.dumps(item, ensure_ascii=False).encode(), status)

    def do_GET(self):
        if self.path == "/":
            self.reply((ROOT / "index.html").read_bytes(), content_type="text/html; charset=utf-8")
        elif self.path == "/ejemplo.csv":
            self.reply((ROOT / "data/ejemplo.csv").read_bytes(), content_type="text/csv; charset=utf-8")
        else:
            self.json_reply({"error": "Ruta no encontrada."}, 404)

    def do_POST(self):
        if self.path != "/pronosticar":
            self.json_reply({"error": "Ruta no encontrada."}, 404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 2_000_000:
                raise ValueError("El contenido debe tener menos de 2 MB.")
            payload = json.loads(self.rfile.read(length))
            self.json_reply(run_forecast(payload, self.server.bundle))
        except (ValueError, TypeError, OverflowError) as exc:
            self.json_reply({"error": str(exc)}, 400)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=7860)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    server.bundle = load_model()
    print(f"Abre http://127.0.0.1:{args.port} en el navegador.", flush=True)
    server.serve_forever()
