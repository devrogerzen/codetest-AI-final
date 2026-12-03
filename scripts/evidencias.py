"""Genera las evidencias de docs/evidencias/ contra el sistema levantado: una por criterio de la rúbrica.

  01_api_y_validacion.md     contratos Pydantic de la API: 200, 202, 404 y 422 con el detalle de cada error
  02_asincronia.md           pedidos en paralelo: la API responde en milisegundos y los workers procesan a la vez
  03_rag_recuperacion.md     qué recupera el buscador: similitud coseno, puntaje BM25 y orden final con RRF
  04_supervisor.md           cómo el supervisor reparte un pedido: recorrido del grafo y motivo de cada delegación
  05_memoria_y_reinicio.md   una conversación de dos turnos con la API y el worker reiniciados en el medio

Uso (con el sistema levantado con ./run.sh y una key en el .env):
    python scripts/evidencias.py
    python scripts/evidencias.py --sin-reinicio     # el paso 5 no reinicia los contenedores

Cada pedido queda además como traza en Phoenix (http://127.0.0.1:6006).
"""
import argparse
import asyncio
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
# El script corre fuera de Docker: Chroma se ve en el puerto que publica docker-compose
os.environ.setdefault("CHROMA_HOST", "127.0.0.1")
os.environ.setdefault("CHROMA_PORT", "8001")

from app.config import env, nombre_coleccion  # noqa: E402
from app.rag.buscador import BuscadorHibrido  # noqa: E402
from app.texto import tokenizar  # noqa: E402

SALIDA = RAIZ / "docs" / "evidencias"
TERMINALES = {"DONE", "FAILED"}

ANALISIS = [
    "¿Cómo impactó el incidente de pagos de octubre en la opinión de los clientes? Quiero saber qué pasó y "
    "cuánto cambiaron las reseñas.",
    "¿Qué riesgos de seguridad tiene documentados Colibrí y qué recomienda la documentación para cada uno?",
    "¿Cómo se despliega una versión nueva de Colibrí y qué hay que revisar antes de pasarla a producción?",
]
PREGUNTAS = [
    "¿Qué flag hay que activar si falla el proveedor de pagos?",
    "¿Con qué comando se pasa Redis a la réplica?",
    "¿Qué hay que hacer si se filtra una contraseña en el repositorio?",
]
CONSULTAS_RAG = [
    ("¿Qué flag hay que activar si falla el proveedor de pagos?", None),
    ("Subí sin querer una contraseña a GitHub, ¿qué hago?", None),
    ("¿Qué hay que revisar antes de un despliegue?", "devops"),
]
CONVERSACION = [
    "¿Qué pasó en el incidente de pagos de octubre y a cuántos clientes afectó?",
    "¿Y cómo cambiaron las reseñas de los clientes en esa misma semana?",
]


def bloque(contenido: object, lenguaje: str = "json", maximo: int = 2500) -> str:
    texto = contenido if isinstance(contenido, str) else json.dumps(contenido, ensure_ascii=False, indent=2)
    if len(texto) > maximo:
        texto = texto[:maximo] + "\n... (recortado)"
    return f"```{lenguaje}\n{texto}\n```"


def curl(metodo: str, ruta: str, cuerpo: dict | None = None) -> str:
    datos = f" \\\n  -H 'Content-Type: application/json' \\\n  -d '{json.dumps(cuerpo, ensure_ascii=False)}'" if cuerpo else ""
    return bloque(f"curl -s -X {metodo} http://127.0.0.1:8000{ruta}{datos}", "bash")


def encabezado(titulo: str, criterio: str, salud: dict) -> str:
    return (f"# {titulo}\n\n**Criterio de la rúbrica:** {criterio}\n\n"
            f"Generado con `python scripts/evidencias.py` el {datetime.now():%d/%m/%Y %H:%M}, contra el sistema "
            f"levantado con `./run.sh`. Modelos: `{env('GOOGLE_MODEL', '-')}` (agentes) y "
            f"`{env('SUPERVISOR_MODEL', '-')}` (supervisor); embeddings `{env('EMBEDDINGS_MODEL', '-')}`; "
            f"colección `{salud['base_vectorial']['coleccion']}` con {salud['base_vectorial']['fragmentos']} fragmentos.\n\n")


