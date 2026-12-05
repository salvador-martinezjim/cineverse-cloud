# CineVerse Cloud: plataforma políglota NoSQL

Prototipo de **persistencia políglota** para una plataforma de streaming. Cada problema de la base relacional original se resuelve con el motor NoSQL adecuado:

| Problema | Solución | Módulo |
|---|---|---|
| Metadatos de distribuidoras en XML heterogéneo | XPath + XQuery FLWOR → JSON listo para ingesta | 1 |
| Ficha de película con muchos JOIN y alta latencia | MongoDB con documentos embebidos, agregaciones e índices | 2 |
| Recomendaciones sociales con consultas recursivas | Neo4j: grafo de propiedades y Cypher | 3 |
| Límite de escalabilidad vertical | Sharding, Replica Set y Teorema CAP (análisis) | 4 |
| Los motores trabajan aislados | Script Python end-to-end XML → MongoDB → Neo4j | 5 |

**Equipo:** Salvador · Brian

---

## Estructura del repositorio

```
cineverse-cloud/
├── data/
│   └── dataset_maestro.json      # Fuente única de datos: IDs compartidos por todos los módulos
├── xml/                          # Módulo 1
│   ├── syndication_feed.xml      #   Feed con estructura distinta por distribuidora
│   ├── consultas_xpath.py        #   2 consultas XPath
│   ├── transformacion.xq         #   XQuery FLWOR → JSON
│   ├── ejecutar_xquery.py        #   Ejecuta la XQuery (Saxon) y genera salida_mongo.json
│   └── salida_mongo.json
├── mongo/                        # Módulo 2
│   ├── ESQUEMA.md                #   Esquema y justificación de embebido vs. referencia
│   ├── cargar_datos.py           #   Crea y puebla cineverse_db
│   ├── crud.py                   #   $elemMatch y $push + $each + $slice
│   ├── agregaciones.py           #   Top 5 con $lookup y géneros con $unwind
│   └── indices.py                #   Índice compuesto + explain('executionStats')
├── neo4j/                        # Módulo 3
│   ├── 01_restricciones.cypher   #   CONSTRAINT de unicidad
│   ├── 02_carga.cypher           #   Carga reproducible con MERGE
│   ├── 03_consultas.cypher       #   Recomendación social y shortestPath
│   └── cargar_grafo.py           #   Ejecuta los scripts .cypher desde Python
├── integracion/                  # Módulo 5
│   └── pipeline.py               #   XML → MongoDB → Neo4j → recomendación
├── docs/
│   ├── dataset.md                #   Descripción del dataset y resultados esperados
│   ├── modulo4_distribucion.md   #   Módulo 4: Shard Key, Replica Set, matriz CAP
│   └── capturas/                 #   Evidencia: explain, PROFILE y ejecuciones
├── scripts/
│   └── verificar_conexion.py
├── docker-compose.yml            # MongoDB 7 + Neo4j 5
├── requirements.txt
└── .env.example
```

---

## Instalación

**Requisitos:** Python 3.10+ y Docker Desktop.

```bash
git clone https://github.com/salvador-martinezjim/cineverse-cloud.git
cd cineverse-cloud

python -m venv .venv
# Windows:    .venv\Scripts\activate
# Mac/Linux:  source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env              # Windows: copy .env.example .env
docker compose up -d              # Neo4j tarda ~30 s en arrancar
python scripts/verificar_conexion.py   # Deben salir 3 [OK]
```

| Servicio | Acceso |
|---|---|
| MongoDB | `mongodb://localhost:27017` (Compass o `docker exec -it cineverse_mongo mongosh cineverse_db`) |
| Neo4j Browser | http://localhost:7474 · usuario `neo4j` · contraseña `cineverse123` |

**Sin Docker:** se puede usar MongoDB Atlas (M0 gratuito) y Neo4j AuraDB Free. Basta con poner sus URIs en `.env` (opción B del archivo). El código no cambia.

---

## Ejecución (en este orden)

### Módulo 1: XML
```bash
python xml/consultas_xpath.py
python xml/ejecutar_xquery.py
```

