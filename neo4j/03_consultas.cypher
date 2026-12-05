// Módulo 3. Ejecutar UNA consulta a la vez en Neo4j Browser (http://localhost:7474).
// Para B21, escribir PROFILE antes de MATCH.

// B19. Recomendación social: películas que los usuarios que sigue usr_001
// calificaron con 4 o más y que usr_001 todavía no ha visto.
MATCH (yo:User {id: "usr_001"})-[:FOLLOWS]->(amigo:User)-[r:RATED]->(m:Movie)
WHERE r.score >= 4
  AND NOT EXISTS { (yo)-[:WATCHED]->(m) }
RETURN m.title                 AS titulo,
       count(DISTINCT amigo)   AS amigos,
       round(avg(r.score), 2)  AS promedio,
       collect(amigo.name)     AS recomendada_por
ORDER BY amigos DESC, promedio DESC, titulo;

// B20. Camino mínimo de seguidores entre usr_001 y usr_010.
MATCH (a:User {id: "usr_001"}), (b:User {id: "usr_010"})
MATCH p = shortestPath((a)-[:FOLLOWS*]->(b))
RETURN [n IN nodes(p) | n.id]   AS camino,
       [n IN nodes(p) | n.name] AS nombres,
       length(p)                AS saltos;