async def llamar(cliente: httpx.AsyncClient, metodo: str, ruta: str, cuerpo: dict | None = None) -> tuple[int, float, object]:
    inicio = time.perf_counter()
    r = await cliente.request(metodo, ruta, json=cuerpo)
    return r.status_code, round((time.perf_counter() - inicio) * 1000, 1), r.json()


async def esperar(cliente: httpx.AsyncClient, job_id: str, limite_s: float = 600) -> dict:
    fin = time.perf_counter() + limite_s
    while time.perf_counter() < fin:
        estado = (await cliente.get(f"/tasks/{job_id}")).json()
        if estado["estado"] in TERMINALES or estado["estado"] == "WAITING_APPROVAL":
            return estado
        await asyncio.sleep(2)
    raise TimeoutError(f"El job {job_id} no terminó en {limite_s:.0f} s")


async def esperar_api(cliente: httpx.AsyncClient, limite_s: float = 180) -> dict:
    fin = time.perf_counter() + limite_s
    while time.perf_counter() < fin:
        try:
            r = await cliente.get("/health")
            if r.status_code == 200:
                return r.json()
        except httpx.HTTPError:
            pass
        await asyncio.sleep(2)
    raise TimeoutError("La API no respondió")


# --- 01: contratos de la API ---
async def api_y_validacion(cliente: httpx.AsyncClient, salud: dict) -> str:
    casos = [
        ("Salud del sistema", "GET", "/health", None),
        ("Pregunta válida a la base de conocimiento", "POST", "/ask", {"pregunta": PREGUNTAS[0]}),
        ("Pregunta demasiado corta y k fuera de rango", "POST", "/ask", {"pregunta": "hola", "k": 20}),
        ("Categoría que no existe", "POST", "/ask", {"pregunta": PREGUNTAS[0], "categoria": "marketing"}),
        ("Tarea con un pedido vacío", "POST", "/tasks", {"pedido": "corto"}),
        ("Tarea con un id de conversación inválido", "POST", "/tasks",
         {"pedido": "Resumí el incidente de pagos de octubre.", "conversacion_id": "con espacios!"}),
        ("Job que no existe", "GET", "/tasks/no-existe", None),
    ]
    md = encabezado("API y validación con Pydantic", "Robustez Técnica: Asincronía y Validación (25%)", salud)
    md += ("Cada endpoint tiene un modelo Pydantic de entrada y de salida. Un cuerpo inválido no llega al código: "
           "FastAPI responde **422** con el campo y el motivo. La documentación interactiva está en "
           "http://127.0.0.1:8000/docs ([captura](08_swagger_ask_200.png)).\n\n"
           "Cada caso muestra el `curl` equivalente (el script usa `httpx`). En Windows con Git Bash, `curl -d` puede "
           "romper los acentos del cuerpo y la API responde `There was an error parsing the body`: en ese caso conviene "
           "probar desde http://127.0.0.1:8000/docs o mandar el JSON por stdin "
           "(`printf '%s' '{...}' | curl ... --data-binary @-`).\n\n")
    for titulo, metodo, ruta, cuerpo in casos:
        codigo, ms, respuesta = await llamar(cliente, metodo, ruta, cuerpo)
        md += f"## {titulo} → HTTP {codigo}\n\n{curl(metodo, ruta, cuerpo)}\n\nRespuesta en {ms:.0f} ms:\n\n{bloque(respuesta)}\n\n"
    return md


