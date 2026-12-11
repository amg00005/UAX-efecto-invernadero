# Guion del reto · 17 de diciembre (H4, misión en línea)

Turno de unos **20 minutos** con **dos intentos** (ficha del reto: `docs/reto_final.md` y `docs/hitos/H4.md` del repo de clase; 18:30–20:30). Se demuestra la misión común en el robot real: pista de 2–2,5 m con curva suave, parada ante el bloque y reanudación cuando el docente lo retira, bahía por marca transversal, fotos y distancia del ultrasonido, IA local `OK`/`INCIDENCIA` sin Internet, informe de la API externa con imagen y texto, panel en el móvil con `INICIO`/`PARADA` y parada segura al perder el enlace.

Comandos comprobados contra el código el 10-dic (`scripts/ensayo_mision.sh`, `mission_cli.py`, `mission_runner.py`). Lo no medido en el robot se marca **POR MEDIR**; lo que el equipo aún tiene que decidir, **POR_DECIDIR**.

**Datos fijos del modo línea** (código): `--linea` lanza `--modo linea --duracion-s 60 --exigir-estacion --modelo-dir models/actual --servo-verificado` con la calibración `calibracion_grises.json` y `--grises A0,A1,A2`; velocidad 0,30 (la de `--linea-velocidad` no puede pasar de 0,30; tope absoluto 0,60). Latido del panel cada 250 ms; sin latido más de **0,5 s** → `STOPPED:LINK_LOST` enclavado. API: timeout 10 s y reintento cada 15 s durante 10 min con la misma foto y distancia. Una parada enclavada no se reanuda sola.

## Roles (propuesta; confirmar el 15-dic)

| Rol | Qué hace | Quién |
|---|---|---|
| Operador | Terminal SSH de la Pi: lanza, `s` en la lista, Ctrl+C **una vez** al acabar. No escribe nada más durante la misión (espacio, P o S paran el robot) | POR_DECIDIR |
| Seguridad | Mano en el interruptor de la HAT **siempre** que haya motores; corta si algo se mueve sin orden | POR_DECIDIR |
| Supervisor del panel | Móvil con el panel en primer plano; `INICIO`, `PARADA`, corta su Wi-Fi en la prueba de enlace | POR_DECIDIR |
| Presentación | Explica cada momento (frases de abajo) y vigila el reloj | POR_DECIDIR |
| Vídeo | Graba en horizontal robot + panel; dice en voz alta intento y hora al empezar | POR_DECIDIR |

## Antes del turno (fuera de los 20 min, ≈30 min)

