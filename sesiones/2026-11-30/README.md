# Sesión con el robot · 30 nov 2026 (H3)

> **Cotejo del 13 dic.** Se recuperaron los 22 archivos enlazados de la mañana desde `datos/sesion-30nov/datos/`. El [manifiesto](registros/integridad.csv) conserva las huellas SHA-256 de los originales y de las copias consultables. En estas últimas se ocultaron las IP locales y cada tramo de bytes nulos se representa como `[NUL x cantidad]`. El log vacío se conserva vacío. No se han reconstruido resultados. Quedan fuera las fotos y los registros de la tarde.

- **Quién:** Lorenzo (`lorenzofdo`) como operador en todos los ensayos (columna `persona` del CSV). Compañeros presentes: según el responsable; no consta en los datos.
- **Dónde:** banco (ensayo 0) y suelo (ensayos 1 y 2), según la columna `tipo` del CSV. El lugar exacto no consta. La API describe el suelo como moqueta o superficie texturizada.
- **Horas:** de 12:21 a 13:19 (hora de Madrid). Tarde: de 16:30 a 17:40 (ver «Tarde»). Los logs, la telemetría, el CSV y los informes de la API están en **UTC** (de 11:21 a 12:20). Los nombres de los `ensayo_*.log` llevan la hora de Madrid, así que van una hora por delante de su contenido.
- **Código en la Pi:** commit `72a2a0f` en todas las filas del CSV salvo la última (`a922348`, panel rediseñado, ensayo 2 a las 13:19 de Madrid).
- **Sistema:** el paquete no incluye la carpeta de sistema del 30 nov. No hay datos verificables de modelo, SHA-256 del modelo, temperatura, servicios ni `throttled`. La hora de la Pi corregida a mano no consta en el paquete; los timestamps son coherentes con el 30 nov.
- **Supervisor:** activo en el ensayo de pérdida de enlace de las 11:28 UTC. A partir de las 11:35 UTC todos los logs muestran el aviso «sin supervisor externo (autorizado por Lorenzo)».

Todos los resultados son los observados en los registros de esta sesión. Lo que no consta en el paquete se indica como tal.

## Resultados

