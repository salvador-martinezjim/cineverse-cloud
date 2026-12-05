# Módulo 4: Distribución, replicación y teorema CAP

CineVerse Cloud ya no cabe en un solo servidor. Este documento define cómo repartir los datos (sharding), cómo copiarlos (replica set) y qué garantías necesita cada servicio (CAP). Es un análisis teórico.

## 1. Shard key para `playback_sessions`

`playback_sessions` es la colección que más crece: cada reproducción agrega un documento.

| Criterio | `{ started_at: 1 }` (monótona) | `{ country: 1, user_id: "hashed" }` (compuesta) |
|---|---|---|
| Escrituras nuevas | Todas caen en el último chunk | Se reparten por país y por hash del usuario |
| Hot shard | Sí | Se evita si las zonas tienen capacidad acorde a su tráfico |
| Consultas por usuario | Se envían a todos los shards | Con `country` y `user_id`, van a un solo shard |
| Zonas geográficas | No permite | Sí, por el prefijo `country` |

**Por qué falla la monótona.** `started_at` siempre aumenta. Cada sesión nueva tiene un valor mayor que las anteriores y cae en el mismo rango. Un solo shard recibe todas las escrituras (*hot shard*) y agregar servidores no ayuda.

**Por qué gana la compuesta.**
- `user_id` con hash reparte de forma pareja a los usuarios de un mismo país.
- `country` como prefijo permite asignar zonas: los datos de México se guardan cerca de México.
- `country` solo tendría pocos valores distintos. Al combinarlo con `user_id`, los chunks se pueden seguir dividiendo.

Ejemplo de zonas con los países del dataset:

| Zona | Países | Usuarios del dataset |
|---|---|---|
| Norteamérica | MX, US | usr_001, usr_002, usr_006, usr_007 |
| Sudamérica | CO, AR | usr_003, usr_004, usr_009, usr_010 |
| Europa | ES | usr_005, usr_008 |

```js
sh.shardCollection("cineverse_db.playback_sessions", { country: 1, user_id: "hashed" })
```

**Costo de la decisión.** Una consulta que no incluya `country` (por ejemplo, el top 5 global) se envía a todos los shards. Se acepta porque es un reporte poco frecuente, mientras que las escrituras son constantes.

## 2. Replica Set de 3 nodos

```mermaid
flowchart TD
    A[Aplicación CineVerse] -->|escrituras| P[(Primario)]
    P -->|replica el oplog| S1[(Secundario 1)]
    P -->|replica el oplog| S2[(Secundario 2)]
    S1 <-.->|heartbeats| S2
    P <-.->|heartbeats| S1
    P <-.->|heartbeats| S2
```

**`writeConcern: { w: "majority" }`.** La escritura se confirma cuando la mayoría (2 de 3 nodos) la tiene. Si el primario cae después de confirmar, el dato sigue en otro nodo y no se pierde.

```js
db.playback_sessions.insertOne(sesion, { writeConcern: { w: "majority", wtimeout: 5000 } })
```

**Elección automática.**
1. Los nodos se envían *heartbeats* cada 2 segundos.
2. Si el primario no responde en unos 10 segundos (`electionTimeoutMillis`), un secundario convoca una elección.
3. El candidato necesita la mayoría de votos (2 de 3) para ser el nuevo primario.
4. Cuando el nodo caído regresa, se reincorpora como secundario y se pone al día.

Con 3 nodos se tolera la caída de 1. Si caen 2, no hay mayoría y el nodo restante no acepta escrituras.

## 3. Matriz CAP

Cuando la red se parte (**P**), un sistema distribuido debe elegir entre seguir respondiendo (**A**) o garantizar que todos ven el mismo dato (**C**).

| Servicio | Clasificación | Prioriza | Justificación | Configuración sugerida en MongoDB |
|---|---|---|---|---|
| Catálogo y streaming | **AP, BASE** | Disponibilidad | Es preferible mostrar una ficha con segundos de atraso que dejar al usuario sin ver nada | `readPreference: "nearest"`, `readConcern: "local"` |
| Facturación y licencias | **CP, ACID** | Consistencia | Un cobro duplicado o una reproducción sin licencia vigente tiene consecuencias económicas y legales | `w: "majority"`, `readConcern: "majority"`, transacciones, lectura en el primario |

**BASE:** disponible casi siempre, estado flexible y consistencia eventual.
**ACID:** atomicidad, consistencia, aislamiento y durabilidad.

**Matiz.** MongoDB con un solo primario tiende a CP: la parte de la red sin mayoría no acepta escrituras. El comportamiento AP del catálogo se refiere a las **lecturas**, que pueden seguir atendiéndose desde secundarios aunque el dato esté algo atrasado.
