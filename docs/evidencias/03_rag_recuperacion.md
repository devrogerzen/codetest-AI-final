# Qué recupera el RAG, con sus puntajes

**Criterio de la rúbrica:** Arquitectura y Coherencia del Sistema (30%)

Generado con `python scripts/evidencias.py` el 03/12/2026 14:31, contra el sistema levantado con `./run.sh`. Modelos: `gemini-3.5-flash-lite` (agentes) y `gemini-3.5-flash-lite` (supervisor); embeddings `gemini-embedding-001`; colección `colibri-conocimiento` con 35 fragmentos.

Búsqueda híbrida sobre la colección `colibri-conocimiento` de ChromaDB: los vectores (similitud coseno) y BM25 (palabras exactas) traen candidatos por separado y `EnsembleRetriever` los fusiona con Reciprocal Rank Fusion. Cada fragmento lleva sus metadatos (`chunk_id`, título, sección y categoría).

## «¿Qué flag hay que activar si falla el proveedor de pagos?»

**Vectores** (similitud coseno = 1 − distancia):

| # | chunk_id | Categoría | Similitud |
|---|---|---|---|
| 1 | `guia_incidentes.md#runbook-errores-5xx-en-pagos::0` | operaciones | 0.760 |
| 2 | `postmortem_pagos_2026-10.md#resumen-del-incidente::0` | postmortems | 0.747 |
| 3 | `postmortem_pagos_2026-10.md#causa-raiz::0` | postmortems | 0.721 |
| 4 | `postmortem_pagos_2026-10.md#impacto-en-clientes::0` | postmortems | 0.688 |
| 5 | `guia_incidentes.md#runbook-redis-caido-o-inaccesible::0` | operaciones | 0.676 |

**BM25** (puntaje de palabras exactas; tokens de la consulta: `flag activar falla proveedor pagos`):

| # | chunk_id | Categoría | Puntaje |
|---|---|---|---|
| 1 | `guia_incidentes.md#runbook-errores-5xx-en-pagos::0` | operaciones | 7.94 |
| 2 | `postmortem_pagos_2026-10.md#resumen-del-incidente::0` | postmortems | 4.69 |
| 3 | `arquitectura.md#flujo-de-una-compra::0` | arquitectura | 4.21 |
| 4 | `faq.json#faq-03::0` | devops | 3.39 |
| 5 | `despliegue.md#feature-flags::0` | devops | 3.24 |

**Resultado final (RRF, top-4)**, lo que va al prompt:

| # | chunk_id | Título > Sección |
|---|---|---|
| 1 | `guia_incidentes.md#runbook-errores-5xx-en-pagos::0` | Guía de incidentes de Colibrí > Runbook: errores 5xx en pagos |
| 2 | `postmortem_pagos_2026-10.md#resumen-del-incidente::0` | Postmortem: caída del proveedor de pagos (14/10/2026) > Resumen del incidente |
| 3 | `postmortem_pagos_2026-10.md#causa-raiz::0` | Postmortem: caída del proveedor de pagos (14/10/2026) > Causa raíz |
| 4 | `despliegue.md#feature-flags::0` | Proceso de despliegue de Colibrí > Feature flags |

## «Subí sin querer una contraseña a GitHub, ¿qué hago?»

**Vectores** (similitud coseno = 1 − distancia):

| # | chunk_id | Categoría | Similitud |
|---|---|---|---|
| 1 | `seguridad.md#gestion-de-secretos::0` | seguridad | 0.682 |
| 2 | `despliegue.md#ramas-y-revisiones::0` | devops | 0.643 |
| 3 | `faq.json#faq-07::0` | seguridad | 0.630 |
| 4 | `postmortem_pagos_2026-10.md#impacto-en-clientes::0` | postmortems | 0.617 |
| 5 | `postmortem_pagos_2026-10.md#causa-raiz::0` | postmortems | 0.615 |

**BM25** (puntaje de palabras exactas; tokens de la consulta: `subi querer contrasena github`):

Ningún fragmento comparte palabras con la consulta: BM25 no aporta candidatos (`BM25SinCeros`) y el orden final lo deciden los vectores. Es el caso de una paráfrasis.

**Resultado final (RRF, top-4)**, lo que va al prompt:

| # | chunk_id | Título > Sección |
|---|---|---|
| 1 | `seguridad.md#gestion-de-secretos::0` | Políticas de seguridad de Colibrí > Gestión de secretos |
| 2 | `despliegue.md#ramas-y-revisiones::0` | Proceso de despliegue de Colibrí > Ramas y revisiones |
| 3 | `faq.json#faq-07::0` | Preguntas frecuentes > ¿A quién le reporto un problema de seguridad? |
| 4 | `postmortem_pagos_2026-10.md#impacto-en-clientes::0` | Postmortem: caída del proveedor de pagos (14/10/2026) > Impacto en clientes |

## «¿Qué hay que revisar antes de un despliegue?» · filtro `categoria = devops`

**Vectores** (similitud coseno = 1 − distancia):

| # | chunk_id | Categoría | Similitud |
|---|---|---|---|
| 1 | `despliegue.md#ventanas-de-despliegue::0` | devops | 0.717 |
| 2 | `despliegue.md#despliegue-canary::0` | devops | 0.715 |
| 3 | `faq.json#faq-06::0` | devops | 0.713 |
| 4 | `despliegue.md#ramas-y-revisiones::0` | devops | 0.698 |
| 5 | `despliegue.md#migraciones-de-base-de-datos::0` | devops | 0.697 |

**BM25** (puntaje de palabras exactas; tokens de la consulta: `revisar antes despliegue`):

| # | chunk_id | Categoría | Puntaje |
|---|---|---|---|
| 1 | `despliegue.md#ramas-y-revisiones::0` | devops | 1.68 |
| 2 | `despliegue.md#ventanas-de-despliegue::0` | devops | 0.51 |
| 3 | `despliegue.md#despliegue-canary::0` | devops | 0.50 |
| 4 | `despliegue.md#rollback-manual::0` | devops | 0.44 |
| 5 | `despliegue.md#feature-flags::0` | devops | 0.36 |

**Resultado final (RRF, top-4)**, lo que va al prompt:

| # | chunk_id | Título > Sección |
|---|---|---|
| 1 | `despliegue.md#ventanas-de-despliegue::0` | Proceso de despliegue de Colibrí > Ventanas de despliegue |
| 2 | `despliegue.md#ramas-y-revisiones::0` | Proceso de despliegue de Colibrí > Ramas y revisiones |
| 3 | `despliegue.md#despliegue-canary::0` | Proceso de despliegue de Colibrí > Despliegue canary |
| 4 | `despliegue.md#rollback-manual::0` | Proceso de despliegue de Colibrí > Rollback manual |

