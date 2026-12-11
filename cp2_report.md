# CP2 · Datos preparados y línea base

**Proyecto:** Revisión asistida de reportes horarios de demanda eléctrica.  
**Autor:** Manuel Tuesta · g01 · trabajo individual.  
**Fecha de preparación:** 10 de diciembre de 2026.

## 1. Origen y preparación

La serie proviene de la U.S. Energy Information Administration (EIA), formulario EIA-930, archivo semestral de balances. Se seleccionó el operador PJM entre julio y diciembre de 2025 en UTC. El objetivo es pronosticar la demanda horaria reportada en megavatios.

- [Descarga oficial del CSV](https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_2025_Jul_Dec.csv)
- [Descripción y notas de calidad de la EIA](https://www.eia.gov/electricity/930-content/about.html)
- [Política de reutilización](https://www.eia.gov/about/)
- SHA-256 de la copia evaluada: `1146158b972439db7c7f4cc7d0491e07644ddbf244d03b8ecb44cb2c833d10f1`.

Se filtró PJM y se convirtieron las marcas horarias a UTC y la demanda a valores numéricos. De 4.416 horas calendario, 4.411 tenían fila en el archivo y 4.386 tenían un valor de demanda. Las cinco horas sin fila están al inicio de julio. Las 25 filas con demanda vacía están en noviembre. No se encontraron duplicados. Se conserva una rejilla regular de una hora y se dejan los faltantes como valores ausentes.

La etiqueta de pronóstico es la demanda real de cada hora objetivo. Para cada día se usan 168 horas de historial para pronosticar las 24 horas siguientes. Cada ventana queda dentro de su propia partición. Se excluyen los días con faltantes en el historial o en las horas objetivo.

| Partición | Fechas en UTC | Horas calendario | Con demanda | Días con ventana completa |
|---|---|---:|---:|---:|
| Ajuste | Julio a octubre de 2025 | 2.952 | 2.947 | 115 |
| Validación | Noviembre de 2025 | 720 | 695 | 20 |
| Prueba reservada | Diciembre de 2025 | 744 | 744 | 24 |

## 2. Línea base y resultados medidos

La evaluación usó las mismas 480 horas de validación para los dos métodos, del 11 al 30 de noviembre en UTC. La referencia semanal repite el valor de la misma hora de la semana anterior. Chronos-T5 Tiny, revisión pública `29d8082`, usó los pesos preentrenados, sin ajuste, con semilla 42 y 20 trayectorias por día.

| Método | Horas | MAE (MW) | RMSE (MW) |
|---|---:|---:|---:|
| Misma hora de la semana anterior | 480 | 5.316,96 | 6.777,00 |
| Chronos-T5 Tiny sin ajuste (mediana) | 480 | 3.186,05 | 4.010,23 |

El MAE de Chronos fue menor en esta validación. El intervalo P10–P90 cubrió el **64,38 %** de los valores observados, por debajo del 80 % nominal. Se debe revisar esa cobertura antes de considerar el intervalo como criterio de alerta. La pérdida de cuantiles fue de 751,02 MW en P10, 1.593,02 MW en P50 y 682,09 MW en P90.

La evaluación se ejecutó en CPU con PyTorch 2.8.0 y `chronos-forecasting` 2.3.2. Se usaron una copia local del CSV y los pesos públicos ya descargados. En esa corrida la carga del modelo tomó 0,02 s y la inferencia 3,87 s. Estos tiempos excluyen la descarga y pueden variar según el equipo.

## 3. Preparación del ajuste y obstáculos

En el CP3 se propone partir de Chronos-T5 Tiny y ajustar sus aproximadamente ocho millones de parámetros, preferiblemente en Colab con GPU. Configuración inicial prevista: hasta 200 pasos, lote 8, tasa de aprendizaje 0,0001 y semilla 42. Si falta memoria, reducir el lote a 2 y acumular gradientes. Se mantienen las ventanas de 168 y 24 horas.

La inferencia en CPU ya fue comprobada. La memoria y el tiempo del ajuste en GPU aún se deben medir. La prueba corta de 10 pasos servirá para confirmar o corregir el presupuesto del CP1. En diciembre se repetirán las mismas métricas con la referencia semanal, Chronos sin ajuste y Chronos ajustado. Diciembre se mantuvo fuera de la evaluación del CP2.

La serie corresponde a un solo operador y seis meses. El CSV no trae etiquetas verificadas de anomalías reales. Si se evalúan alertas con perturbaciones simuladas, se identificará el carácter sintético de esos ejemplos y se distinguirán sus métricas de las de pronóstico.

## 4. Reproducción

Abrir [el cuaderno](../notebooks/cp2_pjm_pipeline.ipynb) en Colab y elegir **Entorno de ejecución → Ejecutar todo**. Para repetir los resultados de este informe, comprobar la huella de la fuente y usar CPU con las dependencias indicadas. La celda 4 instala las bibliotecas de Chronos. Las primeras tres celdas de código preparan los datos, delimitan los bloques y calculan la referencia semanal. El cuaderno registra las versiones, los tiempos y las métricas calculadas.

Para exponer el avance en cinco minutos, mostrar primero el origen y los faltantes. Después explicar la división por fechas y las ventanas de 168 y 24 horas. Cerrar con la comparación de MAE, la cobertura obtenida y la prueba de viabilidad pendiente para CP3.
