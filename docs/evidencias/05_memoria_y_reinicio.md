# Memoria de la conversación y reinicio

**Criterio de la rúbrica:** Persistencia y Observabilidad (20%)

Generado con `python scripts/evidencias.py` el 03/12/2026 14:29, contra el sistema levantado con `./run.sh`. Modelos: `gemini-3.5-flash-lite` (agentes) y `gemini-3.5-flash-lite` (supervisor); embeddings `gemini-embedding-001`; colección `colibri-conocimiento` con 35 fragmentos.

Conversación `evidencia-20261203-142908`. El `thread_id` del checkpointer (`AsyncRedisSaver`) es el id de la conversación, así que todos sus pedidos comparten el estado guardado en Redis.

## Turno 1

```bash
curl -s -X POST http://127.0.0.1:8000/tasks \
  -H 'Content-Type: application/json' \
  -d '{"pedido": "¿Qué pasó en el incidente de pagos de octubre y a cuántos clientes afectó?", "conversacion_id": "evidencia-20261203-142908"}'
```

Terminó en DONE. Resumen del informe:

> El proveedor externo de pagos sufrió una caída con timeouts y errores 5xx, lo que afectó a 312 clientes que sufrieron cobros dobles y dejó 1.240 pedidos en estado procesando. El incidente duró 3 horas y 15 minutos el 14/10/2026.

## Reinicio

```bash
docker compose restart api worker
```

La API volvió a responder en 6 s. Los procesos nuevos no tienen nada en memoria: todo lo que sigue sale de Redis.

## Turno 2: «¿Y cómo cambiaron las reseñas de los clientes en esa misma semana?»

El pedido no dice de qué semana habla: solo se entiende con el turno anterior. Terminó en DONE. El informe:

```json
{
  "titulo": "Impacto del incidente de pagos en las reseñas de los clientes",
  "resumen": "Tras el incidente de pagos del 14/10/2026, las reseñas de los clientes desmejoraron notablemente en la semana posterior al evento. La calificación promedio cayó de 4.25 a 1.89 y el porcentaje de reseñas con sentimiento negativo aumentó al 77.78%.",
  "fuentes": [
    "resenas 2026-10-07/2026-10-13",
    "resenas 2026-10-14/2026-10-21"
  ]
}
```

## Lo que guardó el checkpointer

```bash
curl -s -X GET http://127.0.0.1:8000/conversations/evidencia-20261203-142908
```

HTTP 200: los dos turnos, cada uno con su referencia (`conversacion#turno-N`), que es lo que el supervisor y el redactor ven en el turno siguiente:

```json
{
  "conversacion_id": "evidencia-20261203-142908",
  "jobs": [
    "f84b3c42-958d-4568-aad6-8ca21366d996",
    "0bc71a92-4e7d-4db4-afc2-a12e3831ff6b"
  ],
  "turnos": [
    {
      "referencia": "conversacion#turno-1",
      "pedido": "¿Qué pasó en el incidente de pagos de octubre y a cuántos clientes afectó?",
      "titulo": "Incidente de pagos de octubre",
      "resumen": "El proveedor externo de pagos sufrió una caída con timeouts y errores 5xx, lo que afectó a 312 clientes que sufrieron cobros dobles y dejó 1.240 pedidos en estado procesando. El incidente duró 3 horas y 15 minutos el 14/10/2026.",
      "accion": null
    },
    {
      "referencia": "conversacion#turno-2",
      "pedido": "¿Y cómo cambiaron las reseñas de los clientes en esa misma semana?",
      "titulo": "Impacto del incidente de pagos en las reseñas de los clientes",
      "resumen": "Tras el incidente de pagos del 14/10/2026, las reseñas de los clientes desmejoraron notablemente en la semana posterior al evento. La calificación promedio cayó de 4.25 a 1.89 y el porcentaje de reseñas con sentimiento negativo aumentó al 77.78%.",
      "accion": null
    }
  ]
}
```
