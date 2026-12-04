"""S8: optimización con índice compuesto, documentada con explain('executionStats').

Consulta: historial de reproducción de un usuario, del más reciente al más antiguo.
    db.playback_sessions.find({ user_id: "usr_001" }).sort({ started_at: -1 })

Índice compuesto: { user_id: 1, started_at: -1 }
  - user_id primero: es el filtro de igualdad, así que salta directo a las sesiones del usuario.
  - started_at después: el índice ya las guarda ordenadas y la etapa SORT en memoria desaparece.
  (Regla ESR: Equality, Sort, Range)

El script:
  1. Borra el índice si existe (para que siempre se pueda repetir la demo)
  2. explain SIN índice  → COLLSCAN
  3. Crea el índice compuesto
  4. explain CON índice  → IXSCAN
  5. Guarda ambos explain completos en docs/capturas/ como evidencia

Requisito: haber corrido antes  python mongo/cargar_datos.py
Uso:       python mongo/indices.py
"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import ASCENDING, DESCENDING, MongoClient

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_EVIDENCIA = RAIZ / "docs" / "capturas"

COLECCION = "playback_sessions"
FILTRO = {"user_id": "usr_001"}
ORDEN = {"started_at": -1}
NOMBRE_INDICE = "idx_user_started"
CAMPOS_INDICE = [("user_id", ASCENDING), ("started_at", DESCENDING)]


def titulo(texto):
    print("\n" + "=" * 70)
    print(texto)
    print("=" * 70)


def ejecutar_explain(db):
    """Equivale a db.playback_sessions.find(FILTRO).sort(ORDEN).explain('executionStats')."""
    return db.command(
        "explain",
        {"find": COLECCION, "filter": FILTRO, "sort": ORDEN},
        verbosity="executionStats",
    )


def etapas_del_plan(explain):
    """Recorre el plan ganador y devuelve las etapas, de la de arriba a la de abajo (p. ej. SORT → COLLSCAN)."""
    plan = explain["queryPlanner"]["winningPlan"]
    plan = plan.get("queryPlan", plan)  # MongoDB 7 puede envolver el plan en 'queryPlan'
    etapas = []
    while plan:
        etapa = plan.get("stage", "?")
        if etapa == "IXSCAN":
            etapa += f" {plan.get('indexName', '')}"
        etapas.append(etapa)
        if "inputStage" in plan:
            plan = plan["inputStage"]
        elif plan.get("inputStages"):
            plan = plan["inputStages"][0]
        else:
            plan = None
    return etapas


def resumen(explain):
    stats = explain["executionStats"]
    return {
        "etapas": " → ".join(etapas_del_plan(explain)),
        "nReturned": stats["nReturned"],
        "totalDocsExamined": stats["totalDocsExamined"],
        "totalKeysExamined": stats["totalKeysExamined"],
        "executionTimeMillis": stats["executionTimeMillis"],
    }


def imprimir_resumen(r):
    print(f"  Plan ganador:         {r['etapas']}")
    print(f"  Documentos devueltos: {r['nReturned']}")
    print(f"  Documentos revisados: {r['totalDocsExamined']}")
    print(f"  Claves de índice:     {r['totalKeysExamined']}")
    print(f"  Tiempo (ms):          {r['executionTimeMillis']}")


def guardar(explain, nombre):
    CARPETA_EVIDENCIA.mkdir(parents=True, exist_ok=True)
    ruta = CARPETA_EVIDENCIA / nombre
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(explain, f, indent=2, ensure_ascii=False, default=str)
    return ruta.relative_to(RAIZ)


def main():
    load_dotenv(RAIZ / ".env")
    cliente = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
    db = cliente[os.getenv("MONGO_DB", "cineverse_db")]
    coleccion = db[COLECCION]

    print(f"Consulta: db.{COLECCION}.find({FILTRO}).sort({ORDEN})")
    print(f"Documentos en la colección: {coleccion.count_documents({})}")

    # 1) Estado limpio
    if NOMBRE_INDICE in coleccion.index_information():
        coleccion.drop_index(NOMBRE_INDICE)

    # 2) Sin índice
    titulo("ANTES: sin índice")
    antes = ejecutar_explain(db)
    r_antes = resumen(antes)
    imprimir_resumen(r_antes)
    print(f"  Explain completo:     {guardar(antes, 'explain_antes.json')}")

    # 3) Crear índice compuesto
    titulo("Creando índice compuesto")
    print(f"  db.{COLECCION}.createIndex({{ user_id: 1, started_at: -1 }}, {{ name: '{NOMBRE_INDICE}' }})")
    coleccion.create_index(CAMPOS_INDICE, name=NOMBRE_INDICE)

    # 4) Con índice
    titulo("DESPUÉS: con índice compuesto")
    despues = ejecutar_explain(db)
    r_despues = resumen(despues)
    imprimir_resumen(r_despues)
    print(f"  Explain completo:     {guardar(despues, 'explain_despues.json')}")

    # 5) Comparación
    titulo("COMPARACIÓN")
    print(f"  {'':<22}{'Sin índice':<24}{'Con índice'}")
    print(f"  {'Plan':<22}{r_antes['etapas']:<24}{r_despues['etapas']}")
    print(f"  {'Docs revisados':<22}{r_antes['totalDocsExamined']:<24}{r_despues['totalDocsExamined']}")
    print(f"  {'Docs devueltos':<22}{r_antes['nReturned']:<24}{r_despues['nReturned']}")
    eficiencia_antes = r_antes["nReturned"] / max(r_antes["totalDocsExamined"], 1)
    eficiencia_despues = r_despues["nReturned"] / max(r_despues["totalDocsExamined"], 1)
    print(f"  {'Eficiencia':<22}{eficiencia_antes:<24.0%}{eficiencia_despues:.0%}")
    print("\n  Sin índice MongoDB revisa TODA la colección y ordena en memoria (SORT).")
    print("  Con el índice va directo a las sesiones del usuario, que ya están ordenadas por fecha.")


if __name__ == "__main__":
    main()
