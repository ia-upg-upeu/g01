# Registro de experimentos

| ID | Fecha | Modelo | Datos | Configuración | Métricas | Conclusión |
|---|---|---|---|---|---|---|
| E01 | | línea base | prueba | sin ajuste | | |
| E02 | | LoRA r=8 | entrenamiento/validación | lr=2e-4, 3 épocas | | |

## CP2 — Evaluación de la línea base

Se comparó Chronos-T5 Tiny sin ajuste con una referencia que repite la demanda de la misma hora de la semana anterior. Ambos métodos se evaluaron sobre las mismas 480 horas de validación, del 11 al 30 de noviembre de 2025 en UTC. Para cada día se usaron 168 horas de historial para pronosticar las 24 siguientes.

| Método | MAE (MW) | RMSE (MW) |
|---|---:|---:|
| Misma hora de la semana anterior | 5.316,96 | 6.777,00 |
| Chronos-T5 Tiny sin ajuste (mediana P50) | 3.186,05 | 4.010,23 |

Chronos obtuvo errores menores en esta validación. Su intervalo P10–P90 cubrió el 64,38 % de las observaciones, frente al 80 % nominal. Se excluyeron las ventanas con datos faltantes. El ajuste fino se evaluará en el CP3 y diciembre queda reservado para comparar el modelo antes y después del ajuste.

[Cuaderno reproducible](../notebooks/cp2_pjm_pipeline.ipynb) · [Informe de avance](cp2_report.md)