# --- 02 y 04: pedidos en paralelo y el supervisor por dentro ---
async def asincronia(cliente: httpx.AsyncClient, salud: dict) -> tuple[str, dict]:
    md = encabezado("Asincronía: pedidos en paralelo", "Robustez Técnica: Asincronía y Validación (25%)", salud)

    inicio = time.perf_counter()
    respuestas = await asyncio.gather(*(llamar(cliente, "POST", "/ask", {"pregunta": p}) for p in PREGUNTAS))
    total = time.perf_counter() - inicio
    md += ("## Tres preguntas a `/ask` al mismo tiempo\n\nEl cliente las manda juntas con `asyncio.gather`. Si la API "
           "las atendiera una detrás de otra, el total sería la suma; como todo es `async`, se superponen.\n\n"
           "| Pregunta | HTTP | Tiempo |\n|---|---|---|\n")
    for pregunta, (codigo, ms, _) in zip(PREGUNTAS, respuestas):
        md += f"| {pregunta} | {codigo} | {ms / 1000:.1f} s |\n"
    suma = sum(ms for _, ms, _ in respuestas) / 1000
    md += f"\n**Total: {total:.1f} s** (la suma de los tres sería {suma:.1f} s).\n\n"

    inicio = time.perf_counter()
    encolados = await asyncio.gather(*(llamar(cliente, "POST", "/tasks", {"pedido": p}) for p in ANALISIS))
    jobs = await asyncio.gather(*(esperar(cliente, cuerpo["job_id"]) for _, _, cuerpo in encolados))
    total = time.perf_counter() - inicio
    md += ("## Tres tareas a `/tasks` al mismo tiempo\n\n`POST /tasks` guarda el job en Redis, lo encola y responde "
           "**202** enseguida. Tres workers (corrutinas que hacen `BLPOP` sobre la cola) toman un job cada uno y corren "
           "el grafo en paralelo.\n\n| Pedido | POST | Worker | Corrió (hora UTC del contenedor) | Duración | Estado |\n|---|---|---|---|---|---|\n")
    for pedido, (codigo, ms, _), job in zip(ANALISIS, encolados, jobs):
        fin = datetime.fromisoformat(job["actualizado"])
        comienzo = fin - timedelta(seconds=job.get("duracion_s") or 0)
        md += (f"| {pedido[:60]}... | {codigo} en {ms:.0f} ms | {job.get('worker')} | "
               f"{comienzo:%H:%M:%S} a {fin:%H:%M:%S} | {job.get('duracion_s', 0):.1f} s | {job['estado']} |\n")
    suma = sum(job.get("duracion_s") or 0 for job in jobs)
    md += (f"\n**Total: {total:.1f} s** para los tres (la suma de las duraciones es {suma:.1f} s): los horarios se "
           "superponen porque cada worker atiende su job sin bloquear a los otros.\n\n"
           "Lo síncrono (Chroma y BM25) corre fuera del event loop: `asyncio.to_thread` en `app/worker.py` y "
           "`app/agents/research_agent.py`, y el executor de LangChain en las búsquedas. Las llamadas HTTP usan "
           "`httpx` y los SDK asíncronos, nunca `requests`.\n")
    return md, jobs[0]


def supervisor(job: dict, salud: dict) -> str:
    resultado = job.get("resultado") or {}
    informe = resultado.get("informe") or {}
    md = encabezado("El supervisor reparte el trabajo", "Arquitectura y Coherencia del Sistema (30%)", salud)
    md += (f"**Pedido:** {job['pedido']}\n\n**Estado:** {job['estado']} en {job.get('duracion_s', 0):.1f} s · "
           f"validado: {resultado.get('validado')}\n\n"
           "## Recorrido del grafo\n\nCada nodo por el que pasó el pedido, en orden (sale de `stream_mode=\"updates\"` "
           "de LangGraph y se guarda en el job):\n\n" + bloque(" → ".join(job.get("recorrido", [])), "text") + "\n\n"
           "## Qué decidió el supervisor en cada paso, y por qué\n\nEl supervisor devuelve una `DecisionSupervisor` "
           "(Pydantic: siguiente, instrucción y motivo). Cada especialista deja su aporte en el estado compartido:\n\n"
           "| Paso | Agente | Aporte |\n|---|---|---|\n")
    for aporte in resultado.get("aportes", []):
        md += f"| {aporte['paso']} | {aporte['agente']} | {aporte['resumen'].replace('|', '/').replace(chr(10), ' ')} |\n"
    md += ("\n## El informe final (validado antes de terminar)\n\nEl validador determinista revisa que cada fuente "
           "citada exista en lo investigado y que cada métrica exista en el estado. Recién ahí el supervisor puede "
           "decidir FINALIZAR.\n\n" + bloque({k: informe.get(k) for k in ("titulo", "resumen", "hallazgos", "fuentes")}) + "\n")
    return md


