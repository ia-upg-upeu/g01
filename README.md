# g01 – Revisión asistida de reportes horarios de demanda eléctrica

| Campo | Información |
|---|---|
| Grupo | g01 |
| Integrante | Manuel Tuesta (@MTM-24-DATA) · Trabajo individual |
| Cliente | Área de Planeamiento de una distribuidora eléctrica ficticia en Iquitos |
| Modalidad | Datos de entrada en CSV y salida en texto |
| Estado | CP1 en revisión |

## 1. Problema y cliente (CP1)

Un analista de Planeamiento revisa los registros horarios de demanda eléctrica antes de incorporarlos a un reporte. Cuando encuentra un valor inusual, debe comprobar si corresponde a un cambio real de la demanda o a un error de registro.

Propongo una aplicación que estime un rango esperado para cada hora y marque los registros que quedan fuera de ese rango. Así, el analista puede revisar primero las horas señaladas y documentar el motivo de la revisión.

El piloto académico usará datos públicos del formulario EIA-930 para el operador PJM, de julio a diciembre de 2025. De los 4.411 registros seleccionados, 4.386 tienen un valor de demanda en megavatios.

**Métricas de éxito.** Mediré el error absoluto medio (MAE) en MW y el porcentaje de observaciones que quedan dentro del intervalo pronosticado. Compararé Chronos antes y después del ajuste en los mismos días de prueba. Para las alertas, mediré precisión, exhaustividad y F1 en casos simulados.

### PEAS del agente o aplicación

| Desempeño | Entorno | Actuadores | Sensores |
|---|---|---|---|
| Error del pronóstico en MW, cobertura del intervalo y F1 de las alertas simuladas. | Revisión de reportes horarios por un analista de Planeamiento. El piloto trabaja con datos públicos de PJM. | Muestra las horas señaladas y redacta una nota de revisión con referencias. | Recibe el CSV con la demanda, las marcas horarias, el día elegido y las fichas de verificación. |

[Propuesta completa del CP1](docs/CP1_Propuesta_balance_energia.md)

## 2. Artículo científico base (CP1)

Ansari, A. F., Stella, L., Turkmen, C., Zhang, X., Mercado, P., Shen, H., Shchur, O., Rangapuram, S. S., Pineda Arango, S., Kapoor, S., Zschiegner, J., Maddix, D. C., Wang, H., Mahoney, M. W., Torkkola, K., Wilson, A. G., Bohlke-Schneider, M. y Wang, Y. (2024). *Chronos: Learning the Language of Time Series*. Transactions on Machine Learning Research. https://arxiv.org/abs/2403.07815

El artículo explica cómo Chronos convierte una serie numérica en tokens para pronosticar valores futuros e intervalos. En mi proyecto usaré Chronos-T5 Tiny con 168 horas de historial de PJM para pronosticar las 24 horas siguientes. El programa comparará cada pronóstico con la demanda observada y señalará las horas que el analista debe comprobar.

**Viabilidad técnica.** Partiré de los pesos públicos de `amazon/chronos-t5-tiny` y haré una prueba corta en Google Colab para medir el tiempo y la memoria antes del ajuste completo.

## 3. Datos (CP2)
> Fuente, licencia, tamaño, partición (entrenamiento/validación/prueba), preprocesamiento y riesgos (privacidad, sesgos).
> **Los datos completos no van al repositorio**: dejen aquí el enlace y las instrucciones de descarga (ver `data/README.md`).

## 4. Línea base (CP2)
> Modelo preentrenado elegido (enlace en Hugging Face u otro), cómo se evaluó sin ajuste y resultados.

| Modelo | Métrica 1 | Métrica 2 | Observaciones |
|---|---|---|---|
| <modelo base> | | | |

## 5. Mejora sobre la línea base (CP3)
> Contribución de ajuste o mejora **acordada con el profesor**. No tiene que ser LoRA: puede ser ajuste fino (completo o eficiente), ingeniería de prompts, RAG, aumento o curaduría de datos, destilación, cambio de arquitectura u otra propuesta justificada. Describan qué hicieron, los parámetros principales y la comparación con la línea base. Detalles en `docs/experiments.md`.

- **Mejora acordada:** <descripción y fecha del acuerdo con el profesor>

| Modelo / versión | Métrica 1 | Métrica 2 | Δ vs. línea base |
|---|---|---|---|
| Línea base | | | |
| Con la mejora | | | |

## 6. Aplicación con LLM/VLM: RAG y/o agentes (CP4)
> Arquitectura (diagrama), componentes, herramientas del agente, fuente de documentos del RAG y ejemplos de uso.

```
usuario → app/ → recuperador (RAG) → LLM/VLM → respuesta
                   └→ herramientas del agente
```

## 7. Resultados, riesgos y limitaciones (Final)
> Resultados finales, análisis de errores, riesgos éticos y de seguridad (privacidad, alucinaciones, sesgos) y limitaciones.

## 8. Cómo ejecutar
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # completar las variables (nunca subir .env)
python -m pytest             # pruebas rápidas
python app/app.py            # interfaz de demostración
```

## 9. Informe final (Final)
- Proyecto en Overleaf (enlace de lectura): <https://www.overleaf.com/read/...>
- PDF: `docs/report/final-report.pdf`

## 10. Créditos y licencias
> Modelos, bibliotecas, código de terceros y datos usados, con su licencia. Indiquen claramente qué desarrolló el grupo.

## 11. Bitácora de entregas
| Entrega | PR | Tag | Fecha |
|---|---|---|---|
| CP1 | #<n> | `cp1` | |
| CP2 | | `cp2` | |
| CP3 | | `cp3` | |
| CP4 | | `cp4` | |
| Final | | `final` | |
