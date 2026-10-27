# 08 — Procesos, módulos Python y ciclos Bash

**Diseño futuro, no implementación.** A fecha de esta revisión no hay módulos de producto `.py`
ni lanzadores de producto `.sh`; el único `.sh` del repositorio instala ECC y no controla el robot.
Los nombres de abajo son contratos propuestos, no comandos ejecutables. La Raspberry Pi OS y sus
paquetes tampoco se han verificado como instalados.

## Procesos y límites

| Proceso/módulo propuesto | Responsabilidad | Límite obligatorio |
|---|---|---|
| `app/api.py` | UI/API local, plantas, datos manuales y estado. En D3 es consulta/edición de datos, sin solicitud de ronda | Sin SDK de fabricante, GPIO, PWM ni shell; petición acotada solo como contrato futuro D5+ |
| `data/repository.py`, `data/image_store.py` | SQLite y originales con metadatos/hash; repositorio único en el proceso MVP | Falla explícita ante disco lleno/corrupción; no bloquea una parada |
| `sensing/collector.py` | Lectura periódica de los sensores **ambientales** ya seleccionados (no los del chasis, que pertenecen al HAT) | Unidad, ámbito, hora, calidad, caducidad y calibración; sin dato válido → `UNKNOWN`; un supervisor fuera del hilo detecta lecturas colgadas |
| `perception/capture_job.py` | D4: foto fija con Picamera2 (no `vilib`), calidad e identidad; en D6 solo con `ACTUATION_INHIBITED` evidenciado e `IMMOBILITY_VERIFIED` (con inmovilidad `UNKNOWN` no hay D6) | Worker acotado; error o identidad dudosa → `UNKNOWN`/`REVIEW`; no mueve el robot ni los servos pan/tilt |
| `risk/rules.py`, `rag/retrieval.py`, `rag/answer.py` | Reglas versionadas, búsqueda por ejemplar (filtro SQL previo), evidencia/citas y abstención | Sin acceso al proceso de actuación ni a shell; sin herramientas |
| futuro `robotd`: `safety/state_machine.py` + `mission/runner.py` | Único dueño del HAT; máquina de estados de 04 (propuesta ADR 0006); `mission` solo emite intenciones al supervisor | **Bloqueado hasta D5/D6**; otro usuario de sistema; solo recibe intenciones de alto nivel con caducidad |
| futuro `hardware/hat_adapter.py` | Único importador del SDK de SunFounder | No crea `Picarx()` ni llama a `reset_mcu()` al arrancar, no usa `fileDB`, no tiene marcha atrás, falla si la HAT es ambigua ([ADR 0004](../docs/decisiones/0004-procesos-permisos-y-adaptador-hat.md)) |
| `ops/health.py` | Salud de proceso, espacio, temperatura SoC y frescura | Telemetría de software no equivale a corte físico, temperatura HAT ni seguridad eléctrica |

V1 de datos puede ser un proceso Python único con SQLite. Separar servicios solo si mediciones de
carga o aislamiento lo justifican. Si en el futuro se separa `robotd`, el contrato IPC solo permite
`request_round(request_id, route_version, ttl)`, `cancel_round(request_id)` y `get_status`; STOP
idempotente siempre disponible y con prioridad. `robotd` rechaza duplicados, rutas no permitidas,
órdenes antiguas y cualquier orden de antes de un reboot. Si la API está accesible por LAN, diseñar
autenticación explícita; la red local no equivale a confianza. El estado informa `request_id`, causa
enclavada, frescura de sensores y los hechos de parada por separado (`STOP_REQUESTED`, `ACTUATION_INHIBITED`,
`IMMOBILITY_VERIFIED` o inmovilidad `UNKNOWN`) más la causa de `PHYSICAL_STOP`; nunca «parada confirmada». Sin PWM,
GPIO, comandos arbitrarios ni reanudación automática. `robotd` es el único importador del SDK.

**Aislamiento (propuesta ADR 0004, pendiente de aceptar):** la app corre con un usuario sin grupos de bus/GPIO ni `sudo`; `robotd`, con
otro usuario que sí los tiene, toma un lock exclusivo y no se reinicia solo durante una misión. Un lock
entre procesos no impide que otro proceso abra el bus: por eso el aislamiento es por usuario y grupos.
**Atención:** instanciar el SDK actúa (`Picarx()` reinicia el MCU y fija los ángulos de los tres servos,
verificado en `picar-x` 2.1.x), así que «arrancar inhibido» exige no crear ese objeto al arrancar.

