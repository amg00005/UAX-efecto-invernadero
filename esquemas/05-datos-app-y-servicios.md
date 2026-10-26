# 05 — Datos, app y servicios

## Modelo lógico

| Entidad | Campos base | Regla |
|---|---|---|
| `Plant` | `plant_id`, especie, nivel de confirmación, cultivar opcional, sustrato conocido, alta | Identidad persistente del ejemplar |
| `StationAssignment` | estación, `plant_id`, vigencia desde/hasta | No asumir que una planta sigue en su sitio |
| `Route` / `RouteSegment` | versión, secuencia de estaciones, marcas, aprobación | Ejecutar solo ruta versionada y validada |
| `Visit` | ID, ruta, estación, hora, estado, planta validada nullable, motivo | Identidad dudosa queda sin atribuir |
| `Measurement` | variable, valor, unidad, ámbito, sensor/ubicación, calidad, calibración, hora | Distinguir `zone` / `plant_pot` |
| `Image` | visita, original/hash, cámara, orientación, calidad, versión de visión | Original inmutable |
| `CareEvent` | riego/poda/trasplante, cantidad/unidad, autor, hora | No registrado ≠ no ocurrido |
| `Observation` | texto estructurado, confianza, versión/modelo, validación humana | Separar observación de hipótesis |
| `RiskRule` / `Alert` | cultivo, variable, condición/versionado; valor/evidencia/estado | Umbral no se inventa; revisión humana disponible |
| `SourceDocument` | organismo, URL, especie, revisión, fecha, sección/licencia | Corpus versionado y rastreable |
| `Answer` | consulta, `plant_id`, evidencias, citas, abstención, modelo/versión | Respuesta reproducible, no acciona |
| `RobotEvent` | estado, sensor, obstáculo/fallo, hora, recuperación | Registro local aun si falla conectividad |

## App propuesta (framework pendiente)

No se ha elegido entre UI de página única y separación UI/API, ni entre Streamlit, FastAPI u otra
opción Python. Resolverlo mediante ADR cuando estén claros usuarios, acceso local/remoto, autenticación,
escrituras concurrentes, requisitos de privacidad y operación. No implementar dos stacks en paralelo.

1. **Resumen del invernadero:** plantas que requieren revisión, frescura de sensores, última ronda y salud del robot.
2. **Ficha por planta:** especie y certeza, estación actual, fotos, medidas vinculables, cuidados y eventos.
3. **Comparador:** fotos originales lado a lado, calidad/comparabilidad y anotaciones revisables.
4. **Alertas:** regla, variable/valor/unidad/ventana, ámbito, antigüedad, evidencia y acción humana sugerida.
5. **Consulta RAG:** respuesta, citas navegables, datos ausentes/contradictorios, nivel de certeza y abstención.
6. **Rondas e incidencias (solo futura fase D5+):** mostrar estado, parada y causa; no iniciar ni controlar movimiento desde D3 ni desde API genérica. Sin PWM/velocidad/GPIO.
7. **Configuración curada:** plantas, asignaciones y fuentes; cambios auditados.

## Servicios Python y Bash

Python: `sensing`, `mission`, `safety`, `perception`, `risk_rules`, `repository`, `image_store`,
`retrieval`, `answer_validation`, `app`. Mantener un único propietario de Robot HAT. SQLite más
originales en almacenamiento local; FTS reconstruible; proveedor generativo detrás de interfaz.

Bash futuro: preflight no actuante, comprobación de sensores/cámara, exportación/importación de
corpus, arranque de app/RAG, backup y restore test. Scripts verifican entorno, fijan cwd, registran
resultado y fallan de forma explícita. Nunca aceptar shell desde la app/RAG.

La decisión de stack y procesos se mantiene abierta hasta definir requisitos; la fase D3 es app/datos
manuales sin HAT. Añadir servicio separado solo si un ADR y pruebas lo justifican.

## Campos compartidos del contrato lógico (propuesta no implementada)

Todo evento/medida: `schema_version`, `event_id`, `request_id` (si aplica), origen, fecha UTC,
calidad y procedencia. Una medición añade valor, unidad, `scope` (`zone`/`plant_pot`), `sensor_id`,
`location_id`, calibración y hora monotónica de adquisición. Imagen: original/hash inmutable, visita,
estación, cámara, captura, orientación, calidad y versiones de procesamiento. Identidad no resuelta se
representa como `UNKNOWN`/`REVIEW`; ausente no equivale a negativo. Las correcciones son eventos nuevos
ligados al original, no reemplazo silencioso.
