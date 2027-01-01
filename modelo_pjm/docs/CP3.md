# CP3 revisado · Pronóstico de demanda PJM
Versión pjm-cp3-cp4-v1.0.0 · 1 de enero de 2027

## Resultado
El modelo de árboles por cuantiles ajustado y calibrado cubrió **363 de 576 horas (63,02 %)**, frente a 300 de 576 (52,08 %) de Chronos-T5 Tiny ajustado. La cobertura aumentó **10,94 puntos porcentuales**, aunque quedó **16,98 puntos** por debajo del objetivo nominal del 80 %. El MAE aumentó 1.740,54 MW frente a Chronos ajustado. Se integró el modelo nuevo en CP4 para mostrar intervalos con mayor cobertura y explicitar este intercambio.

| Método | MAE (MW) | RMSE (MW) | Cobertura | Ancho medio (MW) |
| --- | ---: | ---: | ---: | ---: |
| Referencia semanal | 9.669,67 | 11.952,44 | — | — |
| Chronos Tiny sin ajuste | 5.566,76 | 7.248,82 | 53,82 % | 10.676,71 |
| Chronos Tiny ajustado | 4.856,10 | 6.470,94 | 52,08 % | 8.531,79 |
| Árboles por cuantiles preentrenados | 6.916,30 | 8.647,24 | 59,03 % | 14.255,20 |
| Árboles por cuantiles ajustados | 6.596,63 | 8.354,72 | 57,81 % | 12.670,63 |
| Árboles ajustados y calibrados | 6.596,63 | 8.354,72 | 63,02 % | 14.280,54 |

MAE y RMSE se calculan sobre el pronóstico puntual. La cobertura es la proporción de observaciones dentro del intervalo, incluidos sus límites. Todas las filas usan las mismas horas observadas del 8 al 31 de diciembre de 2025, en UTC.

## Datos y ajuste del modelo
Se usó demanda horaria pública EIA-930 de PJM. Para cada día se pronosticaron 24 horas desde las 00:00 UTC con las 168 horas anteriores. Se usaron la hora y el día de la semana, niveles de días anteriores y promedios del historial. El modelo aprende la diferencia frente a la demanda de la misma hora del día anterior. La línea base semanal conserva el valor de hace siete días.

| Fase | Periodo de 2025 | Ventanas completas | Uso |
| --- | --- | ---: | --- |
| Preentrenamiento propio | Enero a junio | 173 | Aprender el modelo inicial |
| Ajuste continuado | Julio a octubre | 115 | Añadir árboles con datos más recientes |
| Calibración | Noviembre | 20 | Estimar la corrección del intervalo |
| Prueba | 8 a 31 de diciembre | 24 | Comparar en 576 horas |

Se ajustaron tres GradientBoostingRegressor de scikit-learn con pérdida cuantil (0,10, 0,50 y 0,90). Se entrenaron 100 árboles por cuantil en el primer semestre y se añadieron 65 por cuantil en julio–octubre. Los árboles iniciales se conservan. El ajuste incorpora las reglas y valores de hoja de **195 árboles nuevos**. Hiperparámetros fijos: tasa 0,045, profundidad máxima 2, mínimo de 32 observaciones por hoja y semilla 42. Los tres cuantiles se ordenan antes de calibrar para evitar cruces.

## Calibración y alcance de la prueba
En noviembre se calculó, para cada hora, el máximo entre cuánto quedó la observación por debajo de P10 o por encima de P90. Se tomó el valor de orden 385 de 480 puntuaciones, truncado inferiormente en cero. La corrección resultante fue **804,95 MW por lado**, aplicada a los dos límites. P50 se conserva. El intervalo ajustado pasó de 74,79 % a 80,21 % en el propio conjunto de calibración y de 57,81 % a 63,02 % en diciembre. El ancho también aumentó. Los límites entregados son límites calibrados a partir de P10 y P90. La dependencia temporal y los cambios de demanda limitan la transferencia de la cobertura entre meses.

Diciembre se reutilizó para comparar con el CP3 anterior y no intervino en el entrenamiento ni en el cálculo de la corrección. Dado que este periodo ya era conocido por el estudio previo, la comparación es retrospectiva. Un periodo posterior reservado permitiría una confirmación independiente. El cambio incorpora un semestre adicional de historia y un nuevo método; la comparación mantiene constante el conjunto de prueba.

## Análisis de aciertos y fallas

| Hora UTC | Observado (MW) | P50 (MW) | Intervalo (MW) | Situación |
| --- | ---: | ---: | --- | --- |
| 11 dic · 18:00 | 111.179 | 111.153 | 104.470 a 113.682 | Dentro |
| 14 dic · 23:00 | 129.859 | 105.969 | 99.319 a 115.465 | Por encima |
| 15 dic · 13:00 | 135.399 | 112.642 | 100.320 a 121.913 | Por encima |

La cobertura fue 57,18 % en laborables y 80,56 % en fines de semana. De 213 horas fuera, 101 quedaron por debajo y 112 por encima. La franja con menor cobertura fue 12:00–17:00 UTC (56,25 %). Estos resultados orientan la revisión por franjas y días.

## Viabilidad y evidencia
El CP1 estimó 10–25 min y 2–4 GB de GPU, preferiblemente una T4. El nuevo ajuste en CPU tomó alrededor de **0,9 s**, tras aproximadamente **2,0 s** de preentrenamiento. El proceso completo tardó cerca de **3,1 s** con el CSV local. El pico fue aproximadamente **153 MiB de RAM** del proceso, una medida distinta de la memoria GPU estimada. Las mediciones exactas y el entorno están en results/ejecucion.json.

Los artefactos incluyen los modelos base y ajustado, el registro de pérdida por árbol, los pronósticos horarios y el código reproducible. El nuevo modelo se preentrenó para este proyecto con datos públicos. Corresponde documentar ante el docente la sustitución del artículo/modelo del CP1 y confirmar su aceptación.

## Referencias y demostración
- scikit-learn. Intervalos con regresión cuantílica por árboles. https://scikit-learn.org/stable/auto_examples/ensemble/plot_gradient_boosting_quantile.html
- Romano, Patterson y Candès. Conformalized Quantile Regression. https://arxiv.org/abs/1905.03222
- EIA-930. U.S. Energy Information Administration. https://www.eia.gov/electricity/gridmonitor/
- CP3 anterior del curso. https://github.com/ia-upg-upeu/g01/blob/deliverable-cp3/docs/cp3_report.md

Presentación (5 min): problema y objetivo (45 s), ajuste y particiones (75 s), tabla de resultados y ancho del intervalo (90 s), dos errores concretos (60 s) y limitaciones (30 s).
