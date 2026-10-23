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

## App propuesta

1. **Resumen del invernadero:** plantas que requieren revisión, frescura de sensores, última ronda y salud del robot.
2. **Ficha por planta:** especie y certeza, estación actual, fotos, medidas vinculables, cuidados y eventos.
3. **Comparador:** fotos originales lado a lado, calidad/comparabilidad y anotaciones revisables.
4. **Alertas:** regla, variable/valor/unidad/ventana, ámbito, antigüedad, evidencia y acción humana sugerida.
5. **Consulta RAG:** respuesta, citas navegables, datos ausentes/contradictorios, nivel de certeza y abstención.
6. **Rondas e incidencias:** inicio autorizado, estado, parada y causa; sin control crudo de PWM/velocidad/GPIO.
7. **Configuración curada:** plantas, asignaciones y fuentes; cambios auditados.

## Servicios Python y Bash

Python: `sensing`, `mission`, `safety`, `perception`, `risk_rules`, `repository`, `image_store`,
`retrieval`, `answer_validation`, `app`. Mantener un único propietario de Robot HAT. SQLite más
originales en almacenamiento local; FTS reconstruible; proveedor generativo detrás de interfaz.

Bash futuro: preflight no actuante, comprobación de sensores/cámara, exportación/importación de
corpus, arranque de app/RAG, backup y restore test. Scripts verifican entorno, fijan cwd, registran
resultado y fallan de forma explícita. Nunca aceptar shell desde la app/RAG.

La primera implementación de interfaz no debe decidir ubicación ni modelo generativo a ciegas:
probar API local simple con pocos usuarios y añadir servicios solo si se necesita separar procesos.
