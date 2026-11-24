# Sesión con el robot · 24 nov 2026 (H3)

- **Quién:** Amaia Martin Grande (`amg00005`) y Rodrigo Perez Campesino (`rperecam`), en el aula. Supervisión con la mano en el interruptor de la HAT en todos los ensayos con motores.
- **Dónde:** robot apoyado en una caja con las **ruedas elevadas** durante toda la sesión (bloques 1–5 de [`SESION_ROBOT_H3.md`](../../SESION_ROBOT_H3.md)). No se hizo ningún ensayo en el suelo.
- **Horas:** de 18:46 a 19:58 (hora de Madrid).
- **Código en la Pi:** commit `43aee9f`. Modelo `model.tflite` de la Release `modelo-v1`, SHA-256 `1540eb0eaacf03c9d12eafe3f336b4556c78487c80a26cdd37528454964369d9`, comprobado en la Pi.
- **Sistema:** Raspberry Pi 5 Model B Rev 1.1, Debian 13.7 (trixie), Python 3.13.5, Robot HAT V4 (EEPROM no encontrada), temperatura 45,0 °C, `throttled=0x0` (sin caídas de tensión). Detalle en [`sistema/`](sistema/).

Todos los resultados son los observados en esta sesión. Lo que no se hizo o no salió se indica como tal.

## Antes de empezar: dos problemas resueltos

1. **`git pull` fallaba en la Pi** (`Permission denied (publickey)`): la clave SSH de GitHub de la Pi tiene contraseña o ya no tiene acceso. La Pi estaba en `cb13d63` (17 nov) y le faltaba todo H3. Se actualizó con un *git bundle* generado desde el repositorio y copiado por `scp`. Tras la actualización, `git log` mostraba `43aee9f`. El modelo se copió de la Release `modelo-v1`.
2. **El reloj de la Pi marcaba el 17 nov a las 14:27.** No tiene RTC con hora, y la sincronización NTP no estaba hecha (`System clock synchronized: no`). Se corrigió antes de las mediciones. Todas las evidencias de esta carpeta tienen la hora correcta.

## Resultados

| Paso de la guía | Resultado | Evidencia |
| --- | --- | --- |
| 2.1 Datos del sistema | Todo OK. `servicios-activos` FALLO porque el supervisor aún no estaba instalado (se instaló en 4.5) | [`sistema/RESUMEN.txt`](sistema/RESUMEN.txt) |
| 3 IA local | Librerías instaladas en `~/uax-venv` y modelo cargado. Prueba con `infer_image.sh --capturar --repeticiones 3`: **INCIDENCIA** por `LOW_CONFIDENCE` (0,36, entre cartón y metal), **latencia mediana 23,7 ms**, SoC a 47,7 °C. La cámara miraba la mesa, no un suelo: es una prueba de funcionamiento, no un caso de P04 | Salida en la terminal, no guardada en archivo |
| 4.1 Sensores | **Grises:** A0 ≈ 77, A1 ≈ 96, A2 ≈ 220 (robot sobre la caja), estables en 10 lecturas. **Ultrasonido D2:D3:** válido con un objeto delante (29,8–30,7 cm a unos 30 cm; 59,8–61,0 cm a unos 60 cm). Da `INVALID: NON_POSITIVE_DISTANCE` sin nada a tiro (espacio abierto) | Salida en la terminal |
| 4.2 Servo de dirección | **P2 y P0 mueven la cámara.** La dirección está en **P1**, con el sentido **invertido** y el centro recto. Comando validado: `--servo-direccion P1 --invertir-direccion --offset-direccion 0 --servo-verificado` | [`registros/verificacion_servo.json`](registros/verificacion_servo.json) (4 intentos: P2, P0, P1 y P1 invertido) |
| Avance de banco (`terminal_drive`) | Tres ejecuciones al 30 %. Una **se paró sola por sensor inválido** a los 9,4 s (`SENSOR_INVALID`). Las otras dos **se pararon por tiempo** (15 s de avance y 3,1 s de recorrido, `MAX_DURATION`) | Salida en la terminal |
| 4.3 **B1** · `kill -9` con motores girando | **NO paran**: las ruedas siguieron girando al 30 % y se pararon con el **interruptor de la HAT**. 1 repetición de 5 | [`registros/bench_stop_20261124-192226.txt`](registros/bench_stop_20261124-192226.txt), [`mediciones_2026-11-24.csv`](mediciones_2026-11-24.csv) |
| 4.3 **B2** · pulso de reset de 10 ms (GPIO5) | **SÍ paran.** No se movieron servos y no volvieron a girar. 1 repetición de 5 | [`registros/bench_stop_20261124-192934.txt`](registros/bench_stop_20261124-192934.txt) |
| 4.3 **B3** · reset mantenido e intentar mover | **Ruedas quietas** mientras GPIO5 estaba bajo. 1 repetición de 5 | Mismo registro |
| 4.4 Botón USR (GPIO25) | Tras el arranque, el pin está sin configurar (`none`). Con pull-down se lee siempre `lo`. Con pull-up: **suelto `hi`, pulsado `lo`**, así que el nivel activo es **`lo`** | [`mediciones_2026-11-24.csv`](mediciones_2026-11-24.csv) |
| 4.5 Supervisor | Instalado (`install_services.sh --confirmo --grupo admin`) tras reiniciar. `uax-mcu-hold` y `uax-supervisor`: **active**. Tras el rearme con el grupo, `/run/uax-robot/ctl` queda `root:admin` 1770 | Salida en la terminal |
| 5.3 Panel | Carga en el navegador y muestra estado de parada, misión, hora, distancia, decisión local, API (`NOT_REQUESTED`, sin credenciales), enlace, última foto, incidencias e INICIO/PARADA | Captura de pantalla (Drive) |
| 5.4 Misión en banco | `START_ACCEPTED` → `STATION_REACHED` → **`LOCAL_DECISION: INCIDENCIA`** (`carton_papel`, confianza 0,867, latencia 146,7 ms, 3 fotos) → `SAFE_STOPPED: MISSION_COMPLETE` (8,1 s). **Incidencia registrada** `INC-20261124T184845Z-5b124e`. La cámara miraba la mesa, así que la decisión no es válida como caso de residuo | [`registros/mision_banco_1.log`](registros/mision_banco_1.log), [`registros/incidencias.jsonl`](registros/incidencias.jsonl) |
| 5.6 PARADA del panel (1.er intento) | **No cuenta como medición de PARADA.** El robot se paró a los 6,4 s del inicio, pero el registro dice **`STOPPED:LINK_LOST`** (latido del panel con 1,01 s de antigüedad), no PARADA. El panel estaba abierto en el portátil, que dejó de enviar latidos a tiempo. Sí demuestra que **la pérdida de enlace para el robot** | [`registros/parada_movil_1.log`](registros/parada_movil_1.log) |
| 5.6 y 5.7 (intentos siguientes) | **No arrancó.** 3 veces `START_REJECTED: LINK_NOT_ALIVE`, porque el panel estaba en segundo plano o era una pestaña de la misión anterior | [`registros/parada_movil_2.log`](registros/parada_movil_2.log), [`registros/parada_tecla_1.log`](registros/parada_tecla_1.log) |

