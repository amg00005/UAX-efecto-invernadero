# Arquitectura H4

**Actualizado:** 10-dic-2026, contra el código de `h4/cierre-revision` (`mission_cli.py`, `mission_runner.py`, `line_drive.py`, `line_follow.py`, `grayscale_calibration.py`, `external_client.py`, `sensor_timeout.py`, `scripts/ensayo_mision.sh`).

H4 tiene dos caminos: el **modo línea** de la misión (el del reto del 17-dic) y la **búsqueda de residuos** (extra opcional). Comparten el árbitro de parada, el panel, la IA local y el cliente de la API.

## Modo línea (reto del 17-dic)

```
móvil (panel, latido 250 ms) ──INICIO/PARADA──> control_bus ──> mission_runner (ciclo 0,1 s)
                                                                    │
  ultrasonido D2:D3 ─┐                                               ├─> line_drive: obstáculo → línea → bahía
  grises A0/A1/A2 ───┼─ sensor_timeout (0,3 s) ─────────────────────┤      (line_follow + calibración)
                     │                                               ├─> stop_arbiter (parada enclavada)
  cámara ────────────┴─ station_inspection (1–5 fotos) ─> IA local ──┤
                                                                    └─> external_client (hilo aparte, solo informe)
```

- **Lanzamiento:** `sh scripts/ensayo_mision.sh --linea --intento N --api --persona NOMBRE` (o `--previo N`). Pasa a `mission_cli.py`: `--modo linea`, `--duracion-s 60` (`DURACION_LINEA_S`, igual a `MAX_DURATION_LINE_S` = 60 s; fuera del modo línea el máximo es 30 s), `--exigir-estacion`, `--modelo-dir models/actual` (`MODELO_DIR`), `--calibracion-grises calibracion_grises.json`, `--grises A0,A1,A2`, `--servo-verificado` y la dirección de `SERVO_ARGS`. El log va a `datos/ensayos/ensayo_intentoN_*.log` y una fila por ronda a `datos/ensayos.csv`.
- **Prioridad por ciclo (`line_drive.py`):** 1) obstáculo (`AutonomyPolicy` en modo esperar: para dentro del umbral, 25 cm a 0,30; reanuda tras 2 s de vía libre, `clear_confirm_s`); 2) línea (PD kp 22, kd 1,5, velocidad reducida en curva hasta ×0,7); 3) bahía. Velocidad de crucero 0,30 (`--linea-velocidad` ≤ 0,30); tope absoluto `LINE_MAX_SPEED` = 0,60.
- **Grises (`line_follow.py`):** cada sensor se clasifica como SUELO, LÍNEA o MARCA por la media calibrada más cercana; la posición 0..1 sale de la recta suelo–línea de su canal. Sin línea más de 0,5 s (`max_lost_s`) → `BLOCKED` enclavado (no busca girando). Bahía (`station_mode` MARK, por defecto): los tres sensores en MARCA durante 0,3 s → `STATION_REACHED_MARK`. Sin bahía en 60 s → `STATION_NOT_REACHED` y no inspecciona. Procedimiento de calibración en moqueta: [GUIA §13.2](../GUIA_PRUEBAS_H4.md#132-procedimiento-de-calibración-de-grises-en-la-moqueta-aprendido-el-3-dic).
- **Inspección:** con el robot parado, `--fotos-estacion` fotos (3 por defecto), lectura nueva del ultrasonido con motores parados y decisión local (`OK` solo si todas las fotos válidas dicen `sin_residuo` con confianza ≥ 0,7). Estado final `BAHIA_LIMPIA` o `INCIDENCIA_ABIERTA`; el robot queda parado.
- **API externa:** con `--api`, una solicitud por foto válida, en segundo plano y en serie; tope total de 10 s por llamada (`DEFAULT_TIMEOUT_S`); si falla, `API_NO_DISPONIBLE` con la decisión local intacta y reintento cada 15 s durante 10 min mientras la misión siga abierta. La respuesta solo se guarda y se muestra: el movimiento no la lee.
- **Paradas (`stop_arbiter`, enclavadas):** PARADA del panel; latido del móvil con más de **0,5 s** (`MissionConfig.link_timeout_s`, validado entre 0,3 y 1,0 s) → `STOPPED:LINK_LOST`; lectura de sensor colgada más de 0,3 s → `SENSOR_TIMEOUT`; teclado (espacio/P/S), botón USR (opcional), Ctrl+C/SIGTERM, supervisor no listo. Una parada enclavada no se reanuda sola: hay que rearmar y relanzar. Aparte, sin enclavar: un ultrasonido inválido para el robot en el mismo ciclo (`max_blind_s` = 0) y espera como ante un obstáculo; por eso la pista necesita un fondo con eco a menos de 3 m.
- **Supervisor externo:** encendido tras la validación en banco ([GUIA §11](../GUIA_PRUEBAS_H4.md#11-supervisor-y-servicios-de-arranque-validación-en-banco-obligatoria-antes-del-suelo), regla del 10-dic). Es lo único, además del interruptor de la HAT, que para los motores si Python muere.
- **Evidencias:** telemetría a 4 Hz (`datos/telemetria/`), informe `datos/misiones/<id>/informe.html`, comparación con `python3 tools/comparar_ensayos.py --solo reales`.

## Búsqueda de residuos (extra opcional)

`sensor/visión -> candidatos -> clasificación local -> incidencia -> app local`.

La cámara y los sensores generan lecturas; `blob_candidates` selecciona regiones de
contraste y `residue_locator` las proyecta sobre un plano de suelo **solo cuando la
calibración manual exista**. La clasificación local decide `OK`, `INCIDENCIA` o duda.
Una incidencia guarda foto, confianza, motivo y ubicación estimada en JSONL; la app
local permite asignarla y cerrarla. La API externa es informativa y nunca autoriza
movimiento ni cambia una decisión local segura. En suelo sigue **bloqueada** hasta
superar el banco 7.A de la guía.

### Movimiento y parada

La exploración, el árbitro de parada y la fusión de obstáculos siguen siendo los
únicos componentes que pueden solicitar movimiento. Cualquier dato inválido, una
parada del operador o la pérdida de condiciones de seguridad bloquea el avance.
El interruptor de la HAT es la parada física; el software no acredita por sí solo
un corte físico, watchdog ni inmovilidad.

### Mapa y correcciones

La rejilla de ocupación conserva observaciones de obstáculos. Los waypoints y la
vuelta a salida son estimaciones, no odometría certificada. `landmark_correction`
reduce el error al cruzar una marca gris o una marca visual conocida, rechazando
saltos grandes. Las marcas de `config/marcas.example.json` son ejemplos y deben
medirse en el robot antes de usarse.

### Operación local

Los paneles se enlazan en LAN. La reproducción de sesión y la carga HTTP trabajan
con rutas/localhost explícitos y no arrancan el robot. El guardián de almacenamiento
solo propone limpieza bajo `capturas/` y `datos/`; las fotos pendientes de incidencia
se excluyen. Las rondas programadas únicamente proponen un comando tras preflight,
batería y presencia de operador: no ejecutan la búsqueda automáticamente.

## Límites abiertos

- Modo línea: kp/kd, la calibración en moqueta, la distancia de frenado y el tiempo
  real de parada por pérdida de enlace están **sin medir en la pista**.
- Falta validar en el entorno real la calibración de cámara, la precisión de la
  proyección, las marcas y los umbrales de clasificación.
- La cobertura y la navegación evitan obstáculos observados, pero no garantizan una
  misión autónoma completa ni sustituyen la supervisión humana.
- Cualquier envío externo requiere la política de datos acordada por el equipo.
