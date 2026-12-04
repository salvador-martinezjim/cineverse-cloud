"""Comprueba que MongoDB, Neo4j y las librerías de XML estén listas.

Uso:  python scripts/verificar_conexion.py
"""
import os
import sys

from dotenv import load_dotenv

load_dotenv()
todo_ok = True


def reportar(nombre, fn):
    global todo_ok
    try:
        detalle = fn()
        print(f"[OK]    {nombre}: {detalle}")
    except Exception as e:  # noqa: BLE001
        todo_ok = False
        print(f"[FALLA] {nombre}: {e}")


def probar_mongo():
    from pymongo import MongoClient

    cliente = MongoClient(os.getenv("MONGO_URI"), serverSelectionTimeoutMS=4000)
    info = cliente.server_info()
    return f"versión {info['version']}"


def probar_neo4j():
    from neo4j import GraphDatabase

    driver = GraphDatabase.driver(
        os.getenv("NEO4J_URI"),
        auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD")),
    )
    driver.verify_connectivity()
    with driver.session() as s:
        version = s.run("CALL dbms.components() YIELD versions RETURN versions[0] AS v").single()["v"]
    driver.close()
    return f"versión {version}"


def probar_xml():
    from lxml import etree
    from saxonche import PySaxonProcessor

    etree.fromstring("<a/>")
    with PySaxonProcessor(license=False) as proc:
        return f"lxml listo, {proc.version}"


reportar("MongoDB", probar_mongo)
reportar("Neo4j", probar_neo4j)
reportar("XPath/XQuery", probar_xml)

print("\nTodo listo para trabajar." if todo_ok else "\nRevisa los puntos marcados con FALLA.")
sys.exit(0 if todo_ok else 1)
