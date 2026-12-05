# Módulo 2: Esquema de `cineverse_db`

La base tiene tres colecciones. El criterio de diseño es **modelar según cómo se leen los datos**, no según cómo se normalizarían en SQL.

```
users ◄──── user_id ──── playback_sessions ──── movie_id ────► media_catalog
(búsquedas embebidas)    (referencias)                         (reparto y specs embebidos)
```

---

## 1. `media_catalog`: la ficha de cada película

```json
{
  "_id": "mov_001",
  "title": "Órbita Silenciosa",
  "year": 2023,
  "genres": ["Sci-Fi", "Drama"],
  "critic_rating": 8.7,
  "duration_min": 132,
  "distributor": { "id": "dist_and", "name": "Andromeda Pictures" },
  "director":    { "person_id": "per_001", "name": "Valeria Montes", "award": "Ariel a Mejor Dirección" },
  "cast": [
    { "person_id": "per_101", "name": "Andrea Salas", "character": "Comandante Reyes" },
    { "person_id": "per_104", "name": "Owen Brooks",  "character": "Dr. Holt" }
  ],
  "tech_specs": {
    "resolution": "4K-HDR",
    "audio_tracks": [
      { "language": "en-US", "codec": "Dolby Atmos" },
      { "language": "es-MX", "codec": "Dolby Digital 5.1" }
    ]
  }
}
```

**Embebido:** `cast`, `director`, `distributor`, `tech_specs` y `genres`.

## 2. `users`: perfil del usuario

```json
{
  "_id": "usr_001",
  "name": "Ana López",
  "email": "ana.lopez@mail.com",
  "country": "MX",
  "plan": "premium",
  "created_at": "2026-01-01T00:00:00Z",
  "recent_searches": ["ciencia ficción", "Valeria Montes", "Órbita Silenciosa", "documentales", "4K"]
}
```

**Embebido:** `recent_searches`, con un **tope de 5 elementos** que se mantiene con `$push + $each + $slice: -5`.

## 3. `playback_sessions`: telemetría de reproducción

```json
{
  "_id": "ses_0001",
  "user_id": "usr_001",
  "movie_id": "mov_001",
  "country": "MX",
  "device": "smart_tv",
  "started_at": "2026-11-01T20:00:00Z",
  "minutes_watched": 79,
  "completed": false
}
```

**Referencias:** `user_id` → `users._id` y `movie_id` → `media_catalog._id`.

---

## Justificación: ¿embebido o referencia?

| Dato | Decisión | Por qué |
|---|---|---|
| Reparto, director, specs técnicas, géneros | **Embebido** en `media_catalog` | Se leen **siempre** junto con la película: la ficha se arma con **una sola lectura**, sin JOIN. Ese es justo el problema 2 del planteamiento. Además son pocos elementos y casi no cambian después del estreno. |
| Distribuidora | **Embebido** (copia de `id` + `name`) | Solo se necesita el nombre para mostrarlo. Duplicar un nombre que casi nunca cambia es más barato que hacer un `$lookup` en cada consulta. |
| Búsquedas recientes | **Embebido** en `users`, con tope | Pertenecen a un solo usuario, se leen con su perfil y el `$slice` impide que el arreglo crezca sin límite. |
| Sesiones de reproducción | **Referencia** (colección propia) | Es telemetría que **crece sin límite**: cada usuario genera cientos de sesiones. Embebidas en `users` o en `media_catalog`, romperían el límite de **16 MB por documento** y cada escritura reescribiría un documento enorme. Como colección aparte, cada sesión es una inserción pequeña e independiente, se puede indexar y hacer *sharding* por su cuenta (Módulo 4) y se cruza con el catálogo solo cuando hace falta (`$lookup` en las agregaciones). |
| `country` en la sesión | **Duplicado** a propósito | Copiar el país del usuario en cada sesión permite filtrar y agregar por región sin `$lookup`. Además, es parte de la shard key `{ country: 1, user_id: "hashed" }` propuesta en el Módulo 4. |

**Costo aceptado:** si un director cambia de nombre o gana un premio, hay que actualizar todas sus películas (`updateMany` sobre `director.person_id`). Es poco frecuente y a cambio se gana velocidad en la lectura, que es la operación dominante en un catálogo de streaming.

---

## Datos de prueba

`mongo/cargar_datos.py` genera todo desde `data/dataset_maestro.json`:

| Colección | Documentos | Origen |
|---|---|---|
| `users` | 10 | Usuarios del dataset + búsquedas iniciales |
| `media_catalog` | 11 | Películas con `en_semillas: true` (mov_012 se inserta en la integración) |
| `playback_sessions` | 35 | Generadas a partir de las 26 interacciones (ver reglas abajo) |

Reglas para generar las sesiones (siempre dan el mismo resultado):
- **Calificación ≤ 2:** el usuario abandonó, así que hay una sola sesión del 40 % de la película con `completed: false`.
- **Cada tercera interacción:** la vio en dos sesiones (60 % y luego 40 %).
- **El resto:** una sola sesión completa.