# --- 03: el RAG por dentro ---
async def rag(salud: dict) -> str:
    buscador = await asyncio.to_thread(BuscadorHibrido.desde_config)
    md = encabezado("Qué recupera el RAG, con sus puntajes", "Arquitectura y Coherencia del Sistema (30%)", salud)
    md += (f"Búsqueda híbrida sobre la colección `{nombre_coleccion()}` de ChromaDB: los vectores (similitud coseno) y "
           "BM25 (palabras exactas) traen candidatos por separado y `EnsembleRetriever` los fusiona con Reciprocal Rank "
           "Fusion. Cada fragmento lleva sus metadatos (`chunk_id`, título, sección y categoría).\n\n")
    for consulta, categoria in CONSULTAS_RAG:
        filtro = {"filter": {"categoria": {"$eq": categoria}}} if categoria else {}
        vectores = await asyncio.to_thread(buscador.almacen.similarity_search_with_score, consulta, 5, **filtro)
        bm25 = buscador._retriever_bm25(categoria)
        puntajes = bm25.vectorizer.get_scores(tokenizar(consulta))
        ranking_bm25 = [par for par in sorted(zip(bm25.docs, puntajes), key=lambda par: -par[1]) if par[1] > 0][:5]
        finales = await buscador.buscar(consulta, categoria=categoria)
        md += f"## «{consulta}»" + (f" · filtro `categoria = {categoria}`" if categoria else "") + "\n\n"
        md += "**Vectores** (similitud coseno = 1 − distancia):\n\n| # | chunk_id | Categoría | Similitud |\n|---|---|---|---|\n"
        for i, (doc, distancia) in enumerate(vectores, 1):
            md += f"| {i} | `{doc.metadata['chunk_id']}` | {doc.metadata['categoria']} | {1 - distancia:.3f} |\n"
        md += f"\n**BM25** (puntaje de palabras exactas; tokens de la consulta: `{' '.join(tokenizar(consulta))}`):\n\n"
        if not ranking_bm25:
            md += ("Ningún fragmento comparte palabras con la consulta: BM25 no aporta candidatos (`BM25SinCeros`) y el "
                   "orden final lo deciden los vectores. Es el caso de una paráfrasis.\n")
        else:
            md += "| # | chunk_id | Categoría | Puntaje |\n|---|---|---|---|\n"
        for i, (doc, puntaje) in enumerate(ranking_bm25, 1):
            md += f"| {i} | `{doc.metadata['chunk_id']}` | {doc.metadata['categoria']} | {puntaje:.2f} |\n"
        md += "\n**Resultado final (RRF, top-4)**, lo que va al prompt:\n\n| # | chunk_id | Título > Sección |\n|---|---|---|\n"
        for i, doc in enumerate(finales, 1):
            md += f"| {i} | `{doc.metadata['chunk_id']}` | {doc.metadata['titulo']} > {doc.metadata['seccion']} |\n"
        md += "\n"
    return md