| Prueba | Resultado | Evidencia |
| --- | --- | --- |
| Arranque con enlace caído | 4 rechazos `START_REJECTED:LINK_NOT_ALIVE` (11:22, 11:49, 11:56, 12:06 UTC). En 3 de ellos se arrancó después. El primero terminó con parada desde el panel (`PANEL_STOP`, 11:22:33) | [`ensayo_0_20261130-122156.log`](registros/ensayo_0_20261130-122156.log), [`ensayo_1_20261130-124938.log`](registros/ensayo_1_20261130-124938.log), [`ensayo_1_20261130-125646.log`](registros/ensayo_1_20261130-125646.log), [`ensayo_2_20261130-130612.log`](registros/ensayo_2_20261130-130612.log) |
| Banco · misión completa con incidencia (×2) | `ROUTE_COMPLETED` a 8,09 s y 8,08 s. `INCIDENCIA` con confianza 0,557 y 0,578 | [`ensayo_0_20261130-122509.log`](registros/ensayo_0_20261130-122509.log), [`ensayo_0_20261130-122752.log`](registros/ensayo_0_20261130-122752.log) |
| Banco · PARADA desde el panel en marcha | Parada a 7,65 s. **Aplicada en 27,3 ms** (telemetría) | [`ensayo_0_20261130-122627.log`](registros/ensayo_0_20261130-122627.log), [`mision_20261130-112627_r1.jsonl`](registros/telemetria/mision_20261130-112627_r1.jsonl) |
| Banco · pérdida de enlace **con** supervisor | **Incidente de seguridad**, ver sección siguiente. Parada aplicada en 1,7 ms | [`ensayo_0_20261130-122820.log`](registros/ensayo_0_20261130-122820.log), [`mision_20261130-112820_r1.jsonl`](registros/telemetria/mision_20261130-112820_r1.jsonl) |
| Banco · pérdida de enlace **sin** supervisor | Parada por `LINK_LOST` a 4,84 s, latido de 1,03 s. **Aplicada en 1,0 ms**. Sin reanudar: todas las muestras posteriores en HOLD y velocidad 0 hasta 11:41:16 UTC | [`ensayo_0_20261130-123707.log`](registros/ensayo_0_20261130-123707.log), [`mision_20261130-113708_r1.jsonl`](registros/telemetria/mision_20261130-113708_r1.jsonl) |
| Teclas y señales antes de arrancar | `SAFE_STOPPED:KEY_S` (11:51:57 UTC), `PANEL_STOP` antes de arrancar (11:55:04 UTC) y varios `SIGINT` (cierre con Ctrl+C) | [`ensayo_1_20261130-125130.log`](registros/ensayo_1_20261130-125130.log), [`ensayo_1_20261130-125453.log`](registros/ensayo_1_20261130-125453.log) |
| Suelo · PARADA desde el panel en marcha | Parada a 13,61 s. **Aplicada en 34,9 ms** | [`ensayo_1_20261130-124938.log`](registros/ensayo_1_20261130-124938.log), [`mision_20261130-114938_r1.jsonl`](registros/telemetria/mision_20261130-114938_r1.jsonl) |
| Suelo · ensayo 1, 3 rondas | R1 `OK` (`sin_residuo`, 0,996), ruta completada a 20,07 s, bahía limpia. R2 `INCIDENCIA` (0,443, sin clase), 20,10 s, acuse a las 11:59:27. R3 `INCIDENCIA` (`carton_papel`, 0,874), 20,02 s, acuse a las 12:01:29. La tecla R se ignoró (`R ignorada`) hasta acusar la incidencia | [`ensayo_1_20261130-125646.log`](registros/ensayo_1_20261130-125646.log), [`ensayos.csv`](registros/ensayos.csv) |
| Suelo · ensayo 2, PARADA con bahía en curso | Parada desde el panel a 30,13 s, con `INCIDENCIA` (0,549) ya tomada. Valor de parada aplicada **no registrado** (vacío en telemetría) | [`ensayo_2_20261130-130612.log`](registros/ensayo_2_20261130-130612.log), [`mision_20261130-120612_r1.jsonl`](registros/telemetria/mision_20261130-120612_r1.jsonl) |
| Suelo · ensayo 2, estados completos | `MOVING` → `OBSTACLE_HOLD` (12:07:46,8) → `STATION_BY_OBSTACLE` (12:07:49,8) → `INSPECTING` → `INCIDENCIA` `vidrio` (0,758). La API corrige a «botella de plástico». Espera en la bahía 3,03 s; misión completa a 23,76 s; acuse a las 12:08:17 | [`ensayo_2_20261130-130722.log`](registros/ensayo_2_20261130-130722.log), [`mision_20261130-120722_r1.jsonl`](registros/telemetria/mision_20261130-120722_r1.jsonl) |
| Arranque cancelado al cerrar | `SIGINT` sin arrancar, commit `a922348` (última fila del CSV) | [`ensayo_2_20261130-131927.log`](registros/ensayo_2_20261130-131927.log) |
| Log vacío | `ensayo_0_20261130-122913.log` tiene 0 bytes y no tiene fila en el CSV. Ver anomalías | [`ensayo_0_20261130-122913.log`](registros/ensayo_0_20261130-122913.log) |

Resumen en tabla: [`tabla_ensayos.md`](tabla_ensayos.md).

**Ultrasonido:** el log registra muchas lecturas `INVALID` (`ULTRASONIDO SIN LECTURA VÁLIDA`), y la telemetría tiene 370 muestras `INVALID`. En el ensayo 2 (130722) hay lecturas `FRESH` de 33,9 cm (12:07:39,4 UTC) y 31,63 cm (12:07:40,3 UTC), entre otras. **No aparece ninguna lectura de 31,9 cm** en el paquete. Las de 31,91–31,95 cm `VALID` (caja a ~30 cm) se observaron en la terminal (ver sección anterior).

**Velocidad:** en todos los registros de la mañana la velocidad máxima es 0,3 (30 %). En la tarde se usó 0,6 con un cambio local temporal (ver «Tarde»).

## Observado en la terminal (sin archivo en el paquete)

Datos pegados por el responsable durante la sesión. No hay registros en el paquete que los respalden.

- **Ultrasonido:** lecturas de 31,91–31,95 cm `VALID` con una caja a unos 30 cm.
- **Panel en el móvil:** tras el modo avión, el móvil quedó en otra Wi-Fi y no cargaba el panel.
- **403:** al recargar la página sin la clave se obtiene un 403. La página quita la clave de la barra de direcciones.
- **Motores:** probados por separado, P12/D5 y P13/D4 giran. Probados juntos, giran en el mismo sentido. Prueba hecha en el aire y en el suelo.
- **Tracción en moqueta:** una rueda patinaba; se añadió peso de monedas sobre las ruedas traseras.
- **pinctrl tras reiniciar:** GPIO5 `lo`, GPIO23 y GPIO24 `none`.

