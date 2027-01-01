# CP4 · Aplicación integrada para PJM
Versión pjm-cp3-cp4-v1.0.0 · 1 de enero de 2027

## Qué permite hacer
El prototipo está dirigido a un usuario que revisa pronósticos de demanda eléctrica. Permite escoger una fecha UTC, usar un historial de ejemplo o cargar un CSV propio, ejecutar el modelo del CP3 y ver las 24 horas pronosticadas. Presenta el valor central, el intervalo calibrado, el pico previsto, la hora con mayor incertidumbre y una nota breve para orientar la revisión del analista.

## Flujo y división de responsabilidades
1. El navegador envía la fecha y, si se adjunta, el CSV con timestamp_utc y demanda_mw.
2. La aplicación comprueba horas únicas, datos válidos y disponibilidad de las 168 horas previas. Crea las mismas variables que en CP3.
3. El modelo ajustado pronostica las 24 horas. Se ordenan los cuantiles y se aplica a los límites la corrección congelada con noviembre.
4. El sistema obtiene el pico de P50, los límites en esa hora y el momento con mayor ancho. Las cifras se calculan en Python y se presentan directamente.
5. SmolLM2-135M-Instruct genera una nota de revisión mediante decodificación restringida a frases admisibles según los hechos del pronóstico. El usuario conserva la decisión.

## Capa generativa
Se usa **SmolLM2-135M-Instruct** de HuggingFaceTB, Apache-2.0, ONNX INT8, con ONNX Runtime en CPU. La revisión y los archivos de origen están fijados en narrative.py. El contexto enviado al modelo contiene solo hechos calculados. Una amplitud relativa de 15 % o más activa frases centradas en revisar el intervalo. Por debajo de ese umbral, las frases priorizan el pico. El 15 % es una regla de interfaz demostrativa, independiente de la calibración estadística.

El LLM selecciona la formulación mediante sus probabilidades de tokens. La restricción limita el alcance de la nota y evita agregar cifras, explicaciones causales o acciones de operación. Las plantillas admisibles y el control humano hacen auditable el resultado. La arquitectura usa generación condicionada por la salida del pronosticador. Corresponde confirmar con el docente la aceptación de esta arquitectura. Si falla el redactor, la app indica su indisponibilidad y muestra el pronóstico.

## Evaluación técnica

| Comprobación | Resultado |
| --- | --- |
| Pronóstico, orden de límites y pico fiel a los datos CP3 | 6 de 6 fechas |
| Nota dentro del conjunto admisible y pertinente a la regla de revisión | 6 de 6 fechas |
| CSV de ejemplo coincide con el historial incorporado | 1 de 1 |
| Historial incompleto, columnas incorrectas y fecha inválida | 3 de 3 rechazos controlados |

Se cubrieron ambas ramas de la regla con tres casos de cada tipo. La pertinencia se comprobó con el criterio automatizado de elegibilidad. La percepción de utilidad queda para la prueba de uso. La latencia y la nota de cada caso están en results/evaluacion_cp4.csv. En la prueba en CPU, las respuestas locales tardaron alrededor de un segundo o menos por fecha. El costo por llamada de API externa fue cero. La instalación y la primera descarga del LLM requieren Internet y aproximadamente 133 MiB de archivos del modelo.

## Validación de uso · Registro por completar
El requisito de un representante del público objetivo **queda pendiente**. Tarea de 3 minutos para un analista de demanda o representante autorizado del perfil: pronosticar el 8 de diciembre, localizar la hora del pico, leer el límite superior y explicar qué revisaría al leer la nota. Registrar únicamente rol, fecha, tarea completada, dificultad observada y sugerencia. Evitar nombres y contactos. Incorporar la observación real y registrar el ajuste decidido.

Ajustes realizados: control de historial incompleto, horas UTC, intervalos junto a P50, nota sujeta a revisión humana y mensajes de error visibles. Ajustes posteriores: registrar las sugerencias obtenidas en la prueba de uso y decidir su incorporación.

## Ejecución y exposición
En Windows con Python 3.12 de 64 bits, extraer el ZIP y abrir INICIAR_CP4.bat. Esperar a que aparezca la dirección http://127.0.0.1:7860 y abrirla en el navegador. Seleccionar la fecha predeterminada y pulsar **Pronosticar 24 horas**. Mostrar el pico, el intervalo y la nota. Desplegar la tabla horaria si se necesita detalle.

Dedicación sugerida (5 min): problema y CP3 (1 min), demostración (2 min), arquitectura y pruebas (1 min), limitaciones y validación de uso (1 min). Guía de ejecución, datos y código en el paquete. Presentación el 3 de enero de 2027.

Referencia del LLM: https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct
