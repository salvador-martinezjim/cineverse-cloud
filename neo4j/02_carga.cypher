// Módulo 3, B18. Carga del grafo (generado desde data/dataset_maestro.json).
// Solo usa MERGE: se puede ejecutar varias veces sin duplicar.
// mov_012 NO se carga aquí: lo inserta integracion/pipeline.py.

// Usuarios
UNWIND [
  {id: "usr_001", name: "Ana López", country: "MX"},
  {id: "usr_002", name: "Bruno Díaz", country: "MX"},
  {id: "usr_003", name: "Camila Torres", country: "CO"},
  {id: "usr_004", name: "Diego Ramírez", country: "AR"},
  {id: "usr_005", name: "Elena García", country: "ES"},
  {id: "usr_006", name: "Fernando Ruiz", country: "MX"},
  {id: "usr_007", name: "Gabriela Mendoza", country: "US"},
  {id: "usr_008", name: "Hugo Castillo", country: "ES"},
  {id: "usr_009", name: "Isabel Navarro", country: "AR"},
  {id: "usr_010", name: "Javier Ortega", country: "CO"}
] AS f
MERGE (u:User {id: f.id})
SET u.name = f.name, u.country = f.country;

// Personas
UNWIND [
  {id: "per_001", name: "Valeria Montes", award: "Ariel a Mejor Dirección"},
  {id: "per_002", name: "Kenji Arakawa", award: "Gran Premio Sitges"},
  {id: "per_003", name: "Marcus Hale", award: null},
  {id: "per_004", name: "Lucía Ferrer", award: "Goya a Mejor Dirección"},
  {id: "per_005", name: "Daniel Okafor", award: null},
  {id: "per_006", name: "Tomás Rivera", award: null},
  {id: "per_007", name: "Ingrid Solberg", award: "Méliès d'Or Fantasporto"},
  {id: "per_008", name: "Sofía Lima", award: null},
  {id: "per_101", name: "Andrea Salas", award: null},
  {id: "per_102", name: "Rafael Duarte", award: null},
  {id: "per_103", name: "Mei Tanaka", award: null},
  {id: "per_104", name: "Owen Brooks", award: null},
  {id: "per_105", name: "Carla Benítez", award: null},
  {id: "per_106", name: "Nils Berg", award: null}
] AS f
MERGE (p:Person {id: f.id})
SET p.name = f.name, p.award = f.award;

// Películas
UNWIND [
  {id: "mov_001", title: "Órbita Silenciosa", year: 2023, rating: 8.7},
  {id: "mov_002", title: "Neón Distante", year: 2021, rating: 7.9},
  {id: "mov_003", title: "La Última Frontera", year: 2019, rating: 6.8},
  {id: "mov_004", title: "Raíces de Fuego", year: 2022, rating: 8.2},
  {id: "mov_005", title: "Código Fantasma", year: 2024, rating: 7.1},
  {id: "mov_006", title: "Jardines de Marte", year: 2020, rating: 7.6},
  {id: "mov_007", title: "El Ruido de la Ciudad", year: 2018, rating: 6.5},
  {id: "mov_008", title: "Sombras del Ártico", year: 2023, rating: 7.4},
  {id: "mov_009", title: "Cartas a Medianoche", year: 2017, rating: 8.0},
  {id: "mov_010", title: "Protocolo Génesis", year: 2025, rating: 6.9},
  {id: "mov_011", title: "Mareas", year: 2016, rating: 8.4}
] AS f
MERGE (m:Movie {id: f.id})
SET m.title = f.title, m.year = f.year, m.critic_rating = f.rating;

// DIRECTED
UNWIND [
  {p: "per_001", m: "mov_001"},
  {p: "per_002", m: "mov_002"},
  {p: "per_003", m: "mov_003"},
  {p: "per_004", m: "mov_004"},
  {p: "per_005", m: "mov_005"},
  {p: "per_001", m: "mov_006"},
  {p: "per_006", m: "mov_007"},
  {p: "per_007", m: "mov_008"},
  {p: "per_004", m: "mov_009"},
  {p: "per_005", m: "mov_010"},
  {p: "per_008", m: "mov_011"}
] AS f
MATCH (p:Person {id: f.p}), (m:Movie {id: f.m})
MERGE (p)-[:DIRECTED]->(m);

// Géneros e IN_GENRE
UNWIND [
  {m: "mov_001", g: "Sci-Fi"},
  {m: "mov_001", g: "Drama"},
  {m: "mov_002", g: "Sci-Fi"},
  {m: "mov_002", g: "Thriller"},
  {m: "mov_003", g: "Sci-Fi"},
  {m: "mov_003", g: "Aventura"},
  {m: "mov_004", g: "Drama"},
  {m: "mov_005", g: "Thriller"},
  {m: "mov_005", g: "Acción"},
  {m: "mov_006", g: "Sci-Fi"},
  {m: "mov_006", g: "Romance"},
  {m: "mov_007", g: "Comedia"},
  {m: "mov_008", g: "Terror"},
  {m: "mov_008", g: "Thriller"},
  {m: "mov_009", g: "Romance"},
  {m: "mov_009", g: "Drama"},
  {m: "mov_010", g: "Sci-Fi"},
  {m: "mov_010", g: "Acción"},
  {m: "mov_011", g: "Documental"}
] AS f
MATCH (m:Movie {id: f.m})
MERGE (g:Genre {name: f.g})
MERGE (m)-[:IN_GENRE]->(g);

