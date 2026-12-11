# CP1 · Revisión asistida de reportes horarios de demanda eléctrica

Proyecto aplicado de Inteligencia Artificial, Especialización en Ciencia de Datos, UPeU  
Modalidad individual  
Propuesta para revisión docente · Presentación breve del 6 de diciembre de 2026

## 1. Problema y beneficiario

**Cliente ficticio propuesto.** Área de Planeamiento de una distribuidora eléctrica en Iquitos. El usuario es el analista que revisa la serie de demanda antes de incorporarla a un reporte de balance de energía. Se toma como antecedente temático el trabajo sobre reportes de balance en Punchana. El caso de uso, el flujo descrito y la evaluación pública corresponden a un piloto académico.

**Necesidad.** El analista debe distinguir rápidamente qué horas conviene revisar y dejar una razón trazable. En el escenario propuesto, descarga el CSV, ordena los registros, compara los valores con el historial y deja una observación manual. La revisión repetitiva puede demorar el cierre y producir anotaciones poco uniformes. El beneficio esperado es priorizar la revisión y documentarla. Es una hipótesis que se contrastará en la prueba de uso.

**Evidencia inicial documental.** La U.S. Energy Information Administration (EIA) explica que la recolección casi en tiempo real está expuesta a interrupciones y errores, y describe controles para completar faltantes o corregir valores obvios. Esto documenta que el tipo de problema existe en reportes horarios. La validación del flujo local con un analista sigue pendiente. Véase [EIA, About the Hourly Electric Grid Monitor, nota de calidad de datos](https://www.eia.gov/electricity/930-content/about.html).

**Ejemplo ilustrativo, con cifras ficticias.** Si para las 10:00 el intervalo previsto fuese 95–105 MW y el CSV indicara 135 MW, el sistema conservaría el dato original y señalaría la fila. La nota remitiría al registro de origen, al intervalo y a un procedimiento de comprobación. Una demanda atípica puede ser real.

## 2. Solución y alcance

1. **Entrada.** El analista carga un CSV de una sola serie, con fecha y hora UTC, identificador de serie y demanda horaria en MW. Selecciona el día a revisar y proporciona el historial de las 168 horas anteriores.
2. **Procesamiento.** El sistema comprueba esquema, frecuencia, vacíos y duplicados. Chronos pronostica las 24 horas del día a partir del historial anterior. Una regla compara cada valor observado con los cuantiles 0,10 y 0,90 y marca las desviaciones para revisión. Las reglas de calidad informan por separado los problemas de formato o de integridad. Si el contexto es insuficiente, la aplicación indica que la serie requiere revisión de datos antes de pronosticar.
3. **Capa de IA generativa.** Un RAG recupera fichas breves de una guía académica sobre comprobación de la fuente, marcas horarias, unidades y picos reales. Se propone segmentar por ficha, obtener embeddings multilingües con `intfloat/multilingual-e5-small` y recuperar hasta tres fragmentos por similitud coseno desde un índice vectorial local. Qwen recibe los fragmentos y los hallazgos estructurados y redacta un borrador en español con referencias a sus fichas. Las cifras y las horas se toman de tablas calculadas por el sistema y las citas se cotejan contra los identificadores recuperados. Si faltan fuentes pertinentes, se solicita revisión manual. El corpus incluirá solo fichas autorizadas o de elaboración propia, con versión y origen. El CSV de entrenamiento se registra por separado.
4. **Salida.** Tabla de datos y alertas con fecha, valor observado, intervalo esperado y motivo. Borrador de nota con fuentes, listo para que el analista lo revise y lo exporte. Se propone una interfaz local en Gradio para el CP4.

**Alcance final.** Una serie horaria, revisión de un día por ejecución y demostración con archivos públicos o de ejemplo. El balance integral, el cálculo de pérdidas, la conexión con sistemas corporativos y la corrección automática de mediciones quedan fuera del prototipo. La decisión sobre cada alerta corresponde al analista.

## 3. Artículo científico base

Abdul Fatir Ansari, Lorenzo Stella, Caner Turkmen, Xiyuan Zhang, Pedro Mercado, Huibin Shen, Oleksandr Shchur, Syama Sundar Rangapuram, Sebastian Pineda Arango, Shubham Kapoor, Jasper Zschiegner, Danielle C. Maddix, Hao Wang, Michael W. Mahoney, Kari Torkkola, Andrew Gordon Wilson, Michael Bohlke-Schneider y Yuyang Wang. **Chronos: Learning the Language of Time Series.** *Transactions on Machine Learning Research*, octubre de 2024. [Ficha del artículo y versión publicada](https://www.amazon.science/publications/chronos-learning-the-language-of-time-series) · [arXiv:2403.07815](https://arxiv.org/abs/2403.07815).

El método escala los valores de una serie, los convierte en tokens mediante cuantización y usa una arquitectura T5 para generar trayectorias futuras. De las trayectorias obtiene cuantiles del pronóstico. Los autores incluyen un experimento de ajuste fino con Chronos-T5 Small. El proyecto adoptará ese enfoque de pronóstico probabilístico con los pesos Tiny de la misma familia y añadirá una regla de revisión y una nota con RAG, que son componentes del proyecto. La evaluación del artículo es de pronóstico. La utilidad de las alertas se probará por separado.

**Estado del artículo.** Propuesto para validación docente en el CP1. Se empleará el artículo validado en la exposición del 20/12. Si el profesor solicita un cambio, se actualizarán el método y el plan antes de continuar.

## 4. Modelos preentrenados

| Rol | Modelo, versión y origen de los pesos | Licencia y tarea |
|---|---|---|
| Pronóstico, ajuste y comparación | [Amazon Chronos-T5 Tiny](https://huggingface.co/amazon/chronos-t5-tiny/tree/29d8082), revisión pública `29d8082`, unos 8 millones de parámetros. Los pesos se publicaron en Hugging Face. | Apache 2.0. Pronóstico probabilístico de series temporales. Usa la metodología Chronos del artículo. [Código oficial de ajuste](https://github.com/amazon-science/chronos-forecasting/blob/main/scripts/README.md) |
| Generación de la nota | [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct), pesos oficiales de Qwen. | Apache 2.0. Generación de texto por instrucciones, con soporte para español. Se usará en inferencia, con las fichas recuperadas y los hallazgos calculados. |

Se registrará en Git la versión exacta del código y la revisión de los pesos utilizados. Se documentarán los créditos y los pasos de acceso a los pesos. La descarga y una inferencia de comprobación quedan para el inicio del CP2.

## 5. Conjunto de datos base

- **Fuente y acceso.** [EIA Hourly Electric Grid Monitor, Form EIA-930](https://www.eia.gov/electricity/gridmonitor/). En el panel se elige **Download Data**, **Six-Month Files**, **2025** y el archivo **Balance** de julio a diciembre ([EIA930_BALANCE_2025_Jul_Dec.csv](https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_2025_Jul_Dec.csv)). Se seleccionará la autoridad de balance **PJM** y las columnas `UTC Time at End of Hour` y `Demand (MW)`. Se guardarán el enlace, la fecha de descarga y el registro de limpieza.
- **Permiso.** Información pública de la EIA. Se dará crédito al organismo conforme a su [política de reutilización](https://www.eia.gov/about/), verificando si el archivo indica condiciones de terceros.
- **Formato y volumen.** CSV. Una serie de seis meses. La malla objetivo en UTC tiene **4.416 horas teóricas**. En el CSV descargado, el recorte a julio–diciembre UTC contiene **4.411 filas de PJM**, de las cuales **4.386** tienen demanda informada. Las 25 celdas vacías están en noviembre. Faltan las cinco primeras horas UTC de julio en el archivo semestral consultado. Se conservará la cobertura disponible.
- **Etiquetas.** El objetivo de pronóstico es la demanda numérica futura. Se desconoce una etiqueta verificable de anomalía real para este uso. Una copia de validación y otra de prueba recibirán picos y caídas sintéticos reproducibles, con semilla y marcas explícitas. Las series originales se conservarán para medir pronóstico. La evaluación sintética mide detección en escenarios controlados.
- **Adecuación.** La serie permite evaluar el tratamiento de registros de demanda horaria, su estacionalidad y la trazabilidad de las alertas. Los resultados serán válidos para el experimento académico. Su transferencia a Loreto requerirá datos y validación locales.

## 6. Viabilidad técnica y plan de entrenamiento

| Aspecto | Propuesta que se comprobará en Colab |
|---|---|
| Entorno | Google Colab con GPU, preferentemente una T4 de 16 GB si está disponible. La descarga, la limpieza y una inferencia pequeña pueden probarse en CPU. |
| Parámetros | Cargar el checkpoint Tiny y ajustar sus aproximadamente 8 millones de parámetros. Mantener la tokenización del checkpoint. Qwen se mantiene congelado. |
| Datos para ajustar | PJM de julio a octubre de 2025 UTC, 2.947 horas con demanda informada en el archivo consultado. Construir ventanas con 168 horas de contexto y 24 de objetivo, íntegramente dentro del entrenamiento. |
| Configuración inicial | Hasta 200 pasos de optimización, lote de 8, tasa de aprendizaje de 0,0001 y semilla fija. Usar el script de Chronos e inicializar desde los pesos preentrenados. Documentar versiones y medir la memoria pico y el tiempo. |
| Presupuesto estimado | 2–4 GB de memoria de GPU para el ajuste de Chronos y 10–25 minutos de entrenamiento, sin descargas. Son estimaciones de planificación que se revisarán con una prueba corta. |
| Plan alternativo | Reducir el lote a 2 con acumulación de gradientes y, si el tiempo lo exige, ejecutar 100 pasos. Mantener el mismo protocolo y horizonte de evaluación. Si no hay GPU, cronometrar un ensayo corto en CPU o usar un servidor institucional disponible. Si el plan sigue siendo inviable, acordar un cambio con el docente. |

## 7. Adaptación, evaluación y responsabilidades

**Protocolo temporal.** Entrenamiento de julio a octubre, validación en noviembre y prueba final en diciembre de 2025, todos en UTC. Los conteos disponibles son 2.947, 720 y 744 filas, respectivamente. Los 25 valores vacíos de noviembre se conservarán como faltantes. Se excluirán de la evaluación los días con objetivos incompletos o con huecos en su contexto anterior. Para el experimento se reservarán las primeras 168 horas de validación y de prueba como contexto propio de cada bloque. Se pronosticarán las 24 horas de cada día elegible usando únicamente observaciones anteriores al día evaluado. Los ajustes y umbrales se decidirán con entrenamiento y validación. Diciembre se reservará para las comparaciones congeladas. Los resultados de la línea base del CP2 se reportarán en noviembre con una configuración predefinida. En el CP3 se reevaluarán todas las referencias y el modelo ajustado juntos en diciembre.

**Comparaciones.** La línea base principal es Chronos-T5 Tiny sin ajuste (*zero-shot*). Se añade una referencia estacional que repite el valor de la misma hora de la semana previa. El pronóstico mediano se evaluará con **MAE** en MW. Los cuantiles de Chronos se evaluarán con pérdida de cuantiles y cobertura del intervalo. Para las alertas sintéticas se informarán **precisión, exhaustividad y F1** usando el mismo procedimiento de perturbación y la misma regla de comparación en las dos versiones de Chronos. Se registrarán aciertos, falsos positivos y omisiones. Para evaluar de forma aislada la detección, se perturbará el día objetivo conservando intacto su contexto histórico.

**Riesgos y manejo.** Picos legítimos pueden generar alertas, así que cada caso se somete a revisión humana. La pequeña muestra y el origen estadounidense limitan la extrapolación. Los huecos y duplicados se registrarán antes de construir ventanas. Los textos recuperados podrían contener instrucciones inadecuadas o la nota podría introducir afirmaciones sin sustento. El prototipo usará un corpus controlado, comprobará las citas y evaluará la fidelidad mediante casos de prueba, incluidos documentos con instrucciones maliciosas simuladas. Las credenciales quedan fuera de Git.

**Responsabilidad individual.** El autor documentará el problema y la evidencia en el CP1. En el CP2 preparará los datos y medirá la línea base. En el CP3 ejecutará el ajuste y analizará los errores. En el CP4 integrará el prototipo y probará su uso. También estará a cargo del versionamiento, las exposiciones y la defensa final.

## 8. Continuidad del proyecto

| Etapa | Versionamiento y exposición | Resultado esperado |
|---|---|---|
| CP1 | 04/12 y 06/12/2026 | Propuesta, evidencia documental, pesos identificados y plan para validación docente. Exposición de hasta 5 minutos y retroalimentación de hasta 3 minutos. |
| CP2 | 11/12 y 13/12/2026 | Pipeline reproducible, particiones, instrucciones, procedencia del CSV y métricas medidas de la línea base en validación. Se confirma o corrige el presupuesto de recursos. |
| Artículo base | 20/12/2026 | Exposición de 15 minutos y 5 de preguntas. Método, datos, métricas, resultados, limitaciones, análisis crítico y relación con el proyecto. |
| CP3 | 25/12 y 27/12/2026 | Ajuste, registros, versión de pesos y comparación en diciembre. Análisis de errores y de recursos realmente usados. |
| CP4 | 01/01 y 03/01/2027 | Gradio con modelo ajustado y RAG. Evaluar fidelidad, relevancia, citas, latencia y costo si aplica. Probar una tarea con al menos un representante del público objetivo. |
| Final | 09/01/2027 | Demostración y defensa individual. Repositorio reproducible, diapositivas, pesos o medio de acceso e informe con riesgos y limitaciones en la plantilla docente de Overleaf, con PDF en Git. |

**Entrega en Git.** Incorporar esta propuesta al README o a `docs/cp1.md` en el repositorio individual asignado en la organización de GitHub de la disciplina, siguiendo la plantilla del curso. Hacer un commit que identifique el avance y abrir un Pull Request para aceptación del profesor. El plazo oficial del PR del CP1 figura como **04/12/2026 a las 23:59**. El autor abrirá el PR para revisión del profesor. El CP2 requiere su propio PR.
