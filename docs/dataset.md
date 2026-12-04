# Dataset maestro: qué contiene y por qué

Todo sale de `data/dataset_maestro.json`. **Ningún módulo inventa datos propios**: el XML, MongoDB y Neo4j usan los mismos IDs (`mov_001`, `usr_001`, `per_001`…). Gracias a eso, el script del Módulo 5 puede conectar las tres bases.

## Películas (12)

| ID | Título | Año | Géneros | Director (premio) | Crítica | Resolución | Audio | XML | Semilla |
|---|---|---|---|---|---|---|---|---|---|
| mov_001 | Órbita Silenciosa | 2023 | Sci-Fi, Drama | Valeria Montes (sí) | 8.7 | 4K-HDR | en-US, es-MX | ✔ | ✔ |
| mov_002 | Neón Distante | 2021 | Sci-Fi, Thriller | Kenji Arakawa (sí) | 7.9 | 4K-HDR | ja-JP, en-US | ✔ | ✔ |
| mov_003 | La Última Frontera | 2019 | Sci-Fi, Aventura | Marcus Hale (no) | 6.8 | HD-1080p | en-US, es-MX | ✔ | ✔ |
| mov_004 | Raíces de Fuego | 2022 | Drama | Lucía Ferrer (sí) | 8.2 | 4K-HDR | es-ES, es-MX | ✔ | ✔ |
| mov_005 | Código Fantasma | 2024 | Thriller, Acción | Daniel Okafor (no) | 7.1 | 4K-HDR | en-US, es-MX | | ✔ |
| mov_006 | Jardines de Marte | 2020 | Sci-Fi, Romance | Valeria Montes (sí) | 7.6 | HD-1080p | es-MX, en-US | ✔ | ✔ |
| mov_007 | El Ruido de la Ciudad | 2018 | Comedia | Tomás Rivera (no) | 6.5 | HD-1080p | es-MX | | ✔ |
| mov_008 | Sombras del Ártico | 2023 | Terror, Thriller | Ingrid Solberg (sí) | 7.4 | 4K-HDR | en-US, no-NO | ✔ | ✔ |
| mov_009 | Cartas a Medianoche | 2017 | Romance, Drama | Lucía Ferrer (sí) | 8.0 | HD-1080p | es-ES | | ✔ |
| mov_010 | Protocolo Génesis | 2025 | Sci-Fi, Acción | Daniel Okafor (no) | 6.9 | 4K-HDR | en-US, es-MX | ✔ | ✔ |
| mov_011 | Mareas | 2016 | Documental | Sofía Lima (no) | 8.4 | 4K-HDR | pt-BR, es-MX | | ✔ |
| mov_012 | Horizonte Cuántico | 2026 | Sci-Fi, Drama | Kenji Arakawa (sí) | 9.1 | 4K-HDR | en-US, es-MX, ja-JP | ✔ | ✗ |

- **XML** = aparece en `syndication_feed.xml` (8 películas de 4 distribuidoras).
- **Semilla** = se carga directamente en MongoDB y Neo4j (11 películas).
- **Dolby Atmos** (`audio_atmos` en el JSON): mov_001 en-US · mov_002 ja-JP · mov_004 es-ES · mov_005, mov_010 y mov_012 en-US + es-MX · mov_008 en-US · mov_011 pt-BR + es-MX. Las demás pistas son Dolby Digital 5.1.
- **mov_012** es el estreno reservado para la demo: solo vive en el XML. El script de integración lo lee, lo inserta en MongoDB, crea su nodo en Neo4j y hace que aparezca en la recomendación.

## Usuarios (10) y red social

Hay 10 usuarios en 5 países (MX, CO, AR, ES, US). Los países distintos sirven para la shard key zonal del Módulo 4.

```
usr_001 → usr_002, usr_003, usr_004
usr_002 → usr_005     usr_003 → usr_006     usr_004 → usr_001
usr_005 → usr_007     usr_006 → usr_008     usr_007 → usr_009
usr_008 → usr_010     usr_009 → usr_001
```

Hay 26 interacciones (vista + calificación de 1 a 5). En el JSON vienen como `[usuario, película, calificación]`.

## Resultados esperados (para comprobar que cada consulta funciona)

| Consulta | Debe devolver | Datos que deben quedar fuera (trampas) |
|---|---|---|
| XPath 1: 4K-HDR + es-MX | Órbita Silenciosa, Raíces de Fuego, Protocolo Génesis, Horizonte Cuántico | Neón Distante (4K sin es-MX), La Última Frontera (es-MX sin 4K) |
| XPath 2: directores Sci-Fi con premio | Valeria Montes, Kenji Arakawa | Marcus Hale y Daniel Okafor (Sci-Fi sin premio), Lucía Ferrer e Ingrid Solberg (premio, pero no Sci-Fi) |
| XQuery: crítica > 7.5, por año desc. | Horizonte Cuántico 2026, Órbita Silenciosa 2023, Raíces de Fuego 2022, Neón Distante 2021, Jardines de Marte 2020 | Sombras del Ártico (7.4) |
| Cypher 1: recomendación para usr_001 | Neón Distante (2 amigos), Mareas, Cartas a Medianoche | El Ruido de la Ciudad (calificación 2), Jardines de Marte (3), Código Fantasma (3) |
| Cypher 2: shortestPath usr_001 → usr_010 | usr_001 → usr_003 → usr_006 → usr_008 → usr_010 (4 saltos) | |
| Demo Módulo 5 | Después de la integración, Horizonte Cuántico aparece en la recomendación de usr_001 | |

El top 5 por minutos y el promedio por género dependen de cómo se generen las `playback_sessions` (Paso 2), así que sus resultados se documentan allá.
