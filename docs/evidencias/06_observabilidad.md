# Observabilidad: trazas, costo y latencia en Arize Phoenix

**Criterio de la rúbrica:** Persistencia y Observabilidad (20%)

`app/observability.py` registra Phoenix con OpenInference (OpenTelemetry) e instrumenta LangChain y LangGraph. Cada nodo del grafo, cada llamada al LLM, cada búsqueda y cada herramienta quedan como un span, con su latencia, sus tokens y su costo. Cada traza lleva metadata (`job_id`, worker, `prompt_version`) y el `session.id` es el id de la conversación: los turnos de una conversación quedan agrupados en una sesión.

Para verlo en vivo: `./run.sh`, cualquier pedido a la API y http://127.0.0.1:6006 (proyecto `colibri-intelligence`). Las capturas son de la corrida final con Gemini (`scripts/pruebas_sistema.py`).

## 1. Una traza completa: el árbol de spans de un pedido al equipo de agentes

El supervisor decide, el investigador busca (RAG y reseñas), y cada llamada a Gemini aparece con su tiempo, sus tokens y su costo. A la derecha, la entrada y la salida del paso elegido.

![Traza de un análisis](../../screenshots/03_traza_analisis.png)

## 2. La traza de una consulta RAG

`EnsembleRetriever` corre BM25 (28 ms) y la búsqueda vectorial (532 ms, incluye el embedding de la pregunta) y fusiona; después vienen el prompt y el modelo (6,1 s). La salida muestra las fuentes válidas con su `chunk_id`.

![Traza RAG](../../screenshots/06_traza_rag.png)

## 3. Una aprobación humana reanudada

La traza arranca en `aprobacion_humana` con el `resume` que mandó la persona (aprobado, revisor y comentario), sigue en el `ejecutor` (el único nodo con efectos) y termina con el supervisor, el redactor y el validador.

![Traza de la aprobación](../../screenshots/04_traza_aprobacion.png)

## 4. Una conversación agrupada en una sesión

Los tres pasos de una conversación (la pregunta, el pedido de acción y la aprobación que lo reanudó), cada uno con sus tokens, su costo y su latencia.

![Sesión de una conversación](../../screenshots/05_sesion_conversacion.png)

## 5. Latencia (p50 y p95) y costo por ejecución

![Métricas de latencia y costo](../../screenshots/07_metricas_p95_y_costo.jpg)

![Lista de trazas con latencia, tokens y costo](../../screenshots/02_trazas_latencia_tokens_costo.jpg)

`python scripts/metricas_phoenix.py` lee la API GraphQL de Phoenix y arma el reporte de costo por ejecución ([`resultados/metricas_phoenix.json`](../../resultados/metricas_phoenix.json)). Corrida final con Gemini, 20 trazas en 12 sesiones:

| Métrica | Valor |
|---|---|
| Costo total | US$ 0,0671 (0,0419 de entrada y 0,0252 de salida) |
| Tokens | 166.678 (el 92% de entrada) |
| Latencia de las trazas | p50 24,9 s · p95 107,2 s |
| Costo por pedido al equipo de agentes | medio US$ 0,0060 · mínimo 0,0015 · máximo 0,0114 |