### Módulo 2: MongoDB
```bash
python mongo/cargar_datos.py      # 10 users, 11 media_catalog, 35 playback_sessions
python mongo/crud.py
python mongo/agregaciones.py
python mongo/indices.py           # Genera docs/capturas/explain_antes.json y explain_despues.json
```

### Módulo 3: Neo4j
```bash
python neo4j/cargar_grafo.py
```
Las consultas de `neo4j/03_consultas.cypher` se ejecutan en Neo4j Browser, con `PROFILE` adelante para ver el plan.

### Módulo 5: Integración
```bash
python integracion/pipeline.py            # Flujo completo
python integracion/pipeline.py --reset    # Quita mov_012 para repetir la demo
```
Requiere haber ejecutado antes `mongo/cargar_datos.py` y `neo4j/cargar_grafo.py`.

### Reiniciar todo desde cero
```bash
docker compose down -v
docker compose up -d
python mongo/cargar_datos.py
python neo4j/cargar_grafo.py
python integracion/pipeline.py
```

---

## Resultados esperados

| Consulta | Resultado |
|---|---|
| XPath 1: 4K-HDR con audio es-MX | Órbita Silenciosa, Raíces de Fuego, Protocolo Génesis, Horizonte Cuántico |
| XPath 2: directores Sci-Fi con premio | Valeria Montes, Kenji Arakawa |
| XQuery: crítica > 7.5, año descendente | Horizonte Cuántico (2026) → Jardines de Marte (2020), 5 películas |
| `$elemMatch`: pista es-MX en Dolby Atmos | 3 películas (5 sin `$elemMatch`, con 2 falsos positivos) |
| `$push` + `$each` + `$slice: -5` | Siempre quedan las últimas 5 búsquedas |
| Top 5 por minutos (`$lookup`) | 1.° Órbita Silenciosa, 528 min |
| Géneros (`$unwind`) | 9 géneros; Sci-Fi con 5 películas, promedio 7.58 |
| Índice compuesto | `SORT → COLLSCAN` (35 docs revisados) → `FETCH → IXSCAN` (3 docs) |
| Recomendación social (usr_001) | Neón Distante (2 amigos), Mareas, Cartas a Medianoche |
| `shortestPath` usr_001 → usr_010 | usr_001 → usr_003 → usr_006 → usr_008 → usr_010 (4 saltos) |
| Pipeline de integración | Horizonte Cuántico aparece como nueva recomendación para usr_001 |

Detalle completo del dataset en [`docs/dataset.md`](docs/dataset.md).

---

## Decisiones de diseño

- **Embebido vs. referencia en MongoDB:** [`mongo/ESQUEMA.md`](mongo/ESQUEMA.md). Reparto y specs técnicas van embebidos, porque se leen siempre con la película y así se eliminan los JOIN. Las sesiones van referenciadas, porque crecen sin límite (16 MB por documento).
- **Shard Key, Replica Set y CAP:** [`docs/modulo4_distribucion.md`](docs/modulo4_distribucion.md). Se elige `{ country: 1, user_id: "hashed" }` frente a una clave monótona, porque reparte las escrituras y evita el *hot shard*.
- **Dataset único:** todos los módulos usan los mismos IDs (`usr_001`, `mov_001`, `per_001`), lo que permite que la integración conecte los tres motores.

## Evidencia de ejecución

En [`docs/capturas/`](docs/capturas/): salidas de XPath/XQuery, CRUD, agregaciones, `explain('executionStats')` antes y después del índice (capturas y JSON completos), `PROFILE` de las consultas Cypher y la ejecución del pipeline end-to-end.

---

## Estado

| Paso | Módulo | Responsable | Estado |
|---|---|---|---|
| 0 | Base común y dataset | Salvador | ✅ |
| 1 | XML, XPath, XQuery | Brian | ✅ |
| 2 | MongoDB | Salvador | ✅ |
| 3 | Neo4j | Brian | ✅ |
| 4 | Shard Key, Replica Set, CAP | Brian | ✅ |
| 5 | Integración + demo | Salvador | ✅ |
