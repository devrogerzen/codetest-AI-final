# Asincronía: pedidos en paralelo

**Criterio de la rúbrica:** Robustez Técnica: Asincronía y Validación (25%)

Generado con `python scripts/evidencias.py` el 03/12/2026 14:26, contra el sistema levantado con `./run.sh`. Modelos: `gemini-3.5-flash-lite` (agentes) y `gemini-3.5-flash-lite` (supervisor); embeddings `gemini-embedding-001`; colección `colibri-conocimiento` con 35 fragmentos.

## Tres preguntas a `/ask` al mismo tiempo

El cliente las manda juntas con `asyncio.gather`. Si la API las atendiera una detrás de otra, el total sería la suma; como todo es `async`, se superponen.

| Pregunta | HTTP | Tiempo |
|---|---|---|
| ¿Qué flag hay que activar si falla el proveedor de pagos? | 200 | 16.4 s |
| ¿Con qué comando se pasa Redis a la réplica? | 200 | 6.4 s |
| ¿Qué hay que hacer si se filtra una contraseña en el repositorio? | 200 | 6.2 s |

**Total: 16.4 s** (la suma de los tres sería 29.0 s).

## Tres tareas a `/tasks` al mismo tiempo

`POST /tasks` guarda el job en Redis, lo encola y responde **202** enseguida. Tres workers (corrutinas que hacen `BLPOP` sobre la cola) toman un job cada uno y corren el grafo en paralelo.

| Pedido | POST | Worker | Corrió (hora UTC del contenedor) | Duración | Estado |
|---|---|---|---|---|---|
| ¿Cómo impactó el incidente de pagos de octubre en la opinión... | 202 en 8 ms | worker-2 | 17:26:31 a 17:29:07 | 155.9 s | DONE |
| ¿Qué riesgos de seguridad tiene documentados Colibrí y qué r... | 202 en 12 ms | worker-1 | 17:26:31 a 17:27:59 | 87.4 s | DONE |
| ¿Cómo se despliega una versión nueva de Colibrí y qué hay qu... | 202 en 12 ms | worker-3 | 17:26:31 a 17:28:06 | 94.2 s | DONE |

**Total: 157.0 s** para los tres (la suma de las duraciones es 337.5 s): los horarios se superponen porque cada worker atiende su job sin bloquear a los otros.

Lo síncrono (Chroma y BM25) corre fuera del event loop: `asyncio.to_thread` en `app/worker.py` y `app/agents/research_agent.py`, y el executor de LangChain en las búsquedas. Las llamadas HTTP usan `httpx` y los SDK asíncronos, nunca `requests`.
