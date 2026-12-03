# Entorno, despliegue y tests

**Criterios de la rúbrica:** Documentación y Despliegue (15%) · Configuración de Entorno y Estándares de Código (10%)

Salidas reales del 03/12/2026, en Windows 11 con Docker Desktop.

## Despliegue con una sola instrucción

```bash
./run.sh
```

`run.sh` hace `docker compose up -d --build` (redis, chroma, phoenix, ingesta, api y worker) y espera a que `/health` responda:

```text
 Container entregafinal-ingesta-1 Exited
 Container entregafinal-redis-1 Healthy
 Container entregafinal-worker-1 Started
 Container entregafinal-api-1 Started
Esperando a la API..
{"redis":true,"base_vectorial":{"coleccion":"colibri-conocimiento","fragmentos":35,"embeddings":"google"},"workers_en_api":0,"modelos":"llm","trazas":"http://phoenix:6006/v1/traces (proyecto colibri-intelligence)"}
Listo. API y documentación: http://127.0.0.1:8000/docs · Trazas: http://127.0.0.1:6006
```

La ingesta es un servicio que corre una vez y termina. Es incremental: compara los IDs (hash de documento, posición y texto) y solo sube lo nuevo, así que volver a levantar no gasta embeddings:

```text
ingesta: Ingesta en 'colibri-conocimiento': 0 subidos, 0 borrados, 35 sin cambios
{"fragmentos": 35, "subidos": 0, "borrados": 0, "sin_cambios": 35, "coleccion": "colibri-conocimiento", "embeddings": "google/gemini-embedding-001"}
```

Sin key: con `SIN_API=1` en el `.env`, `./run.sh` levanta lo mismo con modelos simulados y embeddings locales.

## Python 3.12 y dependencias

| Qué | Dónde | Resultado |
|---|---|---|
| Versión de Python | `pyproject.toml` (`requires-python = ">=3.12"`), `Dockerfile` (`FROM python:3.12-slim`) | `Python 3.12.10` en el entorno local |
| Dependencias con rangos | `pyproject.toml` (`[project]` y el extra `dev`) | — |
| Dependencias con versiones fijas | `requirements.txt` (las de la imagen) y `requirements-dev.txt` (más pytest, fakeredis y nbclient) | 21 de 21 con `==` |
| Consistencia | `python -m pip check` | `No broken requirements found.` |

## Variables de entorno y secretos

- `.env.example` documenta las **28 variables** (proveedor y modelos de cada rol, embeddings, límites por minuto, Chroma, Redis, Phoenix, workers, umbral de aprobación y API key opcional). Ningún modelo, colección ni URL está escrito en el código: todo sale de `app/config.py`, que lee el entorno.
- `.gitignore` excluye `.env`, `.venv/`, `__pycache__/` y `chroma_db/`. El único archivo de entorno en el repo es `.env.example` (`git ls-files | grep -i env`).
- Ninguna key en todo el historial: `git log --all -p | grep -cE "AIza[0-9A-Za-z_-]{30,}|sk-proj-…|sk-ant-api…"` → **0**.

## Tests

```bash
./run.sh test        # o: python -m pytest
```

```text
47 passed in 23.75s
```

| Archivo | Tests | Qué cubre |
|---|---|---|
| `tests/test_api.py` | 7 | `/health`, 202 inmediato con el job ya guardado, validaciones 422 y 404, `/ask` con fuentes, `/ask/stream` en SSE, API key y OpenAPI |
| `tests/test_conversacion.py` | 6 | Dos turnos que comparten memoria, un pedido a la vez por conversación (409), la conversación sobrevive a un reinicio, 404 |
| `tests/test_orquestador.py` | 13 | Análisis completo con RAG, aprobación humana (aprobar, rechazar y automática), mínimo privilegio, 5 pedidos concurrentes, falla → `FAILED`, otra instancia retoma un job pausado |
| `tests/test_rag.py` | 14 | Fragmentos con ID determinista, ingesta incremental, búsqueda híbrida (incluida una paráfrasis sin palabras en común), filtros, las tres defensas contra la alucinación |
| `tests/test_validador.py` | 7 | Validador determinista: fuentes y métricas inexistentes, referencias a turnos anteriores |

No necesitan Docker ni key: Redis falso (fakeredis), ChromaDB efímero con la base de conocimiento real, embeddings locales, modelos simulados y el checkpointer en memoria con el **mismo serializador que Redis**. Las mismas 47 pasaron en un clon limpio de GitHub con un entorno virtual nuevo.