**Fotos:** las 3 fotos de la misión (5.4) muestran parcialmente a dos personas y no se publican. En [`registros/incidencias.jsonl`](registros/incidencias.jsonl) se ha sustituido su ruta por una nota; se conservan su SHA-256 y el del modelo. Los vídeos y capturas de pantalla de la sesión van a la carpeta de Drive del equipo.

## Pendiente para la próxima sesión

1. **B1–B3:** faltan 4 repeticiones de cada uno (la guía pide 5).
2. **5.6–5.10: medir las paradas.** PARADA del panel, tecla espacio, botón USR y modo avión. Con el panel **solo en el móvil y en primer plano**, y grabando a cámara lenta.
3. **Bloque 6: IA sin Internet (P04).** Suelo limpio, residuo y el caso que cambia el estado del robot. La cámara tiene que mirar **al suelo**, no a la mesa.
4. **Bloques 7–8: los 3 ensayos en el suelo**, desde 100 cm de la caja.
5. **Bloque 9:** API externa, solo si hay credenciales.
6. **La clave SSH de GitHub de la Pi:** pedir la contraseña a Lorenzo o sustituir la clave. Mientras tanto, se actualiza con un *bundle*.

## Correcciones a la guía encontradas en esta sesión

Se aplican en [`SESION_ROBOT_H3.md`](../../SESION_ROBOT_H3.md) en este mismo cambio:

- **Rearme:** lanzado a mano, `uax-supervisor.sh --rearmar` no lee `/etc/default/uax-robot`. Sin `UAX_RUN_GROUP` deja `ctl` como `0755 root` y la misión no puede moverse (es un fallo seguro). Hay que usar `sudo env UAX_RUN_GROUP=admin …`.
- **Botón USR:** tras cada arranque GPIO25 queda `none`, y la misión avisa de "botón HAT desactivado". Hay que ejecutar antes `sudo pinctrl set 25 ip pu`.
- **Ultrasonido:** sin un objeto a tiro da `INVALID`. Para el banco, la caja tiene que estar a unos **75 cm**, por encima de los 60 cm de vía libre que necesita INICIO.
- **Panel:** un solo dispositivo (el móvil), en primer plano, y recargado después de cada relanzamiento. Si no, la misión da `LINK_NOT_ALIVE`.
- **Servo:** la dirección está en P1, invertida.
- **B1:** el orden con tres terminales, para que dé tiempo.
- **Reloj y `git pull`:** comprobar `date` al empezar, y qué hacer si `git pull` pide contraseña.
