# CineVerse Cloud: plataforma políglota NoSQL

Prototipo de persistencia políglota para una plataforma de streaming. Usa XML/XQuery para la ingesta, MongoDB para el catálogo y la telemetría, y Neo4j para el grafo social.

**Equipo:** Salvador · Brian

## Estructura

```
cineverse-cloud/
├── data/dataset_maestro.json   # Fuente única de datos (IDs compartidos)
├── xml/                        # Módulo 1: feed XML, XPath, XQuery
├── mongo/                      # Módulo 2: esquema, semillas, CRUD, agregaciones, índices
├── neo4j/                      # Módulo 3: script Cypher, consultas, PROFILE
├── integracion/                # Módulo 5: script end-to-end en Python
├── docs/                       # Módulo 4 (Shard Key, Replica Set, CAP) + justificaciones
│   ├── dataset.md              # Descripción del dataset y resultados esperados
│   └── capturas/               # explain('executionStats') y PROFILE
└── scripts/verificar_conexion.py
```

## Puesta en marcha

Requisitos: Python 3.10+ y Docker Desktop.

```bash
# 1. Entorno de Python
python -m venv .venv
# Windows: .venv\Scripts\activate      Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt

# 2. Variables de entorno
cp .env.example .env        # en Windows: copy .env.example .env

# 3. Bases de datos
docker compose up -d

# 4. Comprobar que todo responde
python scripts/verificar_conexion.py
```

- Neo4j Browser: http://localhost:7474 (usuario `neo4j`, contraseña `cineverse123`)
- MongoDB: `mongodb://localhost:27017` (puedes abrirlo con MongoDB Compass)

**Sin Docker:** crea un clúster gratuito M0 en MongoDB Atlas y una instancia AuraDB Free en Neo4j. Luego pega sus URIs en `.env` (opción B). El código no cambia.

## Estado

| Paso | Módulo | Responsable | Estado |
|---|---|---|---|
| 0 | Base común y dataset | Salvador | ✅ |
| 1 | XML, XPath, XQuery | Brian | ⬜ |
| 2 | MongoDB | Salvador | ⬜ |
| 3 | Neo4j | Brian | ⬜ |
| 4 | Shard Key, Replica Set, CAP | Brian | ⬜ |
| 5 | Integración + demo | Salvador | ⬜ |