// ACTED_IN
UNWIND [
  {p: "per_101", m: "mov_001", c: "Comandante Reyes"},
  {p: "per_104", m: "mov_001", c: "Dr. Holt"},
  {p: "per_103", m: "mov_002", c: "Aiko"},
  {p: "per_104", m: "mov_002", c: "Agente Cole"},
  {p: "per_104", m: "mov_003", c: "Capitán Ward"},
  {p: "per_105", m: "mov_003", c: "Lena"},
  {p: "per_102", m: "mov_004", c: "Joaquín"},
  {p: "per_105", m: "mov_004", c: "Marta"},
  {p: "per_104", m: "mov_005", c: "Ethan Vale"},
  {p: "per_101", m: "mov_005", c: "Inspectora Ríos"},
  {p: "per_101", m: "mov_006", c: "Inés"},
  {p: "per_102", m: "mov_006", c: "Pablo"},
  {p: "per_101", m: "mov_007", c: "Lupita"},
  {p: "per_105", m: "mov_007", c: "Doña Chela"},
  {p: "per_106", m: "mov_008", c: "Erik"},
  {p: "per_104", m: "mov_008", c: "Sam"},
  {p: "per_102", m: "mov_009", c: "Andrés"},
  {p: "per_105", m: "mov_009", c: "Clara"},
  {p: "per_104", m: "mov_010", c: "Kane"},
  {p: "per_103", m: "mov_010", c: "Dra. Sato"}
] AS f
MATCH (p:Person {id: f.p}), (m:Movie {id: f.m})
MERGE (p)-[r:ACTED_IN]->(m)
SET r.character = f.c;

// FOLLOWS
UNWIND [
  {a: "usr_001", b: "usr_002"},
  {a: "usr_001", b: "usr_003"},
  {a: "usr_001", b: "usr_004"},
  {a: "usr_002", b: "usr_005"},
  {a: "usr_003", b: "usr_006"},
  {a: "usr_004", b: "usr_001"},
  {a: "usr_005", b: "usr_007"},
  {a: "usr_006", b: "usr_008"},
  {a: "usr_007", b: "usr_009"},
  {a: "usr_008", b: "usr_010"},
  {a: "usr_009", b: "usr_001"}
] AS f
MATCH (a:User {id: f.a}), (b:User {id: f.b})
MERGE (a)-[:FOLLOWS]->(b);

// WATCHED y RATED
UNWIND [
  {u: "usr_001", m: "mov_001", d: "2026-11-01", s: 5},
  {u: "usr_001", m: "mov_004", d: "2026-11-02", s: 4},
  {u: "usr_002", m: "mov_001", d: "2026-11-03", s: 5},
  {u: "usr_002", m: "mov_002", d: "2026-11-04", s: 4},
  {u: "usr_002", m: "mov_007", d: "2026-11-05", s: 2},
  {u: "usr_003", m: "mov_004", d: "2026-11-06", s: 4},
  {u: "usr_003", m: "mov_011", d: "2026-11-07", s: 5},
  {u: "usr_003", m: "mov_006", d: "2026-11-08", s: 3},
  {u: "usr_004", m: "mov_002", d: "2026-11-09", s: 5},
  {u: "usr_004", m: "mov_009", d: "2026-11-10", s: 4},
  {u: "usr_004", m: "mov_005", d: "2026-11-11", s: 3},
  {u: "usr_005", m: "mov_003", d: "2026-11-12", s: 3},
  {u: "usr_005", m: "mov_008", d: "2026-11-13", s: 4},
  {u: "usr_005", m: "mov_010", d: "2026-11-14", s: 2},
  {u: "usr_006", m: "mov_001", d: "2026-11-15", s: 4},
  {u: "usr_006", m: "mov_005", d: "2026-11-16", s: 5},
  {u: "usr_006", m: "mov_011", d: "2026-11-17", s: 4},
  {u: "usr_007", m: "mov_002", d: "2026-11-18", s: 4},
  {u: "usr_007", m: "mov_008", d: "2026-11-19", s: 5},
  {u: "usr_008", m: "mov_009", d: "2026-11-20", s: 5},
  {u: "usr_008", m: "mov_003", d: "2026-11-21", s: 2},
  {u: "usr_008", m: "mov_006", d: "2026-11-22", s: 4},
  {u: "usr_009", m: "mov_010", d: "2026-11-23", s: 3},
  {u: "usr_009", m: "mov_001", d: "2026-11-24", s: 5},
  {u: "usr_010", m: "mov_007", d: "2026-11-25", s: 4},
  {u: "usr_010", m: "mov_011", d: "2026-11-26", s: 5}
] AS f
MATCH (u:User {id: f.u}), (m:Movie {id: f.m})
MERGE (u)-[w:WATCHED]->(m)
SET w.date = date(f.d)
FOREACH (_ IN CASE WHEN f.s IS NULL THEN [] ELSE [1] END |
  MERGE (u)-[r:RATED]->(m)
  SET r.score = f.s);
