"""S6 y S7: pipelines del Aggregation Framework sobre cineverse_db.

S6: Top 5 de contenidos por minutos totales reproducidos ($group + $lookup)
S7: Conteo y calificación promedio por género ($unwind + $group)

Requisito: haber corrido antes  python mongo/cargar_datos.py
Uso:       python mongo/agregaciones.py
"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

RAIZ = Path(__file__).resolve().parent.parent


def titulo(texto):
    print("\n" + "=" * 70)
    print(texto)
    print("=" * 70)


def mostrar_pipeline(pipeline):
    print("\nPipeline:")
    print(json.dumps(pipeline, indent=2, ensure_ascii=False))


# --------------------------------------------------------------------------
# S6. Top 5 por minutos reproducidos
# --------------------------------------------------------------------------
PIPELINE_TOP5 = [
    # 1) Sumar minutos y contar sesiones y espectadores por película
    {"$group": {
        "_id": "$movie_id",
        "total_minutes": {"$sum": "$minutes_watched"},
        "sessions": {"$sum": 1},
        "viewers": {"$addToSet": "$user_id"},
    }},
    # 2) Ordenar de mayor a menor y quedarnos con 5
    {"$sort": {"total_minutes": -1, "_id": 1}},
    {"$limit": 5},
    # 3) Unir con el catálogo para traer el título (equivalente a un JOIN)
    {"$lookup": {
        "from": "media_catalog",
        "localField": "_id",
        "foreignField": "_id",
        "as": "movie",
    }},
    # 4) $lookup devuelve un arreglo; lo convertimos en un objeto
    {"$unwind": "$movie"},
    # 5) Dar forma a la salida
    {"$project": {
        "_id": 0,
        "movie_id": "$_id",
        "title": "$movie.title",
        "genres": "$movie.genres",
        "total_minutes": 1,
        "sessions": 1,
        "unique_viewers": {"$size": "$viewers"},
    }},
]


def s6_top5(db):
    titulo("S6. Top 5 de contenidos por minutos reproducidos ($lookup)")
    mostrar_pipeline(PIPELINE_TOP5)

    print(f"\n{'#':<3}{'Película':<24}{'Minutos':>9}{'Sesiones':>10}{'Usuarios':>10}")
    print("-" * 56)
    for i, r in enumerate(db.playback_sessions.aggregate(PIPELINE_TOP5), 1):
        print(f"{i:<3}{r['title']:<24}{r['total_minutes']:>9}{r['sessions']:>10}{r['unique_viewers']:>10}")


# --------------------------------------------------------------------------
# S7. Conteo y calificación promedio por género
# --------------------------------------------------------------------------
PIPELINE_GENEROS = [
    # 1) Desarmar el arreglo: una película con 2 géneros se vuelve 2 documentos
    {"$unwind": "$genres"},
    # 2) Agrupar por género
    {"$group": {
        "_id": "$genres",
        "movies": {"$sum": 1},
        "avg_rating": {"$avg": "$critic_rating"},
        "titles": {"$push": "$title"},
    }},
    # 3) Redondear y dar forma
    {"$project": {
        "_id": 0,
        "genre": "$_id",
        "movies": 1,
        "avg_rating": {"$round": ["$avg_rating", 2]},
        "titles": 1,
    }},
    # 4) Primero los géneros con más películas; si empatan, el mejor calificado
    {"$sort": {"movies": -1, "avg_rating": -1}},
]


def s7_generos(db):
    titulo("S7. Conteo y calificación promedio por género ($unwind)")
    mostrar_pipeline(PIPELINE_GENEROS)

    print(f"\n{'Género':<13}{'Películas':>10}{'Promedio':>10}   Títulos")
    print("-" * 70)
    for r in db.media_catalog.aggregate(PIPELINE_GENEROS):
        print(f"{r['genre']:<13}{r['movies']:>10}{r['avg_rating']:>10}   {', '.join(r['titles'])}")


def main():
    load_dotenv(RAIZ / ".env")
    cliente = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
    db = cliente[os.getenv("MONGO_DB", "cineverse_db")]
    s6_top5(db)
    s7_generos(db)


if __name__ == "__main__":
    main()