# --- 05: memoria entre turnos y después de un reinicio ---
async def memoria(cliente: httpx.AsyncClient, salud: dict, reiniciar: bool) -> str:
    conversacion = f"evidencia-{datetime.now():%Y%m%d-%H%M%S}"
    md = encabezado("Memoria de la conversación y reinicio", "Persistencia y Observabilidad (20%)", salud)
    md += (f"Conversación `{conversacion}`. El `thread_id` del checkpointer (`AsyncRedisSaver`) es el id de la "
           "conversación, así que todos sus pedidos comparten el estado guardado en Redis.\n\n")
    _, _, encolado = await llamar(cliente, "POST", "/tasks", {"pedido": CONVERSACION[0], "conversacion_id": conversacion})
    turno1 = await esperar(cliente, encolado["job_id"])
    md += (f"## Turno 1\n\n{curl('POST', '/tasks', {'pedido': CONVERSACION[0], 'conversacion_id': conversacion})}\n\n"
           f"Terminó en {turno1['estado']}. Resumen del informe:\n\n"
           f"> {((turno1.get('resultado') or {}).get('informe') or {}).get('resumen')}\n\n")
    if reiniciar:
        inicio = time.perf_counter()
        await asyncio.to_thread(subprocess.run, ["docker", "compose", "restart", "api", "worker"], cwd=RAIZ,
                                check=True, capture_output=True)
        await esperar_api(cliente)
        md += (f"## Reinicio\n\n{bloque('docker compose restart api worker', 'bash')}\n\nLa API volvió a responder en "
               f"{time.perf_counter() - inicio:.0f} s. Los procesos nuevos no tienen nada en memoria: todo lo que "
               "sigue sale de Redis.\n\n")
    _, _, encolado = await llamar(cliente, "POST", "/tasks", {"pedido": CONVERSACION[1], "conversacion_id": conversacion})
    turno2 = await esperar(cliente, encolado["job_id"])
    informe2 = (turno2.get("resultado") or {}).get("informe") or {}
    md += (f"## Turno 2: «{CONVERSACION[1]}»\n\nEl pedido no dice de qué semana habla: solo se entiende con el turno "
           f"anterior. Terminó en {turno2['estado']}. El informe:\n\n"
           + bloque({k: informe2.get(k) for k in ("titulo", "resumen", "fuentes")}) + "\n\n")
    codigo, _, conversacion_guardada = await llamar(cliente, "GET", f"/conversations/{conversacion}")
    md += (f"## Lo que guardó el checkpointer\n\n{curl('GET', f'/conversations/{conversacion}')}\n\nHTTP {codigo}: "
           "los dos turnos, cada uno con su referencia (`conversacion#turno-N`), que es lo que el supervisor y el "
           "redactor ven en el turno siguiente:\n\n" + bloque(conversacion_guardada, maximo=4000) + "\n")
    return md


async def main(url: str, reiniciar: bool) -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    async with httpx.AsyncClient(base_url=url, timeout=180) as cliente:
        salud = await esperar_api(cliente, 30)
        print("01_api_y_validacion.md...", flush=True)
        (SALIDA / "01_api_y_validacion.md").write_text(await api_y_validacion(cliente, salud), encoding="utf-8")
        print("03_rag_recuperacion.md...", flush=True)
        (SALIDA / "03_rag_recuperacion.md").write_text(await rag(salud), encoding="utf-8")
        print("02_asincronia.md y 04_supervisor.md...", flush=True)
        md, job = await asincronia(cliente, salud)
        (SALIDA / "02_asincronia.md").write_text(md, encoding="utf-8")
        (SALIDA / "04_supervisor.md").write_text(supervisor(job, salud), encoding="utf-8")
        print("05_memoria_y_reinicio.md...", flush=True)
        (SALIDA / "05_memoria_y_reinicio.md").write_text(await memoria(cliente, salud, reiniciar), encoding="utf-8")
    print(f"Listo: {SALIDA}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--sin-reinicio", action="store_true", help="no reinicia la API ni el worker en el paso 5")
    args = parser.parse_args()
    asyncio.run(main(args.url, not args.sin_reinicio))
