"""Módulo 1: consultas XPath sobre el feed de sindicación (B7 y B8).

Uso (desde la raíz del repo):  python xml/consultas_xpath.py
"""
from pathlib import Path

from lxml import etree

FEED = Path(__file__).resolve().parent / "syndication_feed.xml"

# B7: títulos en 4K-HDR que además tienen pista de audio es-MX.
# El primer predicado filtra la resolución y el segundo el audio.
# Cada "or" cubre una estructura: atributos, anidada y elementos planos.
# Al final, "|" une las dos ubicaciones posibles del título.
FILTRO = (
    "//pelicula"
    "[@resolucion='4K-HDR' or specs/video/resolucion='4K-HDR' or resolucion='4K-HDR']"
    "[audio/pista/@idioma='es-MX' or specs/audio/pista/idioma='es-MX' or audio='es-MX']"
)
XPATH_4K_ESMX = f"{FILTRO}/titulo | {FILTRO}/info/titulo"

# B8: directores con atributo de premio en películas Sci-Fi.
# ".//genero" y ".//director" buscan a cualquier profundidad dentro de la película.
XPATH_DIRECTORES = "//pelicula[.//genero='Sci-Fi']//director[@premio]"


def main():
    feed = etree.parse(str(FEED))

    print("=" * 70)
    print("XPath 1: títulos en 4K-HDR con audio es-MX")
    print("=" * 70)
    print(XPATH_4K_ESMX)
    print()
    titulos = feed.xpath(XPATH_4K_ESMX)
    for t in titulos:
        print(f"  - {t.text}")
    print(f"  Total: {len(titulos)}")

    print()
    print("=" * 70)
    print("XPath 2: directores premiados en películas Sci-Fi")
    print("=" * 70)
    print(XPATH_DIRECTORES)
    print()
    # Un director con varias películas aparece varias veces: se muestra una sola.
    directores = {d.text: d.get("premio") for d in feed.xpath(XPATH_DIRECTORES)}
    for nombre, premio in directores.items():
        print(f"  - {nombre}  ({premio})")
    print(f"  Total: {len(directores)}")


if __name__ == "__main__":
    main()
