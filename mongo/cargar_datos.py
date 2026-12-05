"""S3: crea y puebla la base cineverse_db a partir del dataset maestro.

Colecciones:
  - users              (10 docs) búsquedas recientes embebidas
  - media_catalog      (11 docs) reparto y specs técnicas embebidos; mov_012 se queda fuera (es para la integración)
  - playback_sessions  (~30 docs) referencian a users y media_catalog por ID

Se puede ejecutar las veces que quieras: borra las colecciones y las vuelve a crear.
No crea índices a propósito, porque mongo/indices.py demuestra el paso de COLLSCAN a IXSCAN.

Uso (desde la raíz del repo):  python mongo/cargar_datos.py
"""
import json
import os
from datetime import datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

RAIZ = Path(__file__).resolve().parent.parent
DATASET = RAIZ / "data" / "dataset_maestro.json"

DISPOSITIVOS = ["smart_tv", "mobile", "web", "tablet"]
FECHA_BASE = datetime(2026, 11, 1, 20, 0)

# Búsquedas recientes iniciales. usr_001 ya tiene 5, así la demo de $slice muestra cómo se descartan las viejas.
BUSQUEDAS = {
    "usr_001": ["ciencia ficción", "Valeria Montes", "Órbita Silenciosa", "documentales", "4K"],
    "usr_002": ["thriller", "Kenji Arakawa"],
    "usr_003": ["documentales", "Mareas", "drama"],
    "usr_004": ["Neón Distante"],
    "usr_005": ["terror", "Sombras del Ártico"],
    "usr_006": ["acción", "Código Fantasma", "Daniel Okafor"],
    "usr_007": ["películas japonesas"],
    "usr_008": ["romance", "Lucía Ferrer"],
    "usr_009": ["Protocolo Génesis", "sci-fi 2025"],
    "usr_010": ["comedia mexicana", "Mareas"],
}


def cargar_dataset():
    with open(DATASET, encoding="utf-8") as f:
        return json.load(f)


def construir_users(ds):
    docs = []
    for i, u in enumerate(ds["usuarios"]):
        docs.append({
            "_id": u["id"],
            "name": u["nombre"],
            "email": u["email"],
            "country": u["pais"],
            "plan": u["plan"],
            "created_at": datetime(2026, 1, 1) + timedelta(days=7 * i),
            "recent_searches": BUSQUEDAS.get(u["id"], []),
        })
    return docs


def construir_media_catalog(ds):
    personas = {p["id"]: p for p in ds["personas"]}
    distribuidoras = {d["id"]: d for d in ds["distribuidoras"]}
    docs = []
    for m in ds["peliculas"]:
        if not m["en_semillas"]:
            continue
        director = personas[m["director"]]
        docs.append({
            "_id": m["id"],
            "title": m["titulo"],
            "year": m["anio"],
            "genres": m["generos"],
            "critic_rating": m["calificacion_critica"],
            "duration_min": m["duracion_min"],
            "distributor": {"id": m["distribuidora"], "name": distribuidoras[m["distribuidora"]]["nombre"]},
            "director": {"person_id": director["id"], "name": director["nombre"], "award": director["premio"]},
            "cast": [
                {"person_id": pid, "name": personas[pid]["nombre"], "character": personaje}
                for pid, personaje in m["reparto"]
            ],
            "tech_specs": {
                "resolution": m["resolucion"],
                "audio_tracks": [
                    {"language": lang, "codec": "Dolby Atmos" if lang in m["audio_atmos"] else "Dolby Digital 5.1"}
                    for lang in m["audio"]
                ],
            },
        })
    return docs


def construir_playback_sessions(ds):
    """Genera sesiones deterministas (siempre las mismas) a partir de las interacciones.

    Reglas:
      - Calificación <= 2: el usuario abandonó, una sola sesión del 40 % y completed = False.
      - Cada tercera interacción: la vio en dos sesiones (60 % + 40 %).
      - El resto: una sola sesión completa.
    """
    paises = {u["id"]: u["pais"] for u in ds["usuarios"]}
    duraciones = {m["id"]: m["duracion_min"] for m in ds["peliculas"]}
    docs = []

    def nueva_sesion(user_id, movie_id, inicio, minutos, completa, n):
        return {
            "_id": f"ses_{len(docs) + 1:04d}",
            "user_id": user_id,
            "movie_id": movie_id,
            "country": paises[user_id],
            "device": DISPOSITIVOS[n % len(DISPOSITIVOS)],
            "started_at": inicio,
            "minutes_watched": minutos,
            "completed": completa,
        }

    for i, (user_id, movie_id, calificacion) in enumerate(ds["interacciones"]):
        duracion = duraciones[movie_id]
        inicio = FECHA_BASE + timedelta(days=i, hours=i % 5)

        if calificacion is not None and calificacion <= 2:
            docs.append(nueva_sesion(user_id, movie_id, inicio, round(duracion * 0.4), False, i))
        elif i % 3 == 0:
            primera = round(duracion * 0.6)
            docs.append(nueva_sesion(user_id, movie_id, inicio, primera, False, i))
            docs.append(nueva_sesion(user_id, movie_id, inicio + timedelta(days=1), duracion - primera, True, i + 1))
        else:
            docs.append(nueva_sesion(user_id, movie_id, inicio, duracion, True, i))
    return docs


def main():
    load_dotenv(RAIZ / ".env")
    cliente = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
    db = cliente[os.getenv("MONGO_DB", "cineverse_db")]
    ds = cargar_dataset()

    colecciones = {
        "users": construir_users(ds),
        "media_catalog": construir_media_catalog(ds),
        "playback_sessions": construir_playback_sessions(ds),
    }

    for nombre, docs in colecciones.items():
        db[nombre].drop()
        db[nombre].insert_many(docs)
        print(f"  {nombre:<18} {db[nombre].count_documents({}):>3} documentos")

    print(f"\nBase '{db.name}' lista.")


if __name__ == "__main__":
    main()