Identificadores separados: `plant_id` (ejemplar), `species_id` (especie propuesta/confirmada) y
`station_id` (posición asignada en un periodo). `plant_id` puede ser nulo si la identidad no se
resuelve. Cada entidad conserva procedencia/hora UTC; lecturas también instante monotónico de toma,
unidad, ámbito (`zone` o `plant_pot`), calidad, sensor/ubicación/calibración; eventos humanos y
automáticos se diferencian. La asignación estación-planta es temporal, no una verdad permanente.

Contrato lógico común aún no implementado: cada evento/medida lleva `schema_version`, `event_id`,
`request_id` cuando procede, `observed_at_utc`, origen (`human`/`device`/`derived`), calidad
(`VALID`/`STALE`/`INVALID`/`UNKNOWN`/`REVIEW`), ámbito y procedencia. Medidas añaden `value`, `unit`,
`sensor_id`, `location_id`, calibración y tiempo monotónico de adquisición. Datos ausentes son
ausentes, no cero/negativo. `plant_id` y `species_id` son distintos y pueden quedar sin resolver.
Las imágenes originales son inmutables; correcciones/anotaciones son eventos nuevos ligados al hash
del original. Un cambio futuro del esquema requiere migración/versionado explícitos.

Persistencia (propuesta [ADR 0005](../docs/decisiones/0005-datos-persistencia-acceso-y-retencion.md), pendiente de aceptar): SQLite en
WAL con `synchronous=FULL`; foto → `fsync` → *commit*; `integrity_check` y conciliación de huérfanos al
arrancar; cada evento añade `boot_id` y `time_sync_state` porque la hora UTC tras arrancar sin red no es
fiable.

`repository.py` es un contrato único en la app monoproceso; si se escinde otro proceso más adelante,
un API/cola local será el único escritor de SQLite con transacciones, claves de idempotencia,
migraciones y manejo explícito de `DB locked`/disco lleno. No permitir que varios procesos abran
copias escritoras de la DB ni que app/RAG borren datos sin evento auditable.

## Ciclos Python propuestos

1. **Arranque:** estado `INHIBITED` → preflight local → identificar/configuración aprobada → esperar
   habilitación humana. Cualquier dato requerido ausente/ambiguo mantiene inhibido. El arranque del
   sistema operativo nunca arranca el movimiento.
2. **Sensores ambientales:** temporizador configurado tras elegir fichas técnicas → leer con timeout
   → validar unidad/monotonicidad/edad/rango/calibración → persistir → ejecutar reglas sobre muestras
   válidas → alertar o marcar dato desconocido → esperar siguiente ciclo. No fijar intervalos o
   umbrales antes de seleccionar sensores y medir.
3. **D4, visita/cámara actual:** operador identifica planta y confirma cámara físicamente fija, con
   tracción inhibida/desconectada → captura manual → validar calidad e identidad explícita
   (`plant_id`, `species_id` y `station_id` son distintos) → guardar original y metadatos → revisión.
   No se presupone cámara montada ni captura automática desde una estación.
   **Futuro D6:** `STOP_REQUESTED` no equivale a parada física. Solo una fuente de evidencia
   independiente validada permite declarar `IMMOBILITY_VERIFIED`; si no existe, estado `UNKNOWN`.
   Capturar/guardar foto nunca autoriza el siguiente segmento.
4. **RAG:** petición humana con `plant_id` explícito → filtrar datos por ejemplar, vigencia y
   procedencia → recuperar eventos, fotos comparables, medidas con ámbito `zone`/`plant_pot` y corpus
   botánico versionado → validar que cada cita resuelve a evidencia recuperada y vigente → presentar
   síntoma observado separado de hipótesis o abstenerse ante falta, conflicto o vejez de evidencia.
   Es bajo demanda, no bucle continuo. No diagnostica causalidad ni emite instrucciones de actuación.
   En V1 no admite consultas de varias plantas a la vez ni propone visitas.
5. **Futuro control:** único `robotd`, bucle acotado de control + verificación de vigencia, estado y
   sensores críticos → comando de segmento → evento/parada. Un dato crítico perdido, obsoleto,
   inválido, excepción o timeout enclava `LATCHED_STOP`. No retroceso automático. Movimiento
   bloqueado hasta D5 y D6.
6. **Fallo/apagado:** detener actuación primero por mecanismo validado, enclavar; luego intentar
   registrar/notificar. Tras reinicio: descartar solicitudes anteriores, volver a `INHIBITED`, exigir
   preflight e intervención humana. Registro/red/disco no están en el camino de parada.

