"""Módulo 5: script end-to-end de CineVerse Cloud.

Flujo:
  1. XML     → lee el estreno mov_012 (Horizonte Cuántico) del feed de sindicación
  2. MongoDB → lo inserta en media_catalog (upsert) junto con una sesión de reproducción
  3. Neo4j   → crea su nodo :Movie, lo conecta con su director, sus géneros y su reparto,
               y registra que usr_002 (a quien sigue usr_001) la vio y la calificó con 5
  4. Consola → ejecuta la recomendación social de usr_001 antes y después

Resultado esperado: Horizonte Cuántico aparece en la recomendación de usr_001.

Uso (desde la raíz del repo):
  python integracion/pipeline.py           ejecuta el flujo completo
  python integracion/pipeline.py --reset   quita mov_012 de MongoDB y Neo4j para repetir la demo

Requisitos previos:
  - python mongo/cargar_datos.py            (base de MongoDB)
  - neo4j/01_restricciones.cypher y 02_carga.cypher ejecutados (grafo de Brian)
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase
from pymongo import MongoClient

RAIZ = Path(__file__).resolve().parent.parent
FEED_XML = RAIZ / "xml" / "syndication_feed.xml"
XQUERY = RAIZ / "xml" / "transformacion.xq"
DATASET = RAIZ / "data" / "dataset_maestro.json"

PELICULA_ID = "mov_012"      # estreno que solo existe en el XML
USUARIO_DEMO = "usr_001"     # usuario al que se le recomienda
AMIGO = "usr_002"            # usuario al que sigue usr_001; ve y califica el estreno
CALIFICACION_AMIGO = 5
SESION_ID = "ses_demo_012"

# Debe ser la misma lógica que la consulta B19 de neo4j/03_consultas.cypher
CYPHER_RECOMENDACION = """
MATCH (yo:User {id: $usuario})-[:FOLLOWS]->(amigo:User)-[r:RATED]->(m:Movie)
WHERE r.score >= 4
  AND NOT EXISTS { (yo)-[:WATCHED]->(m) }
RETURN m.id                    AS id,
       m.title                 AS titulo,
       count(DISTINCT amigo)   AS amigos,
       round(avg(r.score), 2)  AS promedio,
       collect(amigo.name)     AS recomendada_por
