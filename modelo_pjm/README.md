# CP3 revisado y CP4 · Demanda horaria PJM

Versión de entrega: **pjm-cp3-cp4-v1.0.0**.

- [CP3 · Ajuste, métricas y errores](docs/CP3.md)
- [CP4 · Aplicación, arquitectura y validación](docs/CP4.md)

## Abrir la aplicación en Windows

1. Extraer todo el ZIP y entrar en la carpeta `modelo_pjm`.
2. Con Python 3.12 de 64 bits instalado, hacer doble clic en `INICIAR_CP4.bat`. La primera ejecución instala las dependencias y descarga aproximadamente 133 MiB de archivos del redactor. Mantener abierta la ventana.
3. Abrir **http://127.0.0.1:7860** en Chrome. Pulsar **Pronosticar 24 horas** con la fecha predeterminada **8 de diciembre de 2025**. El CSV opcional `data/ejemplo.csv` contiene las 168 horas previas para la misma fecha.

## Comandos manuales

Crear un entorno Python 3.12 y ejecutar, desde esta carpeta:

```bash
python -m pip install -r requirements.txt
python narrative.py
python app.py
```

La aplicación escucha en la interfaz local, en el puerto 7860. Si el puerto está ocupado, usar `python app.py --port 7861`. Para evaluar la API dejar la aplicación abierta y ejecutar `python evaluate_app.py` en otra terminal con el mismo entorno. Si se cambió el puerto, usar también `--port 7861` al evaluar.

## Reproducir CP3

Ejecutar `python train.py`. El conjunto derivado está en `data/pjm_2025.csv`. Para reconstruirlo con los CSV oficiales archivados usar `python prepare_data.py ARCHIVO_ENE_JUN.csv ARCHIVO_JUL_DIC.csv`. Fuentes originales: [enero–junio](https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_2025_Jan_Jun.csv) y [julio–diciembre](https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_2025_Jul_Dec.csv). Los resultados históricos de Chronos provienen del [CP3 original](https://github.com/ia-upg-upeu/g01/blob/deliverable-cp3/artifacts/cp3/pronosticos_horarios.csv).

`results/modelo.joblib` contiene los árboles ajustados y la corrección de noviembre. `results/modelo_base.joblib` conserva los árboles iniciales. Los ficheros joblib se cargan únicamente desde este paquete o desde una corrida propia. Los pesos del redactor son externos, con licencia Apache-2.0 y revisión fijada en `narrative.py`. La carpeta `.llm` se crea al descargar esos pesos. La aplicación local usa archivos de PJM y funciona sin claves de API.

El registro de métricas, los casos y las curvas están en `results/`. En un entorno distinto los tiempos pueden variar. Se recomienda usar el modelo como apoyo a una revisión humana.

## GitHub y entrega

La carpeta `modelo_pjm` puede incorporarse al repositorio del curso mediante una rama separada. En GitHub Desktop, crear la rama a partir de la base que el docente haya indicado, copiar la carpeta extraída al repositorio, comprobar los cambios, confirmar, publicar la rama y abrir el Pull Request. Presentar el nuevo CP3 como revisión del anterior. Solicitar confirmación sobre el nuevo modelo, el sustento metodológico y la arquitectura de generación. La validación humana del CP4 se registra con el formato de `docs/CP4.md`.
