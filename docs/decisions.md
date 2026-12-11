# Registro de decisiones

| Fecha | Decisión | Alternativas consideradas | Motivo |
|---|---|---|---|
| 2026-12-08 | Usar la demanda horaria de PJM publicada por la EIA. | Usar otro operador del mismo CSV o datos de una distribuidora de Loreto con autorización. | PJM ofrece datos públicos que el profesor puede descargar y comprobar. El piloto tiene 4.411 registros, de los cuales 4.386 tienen un valor de demanda en MW. |
| 2026-12-08 | Partir de Chronos-T5 Tiny preentrenado. | Usar Chronos-T5 Small, la variante que los autores ajustaron en el artículo. | Tiny tiene pesos públicos y es más pequeño. Primero mediré su desempeño sin ajuste y después comprobaré la viabilidad del ajuste en Colab. |
| 2026-12-08 | Separar los datos por fecha: julio a octubre para el ajuste, noviembre para validación y diciembre para prueba. | Dividir los registros al azar. | La separación temporal reserva datos posteriores y permite comparar ambos modelos con los mismos días de prueba. |
| 2026-12-08 | Marcar para revisión las horas que queden fuera del rango pronosticado. | Usar un umbral fijo para todas las horas. | El rango cambia según la hora y el historial. El sistema conserva el valor observado y el analista comprueba la causa de la diferencia. |
