# El supervisor reparte el trabajo

**Criterio de la rúbrica:** Arquitectura y Coherencia del Sistema (30%)

Generado con `python scripts/evidencias.py` el 03/12/2026 14:29, contra el sistema levantado con `./run.sh`. Modelos: `gemini-3.5-flash-lite` (agentes) y `gemini-3.5-flash-lite` (supervisor); embeddings `gemini-embedding-001`; colección `colibri-conocimiento` con 35 fragmentos.

**Pedido:** ¿Cómo impactó el incidente de pagos de octubre en la opinión de los clientes? Quiero saber qué pasó y cuánto cambiaron las reseñas.

**Estado:** DONE en 155.9 s · validado: True

## Recorrido del grafo

Cada nodo por el que pasó el pedido, en orden (sale de `stream_mode="updates"` de LangGraph y se guarda en el job):

```text
supervisor → investigador → supervisor → analista → supervisor → redactor → validador → supervisor
```

## Qué decidió el supervisor en cada paso, y por qué

El supervisor devuelve una `DecisionSupervisor` (Pydantic: siguiente, instrucción y motivo). Cada especialista deja su aporte en el estado compartido:

| Paso | Agente | Aporte |
|---|---|---|
| 1 | supervisor | -> investigador: Buscá reseñas de clientes y documentación sobre el incidente de pagos de octubre para comparar el período anterior y posterior al hecho. (No hay documentación ni reseñas de los dos períodos requeridos para evaluar el impacto.) |
| 2 | investigador | Encontré el documento `postmortem_pagos_2026-10.md`, que detalla la caída del proveedor de pagos ocurrida el 14/10/2026.   Se obtuvieron **4 reseñas** en el período anterior al incidente (07/10/2026 al 13/10/2026) y **7 reseñas** en el período posterior (15/10/2026 al 21/10/2026). [postmortem_pagos_2026-10.md#resumen-del-incidente, postmortem_pagos_2026-10.md#causa-raiz, postmortem_pagos_2026-10.md#impacto-en-clientes, postmortem_pagos_2026-10.md#acciones, resenas 2026-10-07/2026-10-13, resenas 2026-10-15/2026-10-21] |
| 3 | supervisor | -> analista: Calculá las métricas de sentimiento y estadísticas sobre las reseñas del período anterior (07/10/2026 al 13/10/2026) y posterior (15/10/2026 al 21/10/2026) para comparar el impacto del incidente. (Ya se cuenta con la documentación y las reseñas de ambos períodos por parte del investigador, pero todavía no se han calculado las métricas comparativas requeridas.) |
| 4 | analista | El incidente de pagos tuvo un impacto muy negativo: la calificación promedio cayó un 52,94% (pasando de 4,25 a 2,00 estrellas). Además, el porcentaje de reseñas con sentimiento negativo aumentó un 71,43 puntos porcentuales, alcanzando el 71,43% de las opiniones posteriores al hecho. [15 métricas] |
| 5 | supervisor | -> redactor: Redactá el informe final integrando la documentación del incidente de pagos de octubre y las métricas comparativas entre los períodos antes y después del hecho. (Ya se cuenta con la documentación, las reseñas de ambos períodos y las métricas calculadas, y no se solicitó ejecutar ninguna acción, por lo que según la regla 5 corresponde redactar el informe.) |
| 6 | redactor | Informe 'Impacto del incidente de pagos de octubre en la opinión de los clientes' con 5 fuentes y 5 métricas citadas |
| 7 | validador | Informe aprobado. |
| 8 | supervisor | -> FINALIZAR: El informe ya fue redactado y aprobado por el validador, por lo que el flujo ha concluido exitosamente. (Todo se cumple según la rúbrica, ya que el informe cuenta con la validación aprobada y no hay más tareas pendientes.) |

## El informe final (validado antes de terminar)

El validador determinista revisa que cada fuente citada exista en lo investigado y que cada métrica exista en el estado. Recién ahí el supervisor puede decidir FINALIZAR.

```json
{
  "titulo": "Impacto del incidente de pagos de octubre en la opinión de los clientes",
  "resumen": "El incidente de pagos del 14 de octubre afectó negativamente la opinión de los clientes, provocando una caída drástica en las calificaciones y un aumento en las reseñas negativas. Las métricas comparativas muestran que la calificación promedio disminuyó significativamente y el porcentaje de reseñas con sentimiento negativo se incrementó.",
  "hallazgos": [
    "El martes 14/10/2026, una caída del proveedor externo de pagos generó un pico del 38% en la tasa de errores 5xx.",
    "312 clientes fueron cobrados dos veces debido a la falta de claves de idempotencia y a que el botón Pagar seguía habilitado.",
    "La calificación promedio pasó de 4.25 antes del incidente a 2.00 después del mismo.",
    "El porcentaje de reseñas con sentimiento negativo pasó del 0.0% antes a 71.43% después del incidente."
  ],
  "fuentes": [
    "postmortem_pagos_2026-10.md#resumen-del-incidente",
    "postmortem_pagos_2026-10.md#causa-raiz",
    "postmortem_pagos_2026-10.md#impacto-en-clientes",
    "resenas 2026-10-07/2026-10-13",
    "resenas 2026-10-15/2026-10-21"
  ]
}
```
