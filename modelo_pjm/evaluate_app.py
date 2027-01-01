"""Pruebas de integración y fidelidad. La aplicación debe estar iniciada."""
import json
from pathlib import Path
from time import perf_counter
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd

from forecast import ROOT
from narrative import CAP, options_for


def post(base, payload):
    request = Request(base + "/pronosticar", json.dumps(payload).encode(),
                      {"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=60) as result:
            return result.status, json.load(result)
    except HTTPError as error:
        return error.code, json.load(error)


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=7860)
    args = parser.parse_args()
    base = f"http://127.0.0.1:{args.port}"
    published = pd.read_csv(ROOT / "results/pronosticos_diciembre.csv")
    example = (ROOT / "data/ejemplo.csv").read_text()
    cases = []
    for date in ["2025-12-08", "2025-12-14", "2025-12-24", "2025-12-25", "2025-12-28", "2025-12-31"]:
        begin = perf_counter()
        status, output = post(base, {"fecha": date})
        assert status == 200 and output["estado_ia"] == "generada"
        assert output["nota"] in options_for(output["datos"])
        assert len(output["filas"]) == 24
        actual = pd.DataFrame(output["filas"])
        expected = published.loc[published.timestamp_utc.str.startswith(date), ["p10", "p50", "p90"]]
        np.testing.assert_allclose(actual[["p10","p50","p90"]].to_numpy(), expected.to_numpy(), atol=.051, rtol=0)
        assert (actual.p10 <= actual.p50).all() and (actual.p50 <= actual.p90).all()
        peak = expected.iloc[expected.p50.to_numpy().argmax()]
        peak_hour = int(expected.p50.to_numpy().argmax())
        assert output["datos"]["p50_pico"] == round(float(peak.p50))
        assert output["datos"]["hora_pico_utc"] == f"{peak_hour:02}:00"
        cases.append({"caso": date, "resultado": "OK", "tipo": "Pronóstico + nota",
                      "ancho_alto": output["datos"]["ancho_relativo"] >= CAP,
                      "llm_s": output["segundos_llm"], "api_s": round(perf_counter()-begin,3),
                      "nota": output["nota"]})
    good, out = post(base, {"fecha": "2025-12-08", "csv": example})
    default, baseline = post(base, {"fecha": "2025-12-08"})
    assert good == default == 200 and out["filas"] == baseline["filas"]
    cases.append({"caso": "CSV válido", "resultado": "OK", "tipo": "Coincide con ejemplo integrado"})
    for msg, payload in [
        ("Historial incompleto", {"fecha": "2025-12-08", "csv": "\n".join(example.splitlines()[:-1])}),
        ("Columnas incorrectas", {"fecha": "2025-12-08", "csv": "fecha,potencia\n2025-12-01,2000"}),
        ("Fecha inválida", {"fecha": "abc"}),
    ]:
        status, answer = post(base, payload)
        assert status == 400 and "error" in answer
        cases.append({"caso": msg, "resultado": "OK", "tipo": "Rechazo controlado"})
    pd.DataFrame(cases).to_csv(ROOT / "results/evaluacion_cp4.csv", index=False)
    print(pd.DataFrame(cases).to_string(index=False))


if __name__ == "__main__":
    main()
