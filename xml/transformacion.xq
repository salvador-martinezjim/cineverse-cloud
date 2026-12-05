xquery version "3.1";
(: Módulo 1, B9. Transforma el feed de sindicación a documentos JSON de media_catalog.
   El feed llega como documento de contexto.
   Cada campo contempla las 3 estructuras: atributos | anidada | elementos planos. :)

declare namespace output = "http://www.w3.org/2010/xslt-xquery-serialization";
declare option output:method "json";
declare option output:indent "yes";

array {
  for $p in //pelicula                                    (: FOR: recorre las películas :)
  let $id     := string(($p/@id, $p/id)[1])                (: LET: unifica cada dato :)
  let $titulo := string(($p/titulo, $p/info/titulo)[1])
  let $anio   := xs:integer(($p/@anio, $p/anio, $p/info/anio)[1])
  let $nota   := xs:decimal(($p/@calificacion, $p/calificacion, $p/info/calificacion)[1])
  let $dur    := xs:integer(($p/@duracion, $p/duracion_min, $p/info/duracion)[1])
  let $res    := string(($p/@resolucion, $p/resolucion, $p/specs/video/resolucion)[1])
  let $dist   := $p/parent::distribuidora
  let $dir    := ($p/director, $p/equipo/director)[1]
  where $nota > 7.5                                        (: WHERE: filtro de calificación :)
  order by $anio descending                                (: ORDER BY: año descendente :)
  return map {                                             (: RETURN: documento JSON :)
    "_id": $id,
    "title": $titulo,
    "year": $anio,
    "genres": array { ($p/generos/genero, $p/info/generos/genero, $p/genero) ! string(.) },
    "critic_rating": $nota,
    "duration_min": $dur,
    "distributor": map { "id": string($dist/@id), "name": string($dist/@nombre) },
    "director": map {
      "person_id": string($dir/@id),
      "name": string($dir),
      "award": $dir/@premio ! string(.)                    (: sin premio queda null :)
    },
    "cast": array {
      for $a in ($p/reparto/actor, $p/equipo/reparto/actor, $p/actor)
      return map {
        "person_id": string($a/@id),
        "name": string($a),
        "character": string($a/@personaje)
      }
    },
    "tech_specs": map {
      "resolution": $res,
      "audio_tracks": array {
        for $t in ($p/audio/pista, $p/specs/audio/pista, $p/audio[not(pista)])
        return map {
          "language": string(($t/@idioma, $t/idioma, $t/text()[normalize-space()])[1]),
          "codec": string(($t/@codec, $t/codec)[1])
        }
      }
    }
  }
}
