# CP3 · Ajuste fino de Chronos-T5 Tiny para demanda horaria de PJM

Manuel Tuesta Moreno · g01 · Ingeniería con mención en Ciencia de Datos  
Versión reproducible **cp3-v1.0.0** · 23 de diciembre de 2026

## Resultado principal

El MAE del Tiny ajustado bajó 12,77 % frente al Tiny sin ajuste. Δ MAE **−710,66 MW**, Δ RMSE **−777,88 MW** y Δ cobertura **−1,74 puntos porcentuales**. El ajuste redujo el error absoluto en **314 de 576 horas**. El signo de cada diferencia corresponde a ajustado menos sin ajuste.

| Método | Horas | MAE (MW) | RMSE (MW) | Cobertura P10–P90 |
|---|---:|---:|---:|---:|
| Referencia semanal | 576 | 9.669,67 | 11.952,44 | Sin intervalo |
| Tiny sin ajuste | 576 | 5.566,76 | 7.248,82 | 53,82 % |
| Tiny ajustado | 576 | 4.856,10 | 6.470,94 | 52,08 % |

La referencia semanal repite la demanda de la misma hora de la semana anterior y produce un valor puntual. MAE es el error absoluto medio. RMSE es la raíz del error cuadrático medio. Ambos se expresan en megavatios (MW). La cobertura cuenta las observaciones dentro del intervalo de los percentiles 10 y 90. El nivel nominal es 80 %.

## Datos y protocolo temporal

Se reutilizó el módulo del CP2 y la misma copia del archivo semestral del formulario **EIA-930**. Se filtró al operador PJM, se conservó la frecuencia horaria en tiempo universal coordinado (UTC) y se descartaron ventanas con faltantes. Cada ventana consta de 168 horas de historial y 24 horas objetivo dentro de la misma partición. No se incorporaron variables externas a la serie de demanda.

| Etapa | Periodo en 2025 (UTC) | Ventanas diarias completas | Uso efectivo |
|---|---|---:|---|
| Ajuste | Julio a octubre | 115 | Actualizar pesos |
| Validación | Noviembre | 20 | Elegir el punto de control |
| Prueba final | Diciembre | 24 | Comparar los tres métodos |

Las **576 horas de prueba** abarcan del 8 al 31 de diciembre de 2025 (UTC). Para cada día, los métodos usaron únicamente datos observados antes del inicio de ese día. Las horas anteriores de diciembre sirven como contexto para inferencia. La actualización de pesos y la selección del punto de control concluyeron antes de calcular pronósticos de diciembre. Ambos Tiny usaron semilla 42, 20 trayectorias por día y P50 como pronóstico puntual.

[Archivo público de la EIA](https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_2025_Jul_Dec.csv) · [Informe del CP2](cp2_report.md)

## Ajuste y configuración

- Base inicial **amazon/chronos-t5-tiny** en revisión `29d808298f1a62493e7b9a5e08529d0d930fa189`. **8.394.496 parámetros ajustables** de **8.394.496 totales**. Ajuste completo de Tiny.
- AdamW, tasa constante **0,0001**, lote **8**, decaimiento de pesos **0,01**, recorte de gradiente a norma **1,0**, precisión FP32 y **200 pasos**.
- Se reutilizaron el escalado y la cuantización oficiales. El tokenizador de entrenamiento se configuró para los **24 objetivos** y los escaló con la información del historial. La pérdida fue entropía cruzada sobre los códigos. El programa implementa el bucle de ajuste en PyTorch e inicializa desde los pesos oficiales.
- Se midió la pérdida de validación antes del ajuste y cada 20 pasos. Entre los pasos ajustados, se eligió el **80** por menor pérdida de validación. La pérdida pasó de **2,4111** a **1,6455** en ese punto.
- Entorno real de cómputo **CPU**, cuatro hilos, Python 3.12.16. Versiones registradas en ejecución: torch 2.8.0+cpu, chronos-forecasting 2.3.2, transformers 4.57.6, huggingface-hub 0.36.0, numpy 2.2.6, pandas 2.2.3, matplotlib 3.10.3, psutil 7.0.0.

[Configuración](../src/project/cp3/config.json) · [Código de ajuste](../src/project/cp3/train_evaluate.py) · [Registro por paso](../artifacts/cp3/training_log.csv) · [Curvas](../artifacts/cp3/curvas_ajuste.png)

## Cuantiles y análisis de errores

| Modelo | Pérdida P10 (MW) | Pérdida P50 (MW) | Pérdida P90 (MW) |
|---|---:|---:|---:|
| Tiny sin ajuste | 1.519,26 | 2.783,38 | 1.531,47 |
| Tiny ajustado | 1.269,77 | 2.428,05 | 1.487,06 |

Se muestran dos mejoras y dos deterioros máximos al comparar el error absoluto de Tiny. Se incluyen además las dos horas de mayor error absoluto del modelo ajustado. Una hora puede pertenecer a dos criterios.

