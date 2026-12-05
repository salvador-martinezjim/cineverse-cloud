"""Módulo 1, B10: ejecuta transformacion.xq sobre el feed y guarda salida_mongo.json.

Uso (desde la raíz del repo):  python xml/ejecutar_xquery.py
"""
import json
from pathlib import Path

from saxonche import PySaxonProcessor

CARPETA = Path(__file__).resolve().parent
FEED = CARPETA / "syndication_feed.xml"
XQUERY = CARPETA / "transformacion.xq"
SALIDA = CARPETA / "salida_mongo.json"


def main():
    with PySaxonProcessor(license=False) as proc:
        xq = proc.new_xquery_processor()
        xq.set_context(file_name=str(FEED))
        xq.set_query_file(str(XQUERY))
        peliculas = json.loads(xq.run_query_to_string())

    SALIDA.write_text(json.dumps(peliculas, ensure_ascii=False, indent=2), encoding="utf-8")

    print("XQuery FLWOR: calificación > 7.5, ordenadas por año descendente\n")
    print(f"{'ID':<10}{'Película':<24}{'Año':>5}{'Crítica':>9}")
    print("-" * 48)
    for p in peliculas:
        print(f"{p['_id']:<10}{p['title']:<24}{p['year']:>5}{p['critic_rating']:>9}")
    print(f"\nTotal: {len(peliculas)}")
    print(f"JSON guardado en xml/{SALIDA.name}")


if __name__ == "__main__":
    main()