Los ciclos son independientes: cámara, RAG, HTTP, SQLite, copias y red no deben ejecutarse dentro
del ciclo de control de seguridad. No se inventan frecuencias, edades máximas, tiempos de respuesta
ni umbrales sin ficha y prueba.

## Ciclo de utilidades Bash propuestas

La lista detallada y sus nombres existentes en la guía están en `docs/COMANDOS_DEL_PROYECTO.md`.
Agrupación propuesta (no existe todavía):

- `00_preflight.sh`: solo lectura; informa OS/espacio/config/archivos/temperatura SoC, sin importar
  SDK ni abrir actuadores. La revisión de la HAT sale de una configuración aprobada tras inspeccionar
  la serigrafía (Q1). Si `/proc/device-tree/hat` existe y no coincide con esa configuración, el sistema
  queda en `INHIBITED`; si no existe (es probable: la EEPROM de identificación no está demostrada), se usa
  la configuración aprobada. Nunca se sondea el bus I²C para identificarla.
- `01_camera_check.sh`, luego `02_capture_station.sh`: D4; captura manual/inmóvil tras validar cámara,
  con tracción inhibida.
- `03_run_data_service.sh`, `04_run_app.sh`, `05_run_rag.sh`: nombres históricos de la guía para
  operaciones D3; no implican tres demonios. V1 puede ser una app Python única con RAG como módulo
  y SQLite a través de un solo repositorio/escritor; separar solo si las pruebas lo justifican.
- `07_backup.sh`, `08_restore_test.sh`: copia con manifiesto/hash; restauración en destino de prueba
  distinto de la SD viva.
- `06_run_robot.sh` y `stop_robot.sh`: **no ejecutar/crear hasta D5/D6 y revisión de seguridad**.
  Parada shell no sustituye corte eléctrico independiente. Un manejador de `SIGTERM` solo produce
  `STOP_REQUESTED` como mejor esfuerzo: no cubre `SIGKILL`, congelación ni pérdida de alimentación.

Los nombres canónicos de scripts son estos (y los de `docs/COMANDOS_DEL_PROYECTO.md`); la lista
ilustrativa anterior de [01](01-arquitectura-y-capacidad-pi.md) se ha alineado con ellos.

Instalación/actualización es tarea aparte: revisar fuente, versión y efectos, respaldo, ejecutar de
forma reproducible y documentar rollback. Sin `curl | sh`, `sudo` o instalador del fabricante sin
revisión. No asumir `systemd`, venv, servicios, rutas o paquetes presentes antes de revisar el Pi.

## Puertas de construcción

- **D2:** OS, primer arranque aislado sin HAT ni actuadores, mediciones base y respaldo verificado.
- **D3:** app/datos/reglas/RAG con datos manuales; sin motores ni acceso HAT.
- **D4:** cámara fija e inspección manual de imágenes, tracción físicamente inhibida/desconectada.
- **D5:** HAT identificada y D1 cerrado, prueba en banco con ruedas elevadas; corte físico y timeout
  independientes probados ante bloqueo, muerte, reset y pérdida de sensor. Medir movimiento residual;
  software no puede confirmar su propia parada. Un latido de software no basta.
- **D6:** recorrido corto supervisado tras medir cobertura, holguras y distancia de parada.

### Criterios observables antes de aceptar la implementación

- Dos instancias del futuro dueño de HAT se rechazan; otro proceso no puede importar/accionar SDK.
- App/RAG solo intercambian estados e intenciones permitidas, con identidad/versión y caducidad;
  POST duplicado/antiguo y orden tras reboot se rechazan.
- Sensores desconectados, NaN, congelados, futuros o caducados nunca se convierten en lectura normal.
- RAG aísla `plant_id`; cita solo evidencia recuperada/vigente; prueba datos ausentes, obsoletos o
  contradictorios, citas inventadas, y que medida de zona no se exprese como humedad de maceta.
- Visión prueba etiqueta ausente, macetas permutadas, varias plantas visibles, reflejo/sombra,
  oclusión y ángulos distintos; conserva original y metadatos y declara identidad desconocida cuando
  no hay asociación humana/etiqueta fiable.
- Fallo de Python/control produce corte dentro del límite probado sin depender de red, disco ni logs;
  arranque/reinicio queda inhibido y no reanuda misión previa.
- Cámara, red, SQLite lenta/llena y RAG no demoran el ciclo de parada.
- Backup verifica hashes; restauración se demuestra sobre otro destino. Pruebas térmicas registran
  carga real y no tratan temperatura SoC como proxy de HAT, batería o motores.