## IA local (latencias)

Son las 7 decisiones con foto de los ensayos (CSV, columna `local_latency_ms`): mediana **113,2 ms**, mínimo 92,1 ms, máximo 147,5 ms. Las decisiones fueron `INCIDENCIA` en 6 casos (4 sin clase; `carton_papel` y `vidrio` en los otros 2) y `OK` en 1 (`sin_residuo`).

## IA externa (API Gemini)

Modelo `gemini-3.5-flash-lite`. Estado `AVAILABLE` en las 5 llamadas, con `reason` = `OK`. El paquete no contiene claves. Las observaciones son un resumen del campo `report` de [`informes_api.jsonl`](registros/informes_api.jsonl).

| Hora UTC | Ensayo · ronda | Decisión local | Latencia | Riesgo | Observación | Distancia |
| --- | --- | --- | --- | --- | --- | --- |
| 11:57:34 | ensayo 1 · R1 | `OK` (1,00, `sin_residuo`) | 1 869,5 ms | bajo | Residuo pequeño alargado marrón oscuro sobre superficie verde. **Contradice en parte** «sin_residuo» | 62,2 cm |
| 11:58:30 | ensayo 1 · R2 | `INCIDENCIA` (0,44, sin clase) | 1 573,9 ms | bajo | Botella de plástico transparente y caja de cartón. Confirma residuo | 61,3 cm |
| 12:00:50 | ensayo 1 · R3 | `INCIDENCIA` (0,87, `carton_papel`) | 1 638,0 ms | bajo | Caja de cartón blanca. Confirma `carton_papel` | 50,9 cm |
| 12:07:02 | ensayo 2 · 130612 | `INCIDENCIA` (0,55, sin clase) | 1 386,1 ms | bajo | Botella de plástico tumbada sobre moqueta. Confirma incidencia | 140,7 cm |
| 12:07:54 | ensayo 2 · 130722 | `INCIDENCIA` (0,76, `vidrio`) | 2 061,2 ms | medio | Botella de **plástico**, no vidrio. **Contradice** la clase local | 24,0 cm |

Los 11 SHA-256 de imagen registrados (6 en `incidencias.jsonl` y 5 en `informes_api.jsonl`) coinciden con los ficheros de `capturas/mision/` del 30 nov en el paquete.

## Incidente de seguridad (ensayo de pérdida de enlace, 11:28 UTC)

**Qué pasó:** en el ensayo 0 con el supervisor activo, el enlace con el panel se perdió. La telemetría confirma que el software paró las ruedas en 1,7 ms. Después, según el responsable, una rueda (motor de P13/D4) **giró sola hacia atrás** y se paró con el interruptor de la HAT. Ese giro no aparece en ningún registro del paquete.

**Cronología** (UTC, de [`ensayo_0_20261130-122820.log`](registros/ensayo_0_20261130-122820.log) y [`mision_20261130-112820_r1.jsonl`](registros/telemetria/mision_20261130-112820_r1.jsonl)):

| Hora | Evento |
| --- | --- |
| 11:28:23,725 | `START_ACCEPTED`. Supervisor activo |
| 11:28:25,758 | `MOVING` (crucero 0,3, `PATH_CLEAR`) |
| 11:28:27,615 | `LINK_LOST`: latido del panel con 1,03 s de antigüedad. Se pide la parada |
| 11:28:27,617 | Parada aplicada en **1,7 ms**: HOLD, velocidad 0,0 |
| 11:28:27,618 | `SAFE_STOPPED:STOPPED:LINK_LOST` |
| 11:28:28,122 | Sensor de distancia en `STALE` |
| 11:28:53,615 | Última muestra del registro: HOLD, velocidad 0,0 |
| (sin hora) | Una rueda gira sola hacia atrás y se para con el interruptor de la HAT. Relato del responsable; sin registro |

**Anomalías asociadas (no verificadas como causa):**
- El log `122820` **no tiene resumen final** de la misión, que sí tienen los demás ensayos.
- El log `122913` (siguiente, 12:29 Madrid) está **vacío**.
- En el CSV, el recuento directo de la línea 6 da **225 bytes NUL** (antes se anotaron 340). Falta la fila de 122820. El log de ese ensayo contiene además 1623 bytes NUL.
- Estos tres datos pueden indicar un corte abrupto del proceso o del sistema. El paquete no tiene `journalctl` ni `uptime`, así que es una hipótesis.

