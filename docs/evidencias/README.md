# Evidencias por criterio de la rúbrica

Pruebas concretas de que cada parte del sistema funciona: salidas reales de la API, logs del buscador, el recorrido del grafo y capturas. Los archivos 01 a 05 los genera `python scripts/evidencias.py` contra el sistema levantado con `./run.sh` (con la key de Gemini del `.env`). Cada pedido de esa corrida también queda como traza en Phoenix.

| # | Evidencia | Qué demuestra | Criterio |
|---|---|---|---|
| 01 | [API y validación](01_api_y_validacion.md) | Contratos Pydantic: respuestas 200 y 202, y errores 404 y 422 con el campo y el motivo, con el `curl` de cada uno | Robustez Técnica (25%) |
| 02 | [Asincronía](02_asincronia.md) | Pedidos en paralelo: la API responde en milisegundos y tres workers procesan a la vez | Robustez Técnica (25%) |
| 03 | [RAG: qué recupera](03_rag_recuperacion.md) | Fragmentos con sus metadatos, similitud coseno, puntaje BM25 y el orden final con RRF, con y sin filtro de categoría | Arquitectura (30%) |
| 04 | [El supervisor](04_supervisor.md) | Recorrido del grafo, la decisión y el motivo del supervisor en cada paso, y el informe validado | Arquitectura (30%) |
| 05 | [Memoria y reinicio](05_memoria_y_reinicio.md) | Una conversación de dos turnos que sobrevive a `docker compose restart api worker` | Persistencia y Observabilidad (20%) |
| 06 | [Observabilidad](06_observabilidad.md) | Trazas de Phoenix (árbol de spans, RAG, aprobación humana, sesión), p50 y p95, y costo por ejecución | Persistencia y Observabilidad (20%) |
| 07 | [Entorno, despliegue y tests](07_entorno_y_tests.md) | Python 3.12, dependencias, variables de entorno, `./run.sh` y los 47 tests en un clon limpio | Documentación y Despliegue (15%) · Entorno (10%) |
| 08 | [Swagger con un 200](08_swagger_ask_200.png) | La documentación interactiva de FastAPI (`/docs`) con una consulta ejecutada | Robustez Técnica (25%) |

Las pruebas de punta a punta de la corrida final están en [`resultados/`](../../resultados/): 9 ejecuciones del sistema (`pruebas_sistema.json`), la prueba de reinicio con una aprobación pendiente (`prueba_reinicio.json`), la evaluación del RAG con golden set (`evaluacion_rag.json`) y el costo medido desde Phoenix (`metricas_phoenix.json`).
