# Datos

Los datos completos **no** se versionan. Documenten aquí:

| Conjunto | Fuente / enlace | Licencia | Tamaño | Uso |
|---|---|---|---|---|
| Demanda horaria de PJM (EIA-930) | [CSV oficial](https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_2025_Jul_Dec.csv) | [Política de reutilización de la EIA](https://www.eia.gov/about/) | 4.411 registros de PJM, 4.386 con demanda | Ajuste, validación y prueba |


La carpeta `data/sample/` puede contener pocos ejemplos pequeños (anonimizados) para pruebas y demostración.

## Descarga de datos para el CP2

La fuente es el formulario EIA-930 de la U.S. Energy Information Administration (EIA). Para el proyecto se utiliza la demanda horaria de PJM, en MW, de julio a diciembre de 2025 en UTC.

- [Descargar el CSV oficial de la EIA](https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_2025_Jul_Dec.csv)
- [Consultar la política de reutilización de la EIA](https://www.eia.gov/about/)

El [cuaderno del CP2](../notebooks/cp2_pjm_pipeline.ipynb) descarga el CSV automáticamente al ejecutar todas las celdas en Colab. Para usar una copia local, descarga el CSV, súbelo al entorno de Colab e indica su ruta en `source_override`, en la primera celda de código. El CSV completo se descarga desde la fuente y se mantiene fuera del repositorio.
