# 05 — Datos, app y servicios

**Estado:** propuesta, sin implementar. El contrato común de eventos es el de
[08](08-procesos-python-bash.md); esta tabla se alinea con él. Persistencia, alertas, acceso y retención:
[ADR 0005](../docs/decisiones/0005-datos-persistencia-acceso-y-retencion.md). Lámina 05.

## Modelo lógico

| Entidad | Campos base | Regla |
|---|---|---|
| `Plant` | `plant_id`, `species_id` (nullable), confirmación de especie (autor, fecha), cultivar opcional, sustrato conocido, alta | Identidad persistente del ejemplar; especie ≠ ejemplar |
| `Station` / `Zone` | `station_id`, posición, `zone_id` | Una zona puede incluir varias estaciones. `location_id` designa una `Station` o una `Zone` |
| `StationAssignment` | estación, `plant_id`, vigencia desde/hasta | No asumir que una planta sigue en su sitio |
| `Route` / `RouteSegment` | versión, secuencia de estaciones, marcas, tope por tramo, aprobación | Ejecutar solo ruta versionada y validada (D6) |
| `Visit` | ID, ruta, estación, hora, estado (`OK`/`CAPTURE_FAILED`/`REVIEW`/…), `plant_id` nullable, motivo | Identidad dudosa queda sin atribuir, en la cola REVIEW |
| `Sensor` / `Calibration` | `sensor_id`, modelo, ubicación (`location_id`); método, fecha y vigencia de calibración | Sin calibración vigente, la lectura no es `VALID` |
| `Measurement` | variable, `value`, `unit`, `scope` (`zone`/`plant_pot`), `sensor_id`, `location_id`, `quality`, hora UTC y monotónica | Toda lectura se guarda con su calidad; ausente ≠ cero |
| `Image` | visita, original/hash, `CaptureSettings`, `identity_source`, `identity_status`, `contains_person`, versión de visión | Original inmutable |
| `CareEvent` | riego/poda/trasplante, cantidad/unidad, `origin`, autor, hora | No registrado ≠ no ocurrido |
| `Observation` | texto estructurado, `image_hash`/`visit_id`, confianza, versión/modelo, validación humana | Separar observación de hipótesis |
| `RiskRule` / `Alert` | regla versionada (ámbito, variable, condición, ventana, fuente); `alert_kind` (`plant`/`zone`/`system`), evidencia, estado `OPEN`/`ACKNOWLEDGED`/`CLOSED`/`EXPIRED`, autor del acuse | Umbral no se inventa; una alerta abierta por (regla, ámbito, objetivo) |
| `SourceDocument` | organismo, URL, especie, versión, fecha de acceso, licencia, idioma, `chunk_id`, `content_hash`, `corpus_version`, aprobador | Corpus versionado y rastreable |
| `Answer` | consulta, `plant_id`, `retrieved_ids[]`, citas, motivo de abstención, modelo/plantilla/versión | Respuesta reproducible, no acciona |
| `Operator` | identificador, rol (lector/editor) | Autor de eventos humanos |
| `Correction` | `supersedes_event_id`, autor, motivo | Las correcciones son eventos nuevos |
| `RobotEvent` | estado, sensor, obstáculo/fallo, motivo enclavado, hora, recuperación (D5+) | Registro local aun si falla conectividad |

Todo evento lleva `schema_version`, `event_id`, `origin` (`human`/`device`/`derived`), `quality`
(`VALID`/`STALE`/`INVALID`/`UNKNOWN`/`REVIEW`), `observed_at_utc`, hora monotónica, `boot_id` y
`time_sync_state`. Las tablas de eventos son de solo inserción; no hay borrado silencioso.

## App propuesta

Propuesta de stack en [ADR 0007](../docs/decisiones/0007-stack-de-la-app.md) (FastAPI + Jinja2 en un
solo proceso, pendiente de aceptar). No implementar dos stacks en paralelo. Escucha solo en `localhost`
por defecto; abrirla a la LAN exige login, roles y auditoría de escrituras.

1. **Resumen del invernadero:** plantas que requieren revisión, frescura de sensores, última ronda y salud del sistema.
2. **Ficha por planta y cronología:** especie y certeza, estación actual, fotos, medidas vinculables, cuidados y eventos, con fuentes.
3. **Comparador:** fotos originales lado a lado, solo pares comparables según el perfil versionado.
4. **Alertas:** regla, variable/valor/unidad/ventana, ámbito, antigüedad, evidencia; acuse y cierre con autor y motivo.
5. **Cola REVIEW:** visitas e imágenes sin atribuir; la resolución es un evento humano con autor.
6. **Consulta RAG:** respuesta estructurada, citas navegables, datos ausentes o contradictorios y abstención con motivo.
7. **Fuentes / corpus:** documentos, versión, licencia y responsable de aprobación.
8. **Configuración curada:** plantas, asignaciones, sensores y reglas; cambios auditados.
9. **Rondas e incidencias (solo D5+):** mostrar estado, parada y causa; no iniciar ni controlar movimiento desde D3 ni desde una API genérica. Sin PWM, velocidad ni GPIO.

## Servicios Python y Bash

Paquetes y módulos con los nombres de [08](08-procesos-python-bash.md): `app/`, `data/` (`repository`,
`image_store`), `sensing/`, `perception/`, `risk/`, `rag/` (`retrieval`, `answer`), `ops/`; y, solo en el
futuro `robotd`, `safety/`, `mission/` y `hardware/`. Un único propietario del Robot HAT
([ADR 0004](../docs/decisiones/0004-procesos-permisos-y-adaptador-hat.md)). SQLite más originales en
almacenamiento local; FTS reconstruible; proveedor generativo detrás de una interfaz.

Bash futuro: preflight no actuante, comprobación de cámara, arranque de la app, copia y prueba de
restauración. Los scripts verifican el entorno, fijan cwd, registran el resultado y fallan de forma
explícita. Nunca aceptar shell desde la app ni el RAG.
