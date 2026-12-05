"""Módulo 3: ejecuta 01_restricciones.cypher y 02_carga.cypher en Neo4j.

Uso (desde la raíz del repo):  python neo4j/cargar_grafo.py
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

CARPETA = Path(__file__).resolve().parent
RAIZ = CARPETA.parent


def sentencias(archivo):
    """Quita los comentarios y separa el archivo en sentencias terminadas en ';'."""
    texto = (CARPETA / archivo).read_text(encoding="utf-8")
    sin_comentarios = "\n".join(l for l in texto.splitlines() if not l.lstrip().startswith("//"))
    return [s.strip() for s in sin_comentarios.split(";") if s.strip()]


def main():
    load_dotenv(RAIZ / ".env")
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    auth = (os.getenv("NEO4J_USER", "neo4j"), os.getenv("NEO4J_PASSWORD", "cineverse123"))

    # El nombre de esta carpeta es "neo4j", igual que la librería: Python usa la librería
    # instalada porque la carpeta no es un paquete.
    with GraphDatabase.driver(uri, auth=auth) as driver, driver.session() as sesion:
        for archivo in ("01_restricciones.cypher", "02_carga.cypher"):
            lista = sentencias(archivo)
            for s in lista:
                sesion.run(s).consume()
            print(f"{archivo}: {len(lista)} sentencias ejecutadas")

        print("\nNodos:")
        for r in sesion.run("MATCH (n) RETURN labels(n)[0] AS t, count(*) AS n ORDER BY t"):
            print(f"  {r['t']:<10}{r['n']:>4}")
        print("Relaciones:")
        for r in sesion.run("MATCH ()-[x]->() RETURN type(x) AS t, count(*) AS n ORDER BY t"):
            print(f"  {r['t']:<10}{r['n']:>4}")


if __name__ == "__main__":
    main()