**Hipótesis del responsable** (sin datos en el paquete): el supervisor mantiene el MCU de la HAT en reset (GPIO5 a nivel bajo) y los pines de dirección quedan configurados como salida. El PWM queda flotando. Tras reiniciar, `pinctrl` mostró GPIO5 `lo` y GPIO23/24 `none` (observado en la terminal, ver sección anterior). La salida no está en el paquete.

**Medidas tomadas:**
1. Supervisor desactivado (`systemctl disable --now`, según el responsable). El primer aviso «sin supervisor externo» aparece a las 11:35:25 UTC. La hora exacta de la desactivación no consta.
2. Ensayo de pérdida de enlace sin supervisor (11:40:29 UTC): parada en 1,0 ms tras un latido de 1,03 s. No reanudó (ver tabla de resultados).
3. Pendiente: confirmar la causa con `pinctrl` y revisar el registro del sistema de la Pi, repetir el ensayo con la rueda levantada y con vídeo. Hasta entonces, **no** usar la parada de enlace sin supervisor como garantía de seguridad.

## Pruebas no registradas en el paquete (relato del responsable)

- Ensayo en suelo con un solo motor avanzando. Motores probados por separado y juntos (funcionan). La rueda patinaba en moqueta y se añadió peso. No hay logs de esas pruebas; el detalle observado en la terminal está en la sección anterior.
- Problemas de red del móvil: otra Wi-Fi tras el modo avión y un 403 al recargar sin la clave. En los logs solo aparecen `Panel web: error en una petición` y trazas `ConnectionResetError`, y el paquete no contiene ningún 403. Ambos se observaron en la terminal (ver sección anterior).

## Ruido en los registros (no es fallo del robot)

- `BATTERY_LOW:0.0` tras el reset del MCU y `BATTERY_LOW:6.8x` esporádicos.
- Trazas `ConnectionResetError` y `Panel web: error` del navegador del móvil.
- Avisos `ULTRASONIDO SIN LECTURA VÁLIDA` con el robot esperando parado.

## Qué falta del H3

1. Dos rondas más a 60 cm. No hay registros a 60 cm en el paquete; el «60 cm» de la salida no está verificado.
2. Bloque 6: IA sin Internet (P04).
3. Fallo de API controlado (sin conexión o sin clave).
4. Vídeo de la parada y del incidente de la rueda.
5. Repetir el ensayo de pérdida de enlace sin supervisor con la causa aclarada.

## Correcciones a la guía (pendientes, no aplicadas en este cambio)

Se aplicarán en [`SESION_ROBOT_H3.md`](../../SESION_ROBOT_H3.md) cuando se autorice:
- El supervisor está desactivado en esta sesión. La guía debe indicar qué pasos se saltan y qué parada queda como única garantía.
- Los nombres de `ensayo_*.log` usan hora de Madrid, mientras que los contenidos van en UTC.
- Un fallo de escritura en el CSV puede dejar una fila a ceros. Comprobar `ensayos.csv` tras cada ensayo.

## Anomalías de datos y exclusiones

- **Excluidos** por fecha: `datos/mision_banco_1.log`, `datos/parada_*.log`, `datos/verificacion_servo.json`, `bench_stop_20261124-*.txt`, `mediciones_2026-11-24.csv`, `capturas/mision/mision-20261124*.jpg` y `home/admin/.../20261124-190006-sistema/`. Son del 24 nov.
- **Incidencias:** el archivo mixto `incidencias.jsonl` no se incluye en esta selección.
- **CSV:** falta la fila de 122820 (ver incidente). En `tabla_ensayos.md` esa línea aparece como fila de guiones, y su resumen cuenta 19 rondas (son 18 reales) y 17 ensayos con log no vacío.
- **Fotos:** 21 del 30 nov, 3 por ronda con decisión local. El responsable ha autorizado publicarlas aunque aparezcan personas.

## Tarde (16:30–17:40)

Horas de Madrid; los registros de la Pi están en UTC (Madrid = UTC + 1 h). Los registros de la tarde no están en el paquete: estos datos proceden de la terminal y del vídeo, tal como se anotaron.