ORDER BY amigos DESC, promedio DESC, titulo
"""


# ---------------------------------------------------------------------------
# Utilidades de consola
# ---------------------------------------------------------------------------
def paso(numero, texto):
    print(f"\n[{numero}] {texto}")
    print("-" * 70)


def ok(texto):
    print(f"  ✔ {texto}")


# ---------------------------------------------------------------------------
# PASO 1: XML
# ---------------------------------------------------------------------------
def leer_pelicula_xml(pelicula_id):
    """Aplica la XQuery de Brian (xml/transformacion.xq) al feed y devuelve la película.

    La XQuery ya produce documentos con el formato del contrato de media_catalog,
    así que el resultado se puede insertar directo en MongoDB.
    """
    if not (FEED_XML.exists() and XQUERY.exists()):
        return leer_pelicula_temporal(pelicula_id)

    from saxonche import PySaxonProcessor

    with PySaxonProcessor(license=False) as proc:
        xq = proc.new_xquery_processor()
        xq.set_context(file_name=str(FEED_XML))
        xq.set_query_file(str(XQUERY))
        salida = xq.run_query_to_string()

    peliculas = json.loads(salida)
    if isinstance(peliculas, dict):  # por si la XQuery devuelve un solo objeto
        peliculas = [peliculas]
    for p in peliculas:
        if p.get("_id") == pelicula_id:
            ok(f"Leída de {FEED_XML.relative_to(RAIZ)} vía {XQUERY.relative_to(RAIZ)}")
            return p
    sys.exit(f"  ✘ {pelicula_id} no está en la salida de la XQuery. Revisa el XML y el filtro (> 7.5).")


def leer_pelicula_temporal(pelicula_id):
    """TEMPORAL: mientras Brian termina el Módulo 1, arma la película desde el dataset maestro
    con el mismo formato que producirá la XQuery. Se deja de usar en cuanto existan
    xml/syndication_feed.xml y xml/transformacion.xq.
    """
    print("  ⚠ Aún no existen el XML y la XQuery: usando el dataset maestro (modo temporal)")
    with open(DATASET, encoding="utf-8") as f:
        ds = json.load(f)
    personas = {p["id"]: p for p in ds["personas"]}
    distribuidoras = {d["id"]: d for d in ds["distribuidoras"]}
    m = next(p for p in ds["peliculas"] if p["id"] == pelicula_id)
    director = personas[m["director"]]
    return {
        "_id": m["id"],
        "title": m["titulo"],
        "year": m["anio"],
        "genres": m["generos"],
        "critic_rating": m["calificacion_critica"],
        "duration_min": m["duracion_min"],
        "distributor": {"id": m["distribuidora"], "name": distribuidoras[m["distribuidora"]]["nombre"]},
        "director": {"person_id": director["id"], "name": director["nombre"], "award": director["premio"]},
        "cast": [{"person_id": pid, "name": personas[pid]["nombre"], "character": c} for pid, c in m["reparto"]],
        "tech_specs": {
            "resolution": m["resolucion"],
            "audio_tracks": [
                {"language": l, "codec": "Dolby Atmos" if l in m["audio_atmos"] else "Dolby Digital 5.1"}
                for l in m["audio"]
            ],
        },
    }


# ---------------------------------------------------------------------------
# PASO 2: MongoDB
# ---------------------------------------------------------------------------
def insertar_en_mongo(db, pelicula):
    resultado = db.media_catalog.replace_one({"_id": pelicula["_id"]}, pelicula, upsert=True)
    accion = "insertada" if resultado.upserted_id else "actualizada (ya existía)"
    ok(f"media_catalog: {pelicula['_id']} {accion}")

    pais = db.users.find_one({"_id": AMIGO}, {"country": 1})["country"]
    sesion = {
        "_id": SESION_ID,
        "user_id": AMIGO,
        "movie_id": pelicula["_id"],
        "country": pais,
        "device": "smart_tv",
        "started_at": datetime(2026, 12, 1, 21, 0),
        "minutes_watched": pelicula["duration_min"],
        "completed": True,
    }
    db.playback_sessions.replace_one({"_id": SESION_ID}, sesion, upsert=True)
    ok(f"playback_sessions: {AMIGO} vio la película completa ({pelicula['duration_min']} min)")


# ---------------------------------------------------------------------------
# PASO 3: Neo4j
# ---------------------------------------------------------------------------
def _crear_grafo(tx, p, amigo, calificacion):
    tx.run(
        """
        MERGE (m:Movie {id: $id})
          SET m.title = $title, m.year = $year, m.critic_rating = $rating
        MERGE (d:Person {id: $dir_id})
          ON CREATE SET d.name = $dir_name, d.award = $dir_award
        MERGE (d)-[:DIRECTED]->(m)
        WITH m
        UNWIND $genres AS genero
          MERGE (g:Genre {name: genero})
          MERGE (m)-[:IN_GENRE]->(g)
        """,
        id=p["_id"], title=p["title"], year=p["year"], rating=p["critic_rating"],
        dir_id=p["director"]["person_id"], dir_name=p["director"]["name"],
        dir_award=p["director"]["award"], genres=p["genres"],
    )
    tx.run(
        """
        MATCH (m:Movie {id: $id})
        UNWIND $cast AS actor
          MERGE (a:Person {id: actor.person_id})
            ON CREATE SET a.name = actor.name
          MERGE (a)-[r:ACTED_IN]->(m)
            SET r.character = actor.character
        """,
        id=p["_id"], cast=p.get("cast", []),
    )
    tx.run(
        """
        MATCH (u:User {id: $amigo}), (m:Movie {id: $id})
        MERGE (u)-[w:WATCHED]->(m) SET w.date = date('2026-12-01')
        MERGE (u)-[r:RATED]->(m)   SET r.score = $calificacion
        """,
        amigo=amigo, id=p["_id"], calificacion=calificacion,
    )


def crear_en_neo4j(driver, pelicula):
    with driver.session() as s:
        s.execute_write(_crear_grafo, pelicula, AMIGO, CALIFICACION_AMIGO)
    ok(f"(:Movie {{id: '{pelicula['_id']}'}}) con DIRECTED, IN_GENRE y ACTED_IN")
    ok(f"({AMIGO})-[:WATCHED]->(m) y ({AMIGO})-[:RATED {{score: {CALIFICACION_AMIGO}}}]->(m)")


def grafo_cargado(driver):
    with driver.session() as s:
        return s.run(
            "MATCH (:User {id: $u})-[:FOLLOWS]->(:User {id: $a}) RETURN count(*) AS n",
            u=USUARIO_DEMO, a=AMIGO,
        ).single()["n"] > 0


# ---------------------------------------------------------------------------
# PASO 4: Recomendación
# ---------------------------------------------------------------------------
def recomendar(driver, usuario):
    with driver.session() as s:
        return s.run(CYPHER_RECOMENDACION, usuario=usuario).data()


def imprimir_recomendacion(filas, resaltar=None):
    if not filas:
        print("  (sin recomendaciones)")
        return
    print(f"  {'Película':<24}{'Amigos':>7}{'Promedio':>10}   Recomendada por")
    for f in filas:
        marca = "   ★ NUEVA" if f["id"] == resaltar else ""
        print(f"  {f['titulo']:<24}{f['amigos']:>7}{f['promedio']:>10}   {', '.join(f['recomendada_por'])}{marca}")


# ---------------------------------------------------------------------------
# Reset
# ---------------------------------------------------------------------------
def reset(db, driver):
    db.media_catalog.delete_one({"_id": PELICULA_ID})
    db.playback_sessions.delete_one({"_id": SESION_ID})
    with driver.session() as s:
        s.run("MATCH (m:Movie {id: $id}) DETACH DELETE m", id=PELICULA_ID)
    ok(f"{PELICULA_ID} eliminada de MongoDB y Neo4j. La demo se puede repetir.")


# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Integración end-to-end de CineVerse Cloud")
    parser.add_argument("--reset", action="store_true", help="quita mov_012 para repetir la demo")
    args = parser.parse_args()

    load_dotenv(RAIZ / ".env")
    db = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))[os.getenv("MONGO_DB", "cineverse_db")]
    driver = GraphDatabase.driver(
        os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        auth=(os.getenv("NEO4J_USER", "neo4j"), os.getenv("NEO4J_PASSWORD", "cineverse123")),
    )

    try:
        if args.reset:
            reset(db, driver)
            return

        print("=" * 70)
        print(" CINEVERSE CLOUD: integración XML → MongoDB → Neo4j")
        print("=" * 70)

        if not grafo_cargado(driver):
            sys.exit(
                "\n  ✘ El grafo de Neo4j no está cargado (no existe usr_001 → usr_002).\n"
                "    Ejecuta primero neo4j/01_restricciones.cypher y neo4j/02_carga.cypher."
            )

        paso(0, f"Recomendación para {USUARIO_DEMO} ANTES de la integración")
        imprimir_recomendacion(recomendar(driver, USUARIO_DEMO))

        paso(1, f"XML: leyendo {PELICULA_ID} del feed de sindicación")
        pelicula = leer_pelicula_xml(PELICULA_ID)
        print(f"  {pelicula['title']} ({pelicula['year']}) · {', '.join(pelicula['genres'])} · "
              f"dir. {pelicula['director']['name']} · crítica {pelicula['critic_rating']}")

        paso(2, "MongoDB: insertando en cineverse_db")
        insertar_en_mongo(db, pelicula)

        paso(3, "Neo4j: creando nodo y relaciones en el grafo")
        crear_en_neo4j(driver, pelicula)

        paso(4, f"Recomendación para {USUARIO_DEMO} DESPUÉS de la integración")
        despues = recomendar(driver, USUARIO_DEMO)
        imprimir_recomendacion(despues, resaltar=PELICULA_ID)

        if any(f["id"] == PELICULA_ID for f in despues):
            print(f"\n  ✔ {pelicula['title']} ya aparece en la recomendación: los 3 motores están conectados.")
        else:
            print(f"\n  ✘ {pelicula['title']} no aparece. Revisa que {USUARIO_DEMO} siga a {AMIGO} en el grafo.")
    finally:
        driver.close()


if __name__ == "__main__":
    main()