| Criterio | Hora UTC | Real (MW) | P50 base (MW) | P50 ajustado (MW) | Error base (MW) | Error ajustado (MW) |
|---|---|---:|---:|---:|---:|---:|
| mayor mejora | 2025-12-27 21:00 | 94.686,00 | 112.752,53 | 103.504,70 | 18.066,53 | 8.818,70 |
| mayor mejora | 2025-12-27 19:00 | 94.736,00 | 112.752,53 | 104.216,07 | 18.016,53 | 9.480,07 |
| mayor deterioro | 2025-12-15 20:00 | 126.181,00 | 121.676,33 | 116.403,68 | 4.504,67 | 9.777,32 |
| mayor deterioro | 2025-12-29 19:00 | 104.074,00 | 100.658,97 | 95.782,75 | 3.415,03 | 8.291,25 |
| mayor error ajustado | 2025-12-14 23:00 | 129.859,00 | 105.862,70 | 106.263,70 | 23.996,30 | 23.595,30 |
| mayor error ajustado | 2025-12-14 22:00 | 122.581,00 | 103.055,73 | 103.055,73 | 19.525,27 | 19.525,27 |

| Subgrupo | Método | Horas | MAE (MW) | RMSE (MW) |
|---|---|---:|---:|---:|
| Fin de semana UTC | Referencia semanal | 144 | 7.155,24 | 8.794,99 |
| Fin de semana UTC | Tiny sin ajuste | 144 | 5.350,31 | 7.696,50 |
| Fin de semana UTC | Tiny ajustado | 144 | 3.920,60 | 5.887,33 |
| Lunes a viernes UTC | Referencia semanal | 432 | 10.507,82 | 12.833,43 |
| Lunes a viernes UTC | Tiny sin ajuste | 432 | 5.638,91 | 7.093,32 |
| Lunes a viernes UTC | Tiny ajustado | 432 | 5.167,93 | 6.654,11 |

El ajuste redujo el error puntual, pero la cobertura cayó y se mantuvo lejos del 80 % nominal. Conviene revisar la calibración del intervalo antes de usarlo para alertas operativas. La pérdida de entrenamiento siguió bajando después del paso 80 mientras la validación dejó de mejorar, una señal compatible con sobreajuste. El resultado describe una serie, un mes de prueba y una ejecución. Los subgrupos son descriptivos. [Pronósticos horarios](../artifacts/cp3/pronosticos_horarios.csv) · [Gráfico de pronósticos](../artifacts/cp3/pronosticos_diciembre.png)

### Prueba complementaria de alertas sintéticas

Se perturbó una hora objetivo elegida por día con un aumento o descenso de 30 % (semilla 42). Se conservó el historial y se aplicó a ambos Tiny la misma regla de alerta, valor fuera de P10–P90. Las 24 perturbaciones son etiquetas artificiales. Los falsos positivos se cuentan sobre las horas a las que no se inyectó una perturbación. Estas métricas no validan la detección de anomalías reales.

| Modelo | Verdaderos positivos | Falsos positivos | Falsos negativos | Precisión | Exhaustividad | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Tiny sin ajuste | 24 | 257 | 0 | 8,54 % | 100,00 % | 0,157 |
| Tiny ajustado | 24 | 265 | 0 | 8,30 % | 100,00 % | 0,153 |

## Recursos y viabilidad

El CP1 estimó **10–25 minutos** y **2–4 GB de memoria de GPU** para un entorno Colab con GPU preferentemente T4. La ejecución del CP3 utilizó CPU. Completó los 200 pasos con validaciones en **91,57 s (1,53 min)**, sin incluir descargas, carga inicial ni inferencia final. El cronómetro iniciado antes de la validación inicial marcó **5,59 s** al llegar al paso 10. El pico de memoria residente del proceso, muestreado durante el ajuste, fue **1,00 GiB de RAM**. En la prueba de diciembre, la inferencia tomó **4,24 s** para Tiny base y **3,51 s** para Tiny ajustado.

La corrida confirma que el ajuste es viable en la CPU utilizada y documenta el cambio de entorno respecto al CP1. Queda pendiente medir los recursos en una T4 para comprobar la estimación de memoria de GPU. [Propuesta del CP1](CP1_Propuesta_balance_energia.md) · [Registro de entorno y tiempos](../artifacts/cp3/ejecucion.json)

## Identidad de los datos, código y pesos

- SHA-256 del CSV, idéntica a la del CP2: `1146158b972439db7c7f4cc7d0491e07644ddbf244d03b8ecb44cb2c833d10f1`.
- SHA-256 del programa ejecutado: `e8cb98a8f2d0b6739480a7794d0f0770d14b2701accb19f472a7c1cf5d9bb088`.
- SHA-256 de `model.safetensors` ajustado: `00eaa690416e302b5c988db331ad93a5da55632fe5439996be5b78e63a4e6a6e`.
- Los pesos ajustados se entregan en `Pesos_Chronos_T5_Tiny_CP3.zip`, junto con la configuración de inferencia y la licencia Apache-2.0 del modelo original. El ZIP de pesos se mantiene fuera del repositorio.
- La recarga del archivo de pesos ajustados se verificó antes de generar sus pronósticos.

[Ficha del modelo original de Amazon](https://huggingface.co/amazon/chronos-t5-tiny/tree/29d808298f1a62493e7b9a5e08529d0d930fa189) · [Diapositivas del artículo base](presentations/base-paper.pdf)