**Cambio local temporal en la Pi.** Para permitir `--velocidad 0,6` se aplicó un cambio local con `sed` que fija MAX_SPEED a 0,60. Es **temporal**: hay que sustituirlo por la versión del repo (`--velocidad` hasta 0,70 con umbral automático). Antes del próximo `git pull`, ejecutar `git checkout -- src/robotica/autonomy.py src/robotica/mission_cli.py`.

**Calibración de la dirección** (servo P1 invertido):
- Offset −4 y −2: el robot va hacia la derecha.
- Offset 0: algo hacia la derecha.
- Offset +2: casi recto.
- Fijado `SERVO_ARGS` con `--offset-direccion 2 --servo-verificado` en `datos/sesion.env`.
- A 60 %, el robot sigue tendiendo a la derecha.

**Ensayos a 60 %**, umbral 45 cm, salida de ~100 cm, caja de cartón:

| Hora | Prueba | Resultado | Lat. IA local | Lat. API |
| --- | --- | --- | --- | --- |
| 16:34 | botella + caja | `OBSTACLE_HOLD` 1,7 s; `STATION` 4,8 s; `INCIDENCIA` `UNCERTAIN` 0,549 | 110,5 ms | 2 483,7 ms |
| 16:37 | botella + caja | `INCIDENCIA` `otros_residuos` 0,882 (Gemini: botella de plástico) | 109,7 ms | 1 379,5 ms |
| 16:38 | caja | `INCIDENCIA` `carton_papel` 0,725 | 103,2 ms | 2 860,9 ms |
| 16:39 | sin caja, hacia pared | Ultrasonido `INVALID` intermitente → `STATION_NOT_REACHED` a 30 s, sin inspección | — | — |
| 16:43 | pared sola | No arrancó (sin 2 s de vía libre válida). Parada desde el panel 36,5 ms | — | — |

**Serie grabada 17:29–17:33:**

| # | Decisión local | Lat. IA local | Lat. API | Observación |
| --- | --- | --- | --- | --- |
| 1 | `vidrio` 0,762 | 131 ms | 1 967 ms | Riesgo medio. Gemini: botella de plástico |
| 2 | `carton_papel` 0,709 | 101,9 ms | 2 231 ms | — |
| 3 | `UNCERTAIN` 0,654 | 97,7 ms | 3 274,5 ms | Gemini: no se aprecia residuo; posible falsa alarma |

Paradas desde el panel: 5,0 / 58,1 / 86,4 ms.

**P04 sin Internet** (datos del vídeo):

| Caso | Situación | Decisión local | Latencia (mediana) |
| --- | --- | --- | --- |
| 1 | Suelo limpio | `INCIDENCIA` `carton_papel` 0,363 | 20,7 ms |
| 2 | Residuo | `INCIDENCIA` `vidrio` 0,707 | 21,7 ms |
| 3 | Dudoso | `INCIDENCIA` `carton_papel` 0,824 | 21,7 ms |

Al restaurar la red, «ping sigue fallando» durante unos segundos.

**API real y timeout** (`prueba_api.sh`):
- API real: `AVAILABLE` 1 313,9 ms, riesgo bajo, con distancia del ultrasonido de 168,7 cm.
- Timeout forzado: `UNAVAILABLE` / `TIMEOUT` en 73,8 ms.

## Vídeo de entrega

- Duración: 8:57. La entrega pide 4–6 min.
- Mapa por minutos (±10 s):

| Tramo | Contenido |
| --- | --- |
| 0:00–0:40 | Panel |
| 0:40–1:50 | Ensayo 1 |
| 2:00–3:10 | Ensayo 2 |
| 3:20–5:00 | Ensayo 3 |
| 5:10–5:40 | Parada segura (58 ms) |
| 5:50–6:05 | Pérdida de conexión |
| 6:10–7:40 | P04 |
| 7:50–8:50 | API real y timeout |

- El vídeo no se sube a Git (está en el campus).

## Pendiente / lecciones

- Registros de la tarde no empaquetados: re-ejecutar `recoger_evidencias.sh`.
- Los registros enlazados de la mañana están disponibles. Las fotos quedan fuera de esta copia.
- Revertir el cambio local de MAX_SPEED (ver «Tarde») antes del próximo `git pull`.
- Falsos positivos de la IA (cartón; suelo limpio con baja confianza): reentrenar con fotos reales.
- Ultrasonido: lecturas `INVALID` intermitentes con paredes.
- Supervisor: pulso de reset pendiente de validar en banco.
