# API y validación con Pydantic

**Criterio de la rúbrica:** Robustez Técnica: Asincronía y Validación (25%)

Generado con `python scripts/evidencias.py` el 03/12/2026 14:26, contra el sistema levantado con `./run.sh`. Modelos: `gemini-3.5-flash-lite` (agentes) y `gemini-3.5-flash-lite` (supervisor); embeddings `gemini-embedding-001`; colección `colibri-conocimiento` con 35 fragmentos.

Cada endpoint tiene un modelo Pydantic de entrada y de salida. Un cuerpo inválido no llega al código: FastAPI responde **422** con el campo y el motivo. La documentación interactiva está en http://127.0.0.1:8000/docs ([captura](08_swagger_ask_200.png)).

Cada caso muestra el `curl` equivalente (el script usa `httpx`). En Windows con Git Bash, `curl -d` puede romper los acentos del cuerpo y la API responde `There was an error parsing the body`: en ese caso conviene probar desde http://127.0.0.1:8000/docs o mandar el JSON por stdin (`printf '%s' '{...}' | curl ... --data-binary @-`).

## Salud del sistema → HTTP 200

```bash
curl -s -X GET http://127.0.0.1:8000/health
```

Respuesta en 4 ms:

```json
{
  "redis": true,
  "base_vectorial": {
    "coleccion": "colibri-conocimiento",
    "fragmentos": 35,
    "embeddings": "google"
  },
  "workers_en_api": 0,
  "modelos": "llm",
  "trazas": "http://phoenix:6006/v1/traces (proyecto colibri-intelligence)"
}
```

## Pregunta válida a la base de conocimiento → HTTP 200

```bash
curl -s -X POST http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"pregunta": "¿Qué flag hay que activar si falla el proveedor de pagos?"}'
```

Respuesta en 8640 ms:

```json
{
  "pregunta": "¿Qué flag hay que activar si falla el proveedor de pagos?",
  "respuesta": "Si falla el proveedor de pagos, hay que activar el feature flag pagos_modo_cola [guia_incidentes.md#runbook-errores-5xx-en-pagos::0].",
  "encontrada": true,
  "fuentes": [
    {
      "chunk_id": "guia_incidentes.md#runbook-errores-5xx-en-pagos::0",
      "documento_id": "guia_incidentes.md#runbook-errores-5xx-en-pagos",
      "titulo": "Guía de incidentes de Colibrí",
      "seccion": "Runbook: errores 5xx en pagos",
      "categoria": "operaciones"
    }
  ],
  "recuperados": [
    "guia_incidentes.md#runbook-errores-5xx-en-pagos::0",
    "postmortem_pagos_2026-10.md#resumen-del-incidente::0",
    "postmortem_pagos_2026-10.md#causa-raiz::0",
    "despliegue.md#feature-flags::0"
  ],
  "descartadas": []
}
```

## Pregunta demasiado corta y k fuera de rango → HTTP 422

```bash
curl -s -X POST http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"pregunta": "hola", "k": 20}'
```

Respuesta en 4 ms:

```json
{
  "detail": [
    {
      "type": "string_too_short",
      "loc": [
        "body",
        "pregunta"
      ],
      "msg": "String should have at least 5 characters",
      "input": "hola",
      "ctx": {
        "min_length": 5
      }
    },
    {
      "type": "less_than_equal",
      "loc": [
        "body",
        "k"
      ],
      "msg": "Input should be less than or equal to 8",
      "input": 20,
      "ctx": {
        "le": 8
      }
    }
  ]
}
```

## Categoría que no existe → HTTP 422

```bash
curl -s -X POST http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"pregunta": "¿Qué flag hay que activar si falla el proveedor de pagos?", "categoria": "marketing"}'
```

Respuesta en 21 ms:

```json
{
  "detail": "No hay documentos con la categoría 'marketing' (hay: arquitectura, devops, operaciones, postmortems, seguridad)"
}
```

## Tarea con un pedido vacío → HTTP 422

```bash
curl -s -X POST http://127.0.0.1:8000/tasks \
  -H 'Content-Type: application/json' \
  -d '{"pedido": "corto"}'
```

Respuesta en 4 ms:

```json
{
  "detail": [
    {
      "type": "string_too_short",
      "loc": [
        "body",
        "pedido"
      ],
      "msg": "String should have at least 10 characters",
      "input": "corto",
      "ctx": {
        "min_length": 10
      }
    }
  ]
}
```

## Tarea con un id de conversación inválido → HTTP 422

```bash
curl -s -X POST http://127.0.0.1:8000/tasks \
  -H 'Content-Type: application/json' \
  -d '{"pedido": "Resumí el incidente de pagos de octubre.", "conversacion_id": "con espacios!"}'
```

Respuesta en 4 ms:

```json
{
  "detail": [
    {
      "type": "string_pattern_mismatch",
      "loc": [
        "body",
        "conversacion_id"
      ],
      "msg": "String should match pattern '^[A-Za-z0-9_-]+$'",
      "input": "con espacios!",
      "ctx": {
        "pattern": "^[A-Za-z0-9_-]+$"
      }
    }
  ]
}
```

## Job que no existe → HTTP 404

```bash
curl -s -X GET http://127.0.0.1:8000/tasks/no-existe
```

Respuesta en 4 ms:

```json
{
  "detail": "No existe el job no-existe"
}
```

