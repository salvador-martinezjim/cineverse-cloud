"""S4 y S5: operaciones CRUD avanzadas sobre cineverse_db.

S4: consulta con $elemMatch sobre el arreglo tech_specs.audio_tracks
S5: actualización con $push + $each + $slice para conservar las últimas 5 búsquedas

Requisito: haber corrido antes  python mongo/cargar_datos.py
Uso:       python mongo/crud.py
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

from cargar_datos import BUSQUEDAS  # búsquedas iniciales de cada usuario

RAIZ = Path(__file__).resolve().parent.parent


def titulo(texto):
    print("\n" + "=" * 70)
    print(texto)
    print("=" * 70)


def s4_elem_match(db):
    titulo("S4. $elemMatch: películas con pista es-MX en Dolby Atmos")

    # INCORRECTO: con dot notation, cada condición se evalúa por separado.
    # Una película pasa si tiene ALGUNA pista es-MX y ALGUNA pista Atmos,
    # aunque sean pistas distintas (por ejemplo, Atmos en inglés y es-MX en 5.1).
    filtro_dot = {
        "tech_specs.audio_tracks.language": "es-MX",
        "tech_specs.audio_tracks.codec": "Dolby Atmos",
    }

    # CORRECTO: $elemMatch exige que UNA MISMA pista cumpla las dos condiciones.
    filtro_elem = {
        "tech_specs.audio_tracks": {
            "$elemMatch": {"language": "es-MX", "codec": "Dolby Atmos"}
        }
    }

    proyeccion = {"title": 1, "tech_specs.audio_tracks": 1}

    print("\nSin $elemMatch (dot notation):")
    print(f"  filtro: {filtro_dot}")
    sin = list(db.media_catalog.find(filtro_dot, proyeccion).sort("_id"))
    for p in sin:
        print(f"  - {p['_id']}  {p['title']}")
    print(f"  Total: {len(sin)}")

    print("\nCon $elemMatch:")
    print(f"  filtro: {filtro_elem}")
    con = list(db.media_catalog.find(filtro_elem, proyeccion).sort("_id"))
    for p in con:
        pistas = ", ".join(f"{a['language']} ({a['codec']})" for a in p["tech_specs"]["audio_tracks"])
        print(f"  - {p['_id']}  {p['title']:<20} pistas: {pistas}")
    print(f"  Total: {len(con)}")

    ids_con = {p["_id"] for p in con}
    falsos = [p for p in sin if p["_id"] not in ids_con]
    print("\nFalsos positivos que $elemMatch elimina:")
    for p in falsos:
        pistas = ", ".join(f"{a['language']} ({a['codec']})" for a in p["tech_specs"]["audio_tracks"])
        print(f"  - {p['title']:<20} → {pistas}  (el Atmos no es la pista es-MX)")


def s5_push_slice(db, user_id="usr_001"):
    titulo(f"S5. $push + $each + $slice: últimas 5 búsquedas de {user_id}")

    # Se restaura el estado inicial para que la demo dé siempre el mismo resultado,
    # sin importar cuántas veces se ejecute el script.
    db.users.update_one({"_id": user_id}, {"$set": {"recent_searches": BUSQUEDAS[user_id]}})

    antes = db.users.find_one({"_id": user_id}, {"recent_searches": 1})["recent_searches"]
    print(f"\nAntes ({len(antes)}):")
    for i, b in enumerate(antes, 1):
        print(f"  {i}. {b}")

    nuevas = ["Kenji Arakawa", "Horizonte Cuántico"]
    operacion = {
        "$push": {
            "recent_searches": {
                "$each": nuevas,   # agrega varias búsquedas en una sola operación
                "$slice": -5,      # conserva solo las ÚLTIMAS 5 (descarta las más viejas)
            }
        }
    }
    print(f"\nOperación: updateOne({{_id: '{user_id}'}}, {operacion})")
    resultado = db.users.update_one({"_id": user_id}, operacion)
    print(f"  matched: {resultado.matched_count}, modified: {resultado.modified_count}")

    despues = db.users.find_one({"_id": user_id}, {"recent_searches": 1})["recent_searches"]
    print(f"\nDespués ({len(despues)}):")
    for i, b in enumerate(despues, 1):
        marca = "  ← nueva" if b in nuevas else ""
        print(f"  {i}. {b}{marca}")

    descartadas = [b for b in antes if b not in despues]
    print(f"\nDescartadas por $slice: {descartadas}")


def main():
    load_dotenv(RAIZ / ".env")
    cliente = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
    db = cliente[os.getenv("MONGO_DB", "cineverse_db")]
    s4_elem_match(db)
    s5_push_slice(db)


if __name__ == "__main__":
    main()