- [ ] Pi encendida en la red del aula; `git log --oneline -1` (commit congelado, anotar) y `date` correcta.
- [ ] `sh scripts/preparar_sesion.sh --sin-red --persona NOMBRE` (sin `--sin-red`, la falta de Internet da fallo y sale con código 1): todo ✔ salvo, como mucho, la API. `sh scripts/check_sesion.sh`: sin FALLO.
- [ ] Supervisor encendido y rearmado (regla vigente del 10-dic, [GUIA §11](../GUIA_PRUEBAS_H4.md#11-supervisor-y-servicios-de-arranque-validación-en-banco-obligatoria-antes-del-suelo)): `sudo env UAX_RUN_GROUP=admin /usr/local/lib/uax-robot/uax-supervisor.sh --rearmar --confirmado-por NOMBRE`. Si §11 **no** pasó, ver «Sin supervisor» al final.
- [ ] Batería medida (anotar V). Requisito operativo propuesto: superior a 7,6 V, **POR MEDIR/confirmar**.
- [ ] Pista montada como en [GUIA §13](../GUIA_PRUEBAS_H4.md#13-modo-línea-en-suelo-sonda-previos-e-intentos): marca de bahía de papel higiénico doblado (3–4 capas) centrada en la línea, fondo del ultrasonido a menos de 3 m y a más de ~80 cm de la bahía.
- [ ] Calibración de grises hecha **en esta pista** (procedimiento de GUIA §13.2) y sonda pasada (§13.3).
- [ ] IA local sin Internet (dos casos): `sh scripts/p04_sin_internet.sh --persona NOMBRE` **desde el teclado y la pantalla de la Pi**, no por SSH sobre Wi-Fi. Guardar `datos/p04/` para enseñarlo en el turno (paso 17:00).
- [ ] Móvil del supervisor en la misma Wi-Fi que la Pi, brillo alto, bloqueo de pantalla desactivado.

## Minuto a minuto (≈20 min)

| Min | Qué | Comando o acción | Qué decir |
|---|---|---|---|
| 0:00 | Presentación y montaje | Robot en la marca de salida, centrado sobre la línea. Seguridad con la mano en el interruptor | «PiCar-X con grises, ultrasonido D2:D3 y cámara. Sigue la línea, para ante el bloque, inspecciona en la bahía con IA local y pide un informe a la API. El móvil solo pide INICIO y PARADA; nunca manda motores.» |
| 1:30 | Comprobación de calibración (sin motores) | `sh scripts/probar_linea.sh --calibracion calibracion_grises.json --cableado-verificado --duracion-s 30` y mover el robot a mano: moqueta → línea → curva → marca | «Leemos los grises sin motores: SUELO, LINEA y MARCA se distinguen.» Si no se distinguen: ver «Fallos». |
| 3:00 | Intento 1: lanzar y abrir el panel | `sh scripts/ensayo_mision.sh --linea --intento 1 --api --persona NOMBRE` → `s`. Abrir en el móvil la URL que imprime (`?clave=…`; no enseñarla en el vídeo) | «El panel muestra estado, hora, distancia con su hora y calidad, decisión local, resultado externo y conexión; se actualiza cada 0,5 s.» Esperar CONECTADO. |
| 4:00 | `INICIO` | Pulsar INICIO en el móvil | «Arranca solo tras ver la vía libre 2 s. A partir de aquí nadie lo teleopera.» |
| 4:10 | Seguimiento y curva | — | «Control PD con los tres sensores; si pierde la línea más de 0,5 s se bloquea y no busca girando.» |
| ≈4:30 | Bloque | El docente pone el bloque; el robot para; el docente lo retira | «Para por el ultrasonido (umbral de software 25 cm a 0,30). Reanuda tras 2 s de vía libre.» |
| ≈5:30 | Bahía | El robot para sobre la marca | «Los tres sensores ven la marca 0,3 s: bahía. Fotos de la cámara, lectura nueva del ultrasonido con motores parados y decisión local en la Pi.» Señalar en el panel `OK`/`INCIDENCIA`, latencia y estado final (`BAHÍA LIMPIA` o `INCIDENCIA ABIERTA`). |
| ≈6:00 | API externa | Esperar el informe en el panel (una solicitud por foto válida) | «Imagen y texto con la distancia del sensor y el estado local; respuesta `observacion`/`riesgo`/`recomendacion`. Solo se muestra: no puede mover el robot.» |
| ≈7:00 | Cierre del intento 1 | Ctrl+C **una vez** en la terminal. Medir con cinta la parada ante el bloque: `sh scripts/mediciones.sh anotar --ensayo distancia_frenado --valor <cm> --persona NOMBRE` | — |
| 8:00 | Recolocar | Robot a la salida. Si quedó `stop.latch` (parada enclavada): rearmar (comando de «Antes del turno») | — |
| 9:00 | Intento 2 | `sh scripts/ensayo_mision.sh --linea --intento 2 --api --persona NOMBRE`, mismo guion que el intento 1 | Repetir solo lo que el docente pida. |
| 13:00 | PARADA remota (fuera de los intentos) | `sh scripts/ensayo_mision.sh --linea --ensayo demo-parada --persona NOMBRE` → INICIO → con el robot en marcha, **PARADA** en el móvil | «PARADA se aplica en el acto, queda enclavada y un INICIO posterior se rechaza hasta rearmar.» Ctrl+C, rearmar. |
| 15:00 | Pérdida de enlace (fuera de los intentos) | `sh scripts/ensayo_mision.sh --linea --ensayo demo-enlace --persona NOMBRE` → INICIO → con el robot en marcha, **quitar el Wi-Fi del móvil** | «Sin latido más de 0,5 s: `ENLACE PERDIDO`, motores a 0 y parada enclavada aunque vuelva el Wi-Fi. Requisito: ≤2 s.» Medir en el vídeo y anotar `sh scripts/mediciones.sh anotar --ensayo perdida_enlace --valor <ms> --persona NOMBRE`. Ctrl+C, rearmar. |
| 17:00 | IA local sin Internet | Enseñar `datos/p04/resumen.md` (dos casos con resultado y latencia, sin ruta por defecto) | «El modelo MobileNetV2 int8 está en la Pi (`models/actual`); la misión decide sin red. La API es un añadido informativo.» |
| 18:30 | Parada local | Mostrar espacio/P/S en la terminal y el interruptor de la HAT (sin motores si no da tiempo) | «Paradas locales: teclado, botón USR si está activo, supervisor externo e interruptor físico.» |
| 19:30 | Fin | Ctrl+C si queda algo abierto; `sudo poweroff` solo al final del día | — |

**POR_DECIDIR con el docente al empezar el turno:**
- Si quiere ver `PARADA` y la pérdida de enlace **dentro** de un intento. Si es así, el intento termina en `STOPPED:PANEL` o `STOPPED:LINK_LOST` (estado seguro, no `MISSION_COMPLETE`): hacerlo en el intento 2 y solo si el 1 salió completo.
- El orden «sin Internet → con Internet» de la misión común. La misión manda la API justo tras la inspección; `p04_sin_internet.sh --mision` corta Internet pero rechaza `--api-externa` salvo con fallo forzado. Opciones: (a) IA sin Internet con `p04` (paso 17:00) e intentos con Internet; (b) cortar Internet en el router durante el intento y restaurarlo: la API falla (`API_NO_DISPONIBLE`), reintenta cada 15 s y llega al volver la red, siempre que la misión siga abierta. La (b) no se ha ensayado: **POR MEDIR**.

## Qué hacer en cada fallo

En todos: el robot ya está parado y enclavado. **Primero** Seguridad confirma que no se mueve; **después** Ctrl+C una vez, se lee el motivo en el panel o en el log (`datos/ensayos/ensayo_intentoN_*.log`), se rearma si hay `stop.latch` y se recoloca.

| Motivo en el panel o el log | Qué significa | Qué hacer | Qué decir |
|---|---|---|---|
| `BLOCKED:LINE_LOST_TIMEOUT` o `BLOCKED:LINE_NOT_SEEN_TIMEOUT` | Más de 0,5 s sin ver la línea | Mirar dónde salió (¿curva?, ¿moqueta más clara?). Sonda 30 s en ese tramo. No cambiar kp/kd en el turno salvo valores ya probados en los previos | «Ha perdido la línea y se ha bloqueado: es la conducta segura de diseño, no busca girando.» |
| `BLOCKED:STATION_GATE_STUCK` | Tres sensores en MARCA demasiado tiempo con la compuerta cerrada (patrulla) | No debería salir sin `--patrulla`: revisar los args extra | — |
| `STATION_NOT_REACHED` | Se agotaron los 60 s sin bahía (`--exigir-estacion`): no inspecciona | Sonda sobre la marca: ¿los tres sensores leen MARCA? Marca de 3–4 capas, centrada, ≥15 cm en el sentido de la marcha | «No ha reconocido la bahía en 60 s y se ha detenido sin inspeccionar, como exige la configuración.» |
| `API_NO_DISPONIBLE` (`TIMEOUT`, `UNAVAILABLE`) | La API falló; la decisión local se conserva | **No** pulsar Ctrl+C enseguida: reintenta cada 15 s durante 10 min mientras la misión siga abierta. Comprobar Internet de la Pi. Si falla para todos, el docente repite la subprueba | «Timeout de 10 s; el panel muestra API_NO_DISPONIBLE y la decisión local no cambia.» |
| `STOPPED:LINK_LOST` (no planificado) | El móvil dejó de mandar latido > 0,5 s | Móvil en primer plano, misma Wi-Fi, pantalla sin bloquear. Ctrl+C, rearmar, relanzar | «Pérdida de enlace: parada segura enclavada.» |
| `SENSOR_TIMEOUT` | Lectura de ultrasonido o grises colgada > 0,3 s | Revisar cables D2/D3 y A0–A2; relanzar | — |
| `SUPERVISOR_NOT_READY` | Supervisor no listo o `stop.latch` sin rearmar | Rearmar (comando de «Antes del turno») | — |
| Puerto 8080 ocupado | Otra misión abierta | `pkill -f mission_cli` y relanzar | — |
| `LOCAL_MODEL_NOT_LOADABLE` | Sin modelo o sin `UAX_PYTHON` | `ls models/actual`, `grep UAX_PYTHON datos/sesion.env` | — |
| Algo se mueve sin orden | — | **Interruptor de la HAT.** No repetir hasta saber la causa | — |

Si el intento 1 falla, el intento 2 se lanza igual (`--intento 2`) tras recolocar; no se repite el número.

## Sin supervisor (solo si GUIA §11 no pasó)

Añadir a cada comando de `ensayo_mision.sh`: `--sin-supervisor-confirmado -- --sin-supervisor-autorizado-por NOMBRE` (el script imprime el aviso grande). Decirlo al docente: si el proceso Python muere, solo para el interruptor de la HAT.

## Extra opcional: búsqueda autónoma

Solo si sobra tiempo, el docente lo pide y el banco 7.A de la [GUIA](../GUIA_PRUEBAS_H4.md#7a-banco-obligatorio-ruedas-en-el-aire) está superado (sin él la búsqueda en suelo está **bloqueada**). Zona despejada distinta de la pista; app de incidencias (`sh scripts/app_incidencias.sh --host 0.0.0.0`) y el comando base `$BUSQ` de GUIA §7.0. No forma parte de los intentos ni de la puntuación de la misión común.

## Al terminar

- `python3 tools/comparar_ensayos.py --solo reales --salida comparacion.md` (sin simulados ni patrullas).
- `sh scripts/mediciones.sh resumen` y `sh scripts/recoger_evidencias.sh empaquetar --nombre reto-h4`.
- Logs de los dos intentos: `datos/ensayos/ensayo_intento1_*.log` y `ensayo_intento2_*.log`; informe de cada misión en `datos/misiones/<id>/`.
- Antes de compartir: `grep -rl "clave=" datos/` y redactar (SESION_ROBOT_H4 §6.1). No declarar superado nada que no se haya medido.
