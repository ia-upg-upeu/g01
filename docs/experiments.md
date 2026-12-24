# Registro de experimentos



## CP2 — Evaluación de la línea base

Se comparó Chronos-T5 Tiny sin ajuste con una referencia que repite la demanda de la misma hora de la semana anterior. Ambos métodos se evaluaron sobre las mismas 480 horas de validación, del 11 al 30 de noviembre de 2025 en UTC. Para cada día se usaron 168 horas de historial para pronosticar las 24 siguientes.

| Método | MAE (MW) | RMSE (MW) |
|---|---:|---:|
| Misma hora de la semana anterior | 5.316,96 | 6.777,00 |
| Chronos-T5 Tiny sin ajuste (mediana P50) | 3.186,05 | 4.010,23 |

Chronos obtuvo errores menores en esta validación. Su intervalo P10–P90 cubrió el 64,38 % de las observaciones, frente al 80 % nominal. Se excluyeron las ventanas con datos faltantes. El ajuste fino se evaluará en el CP3 y diciembre queda reservado para comparar el modelo antes y después del ajuste.

[Cuaderno reproducible](../notebooks/cp2_pjm_pipeline.ipynb) · [Informe de avance](cp2_report.md)

## CP3 · Ajuste completo de Chronos-T5 Tiny

Versión **cp3-v1.0.0**. Ajuste de los 8.394.496 parámetros con AdamW, 200 pasos, lote 8, tasa 0,0001 y semilla 42. Se usaron 115 ventanas de julio a octubre, se eligió el punto de control del paso 80 con 20 ventanas de noviembre y se evaluó sobre las 576 horas reservadas de diciembre de 2025 UTC.

| Método | Horas | MAE (MW) | RMSE (MW) | Cobertura P10–P90 |
|---|---:|---:|---:|---:|
| Referencia semanal | 576 | 9.669,67 | 11.952,44 | Sin intervalo |
| Tiny sin ajuste | 576 | 5.566,76 | 7.248,82 | 53,82 % |
| Tiny ajustado | 576 | 4.856,10 | 6.470,94 | 52,08 % |

El MAE del Tiny ajustado bajó 12,77 % frente al Tiny sin ajuste. Δ MAE **−710,66 MW**, Δ RMSE **−777,88 MW** y Δ cobertura **−1,74 puntos porcentuales**. El ajuste redujo el error absoluto en **314 de 576 horas**. El signo de cada diferencia corresponde a ajustado menos sin ajuste. Ajuste en CPU de 91,57 s y pico de RAM de 1,00 GiB. La estimación previa para GPU queda sin verificación en ese hardware.

[Informe y análisis de errores](cp3_report.md) · [Métricas completas](../artifacts/cp3/metricas_diciembre.csv) · [Entorno, tiempos y huellas](../artifacts/cp3/ejecucion.json)
