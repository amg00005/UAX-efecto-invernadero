# Guía de pruebas H4: todo lo nuevo, en el robot y en el PC

> **Cambio 14-dic:** ya NO se hacen pruebas con las ruedas en el aire. Donde esta guía diga «banco» o «ruedas en el aire», hacerlo en el suelo (robot en la pista, ≥ 1,5 m libres delante, una persona con la mano en el interruptor y otra lista para cogerlo), a velocidad baja. El apagado brusco de la Pi no se ensaya.


**Para:** estudiantes que van a trabajar con el robot PiCar-X, el portátil y los móviles.
**Base:** commit `55042b4` (en `main`): arreglos de seguridad de la búsqueda sobre `65c5b6c` (que incluye `d121893`: búsqueda con mapa, preflight, batería y vuelta a la salida). Cada comando, flag, puerto y valor por defecto se ha sacado del código o se ha comprobado con `--help` en el PC. Lo que aún no está comprobado en el robot se marca **POR VERIFICAR**.
> **RETO H4 (17-dic) = MODO LÍNEA.** El camino completo con comandos está en **§13** y en la hoja de una página [CHECKLIST_RETO_LINEA.md](CHECKLIST_RETO_LINEA.md). Código mínimo en la Pi: el último de `main` del 10-dic o posterior (`git log --oneline -1`). Las secciones 4-7 (mando, app, voz, búsqueda) son extras.

**Antes de empezar:** leed [SESION_ROBOT_H4.md](SESION_ROBOT_H4.md). Esa guía cubre la patrulla, la cámara, la odometría y la búsqueda básica (pasos 0 a 7). **Esta guía no repite esos pasos**: los enlaza. Aquí están las pruebas nuevas (mando, app de incidencias, voz, calibraciones nuevas, simuladores y las fases a-l de la búsqueda).

**Cómo usarla:** `- [ ]` marcad lo hecho. `____` y las tablas vacías se rellenan con lo medido, nunca con ejemplos. `AAAA-MM-DD` es la fecha de la sesión, `NOMBRE` es quien supervisa, `PX`/`PY` son los canales de cámara medidos (P0 o P2, según la calibración 1.5 de SESION). `<TOKEN>` y `<CLAVE>` son secretos: no se escriben en ningún fichero del repo, ni en capturas, ni en el grupo.

> **AVISO DE SEGURIDAD: el modo búsqueda en SUELO está BLOQUEADO.**
> - Los arreglos de seguridad **ya están en el código** (`55042b4`), pero **no están medidos en el robot**. El bloqueo se MANTIENE: no se mueve el robot en suelo en modo autónomo hasta completar el **banco obligatorio (§7.A)** con resultados correctos. Sin esas medidas no se autoriza movimiento autónomo en suelo (§7.B).
> - Riesgo residual (ningún arreglo de código lo cubre): si el proceso Python muere, el MCU de la HAT mantiene el último PWM, que puede ser marcha atrás. Sin supervisor validado (§11), **lo único que para el robot es el interruptor de la HAT**. Mano en el interruptor **siempre**.
> - Ninguna prueba de §7 se hace sin mano en el interruptor, ni con alguien dentro del radio de las ruedas.
> - **Guardia de motores de Codex (`scripts/guardia_motores.sh`): BLOQUEADA. No usarla, ni con ningún flag,** hasta su rediseño y el banco G1-G8 (ver `docs/INTEGRACION_CODEX_4.md`).
> - Hasta completar **7.A** (banco, incluido el veredicto 7.A.g), el suelo sigue bloqueado. Ninguna fase de §7.1 empieza antes.

---

## 0. Resumen de una página

### 0.1 Orden recomendado

| Bloque | Dónde | Qué | Tiempo estimado |
|---|---|---|---|
| 0 | Pi | Puesta a punto: git, supervisor y servicios (comprobar; instalar solo según §11) | 20 min |
| 1 | Pi | Preparación: paquetes, suite, secretos | 30 min |
| 2 | Pi | Calibraciones (servos, grises, velocidad, visión, zonas, audio, batería) | 100-130 min |
| 3 | PC | Simuladores (búsqueda, barrido, vuelta, batería simulada, mando, app) | 45-60 min (puede hacerlo otra persona a la vez) |
| 4 | Pi + móvil | Mando: ruedas en el aire, después suelo | 60 min |
| 5 | Pi + 3 móviles | App de incidencias: usuarios, permisos y mapa de búsqueda | 35 min |
| 6 | Pi | Voz en banco (incluye frases nuevas) | 20 min |
| 7.A | Pi | **Banco obligatorio** de la búsqueda (ruedas en el aire, a-h) | 60-90 min |
| 7.B | Pi + móvil | Búsqueda en suelo (solo tras 7.A, con `55042b4`), fases a-m | 3-4 h (repartidas en 2 bloques) |
| 8 | Consulta | Problemas típicos (códigos de error) | - |
| 9 | Pi | Evidencias | 20 min |
| 10 | Lectura | Límites conocidos (no prometer lo que no hay) | 5 min |
| 11 | Banco | Supervisor: validación **obligatoria** y queda siempre encendido (decisión 10-dic) | 40 min |
| 12 | Banco | Banco del modo línea L1-L8 (ruedas en el aire) | 10-30 min |
| 13 | Pi + pista | **Reto en modo línea**: calibración, sonda, previos 1-3, intentos 1-2, sin Internet, evidencias | 2-3 h |

**Reglas de orden:**
- El bloque 3 (PC) **antes** de tocar la búsqueda (7). Los simuladores no mueven nada.
- El bloque 2 (calibraciones) **antes** del 4 y del 7: el mando y la búsqueda piden los canales de cámara y el fichero de grises.
- Una sola cosa con la cámara a la vez: mando y búsqueda **no** pueden usarla al mismo tiempo. Antes de lanzar uno, parad el otro.
- Supervisor **encendido** tras pasar §11 (decisión 10-dic). Solo si §11 no pasa se trabaja sin supervisor, con `--sin-supervisor-autorizado-por NOMBRE` y mano en el interruptor.
- El **preflight** (§7.0) corre antes de armar en el robot real: un FALLO impide arrancar. No se salta con `--sin-preflight-autorizado-por` salvo decisión de quien supervisa, anotada.
- Orden: 3 (simuladores) → 7.A (banco) → 7.B (suelo). Sin 7.A completa, no se pasa a 7.B.

### 0.2 Puertos y hosts (verificados en el código)

| Servicio | Comando | Puerto | Host por defecto | Acceso desde móvil |
|---|---|---|---|---|
| Panel de la misión (SESION) | `mission.sh`, `busqueda.sh --panel` | 8080 | `127.0.0.1` (en la búsqueda) | `--panel-host 0.0.0.0` |
| Mando | `mando.sh` | 8090 | **`0.0.0.0`** (abre la LAN) | Sí, por defecto |
| App de incidencias | `app_incidencias.sh` | 8091 | **`127.0.0.1`** | Hay que pasar `--host 0.0.0.0` |

### 0.3 Puesta a punto en la Pi (bloque 0)

- [ ] **0.a** Ver los cambios locales (solo lectura): `cd ~/UAX-efecto-invernadero && git status --short`. Esperado: vacío. Si sale algo, avisad antes de seguir (no descartéis nada sin mirarlo).
- [ ] **0.c** Actualizar: `git pull` (si pide passphrase o da `Permission denied`: paso 1.3 de `SESION_ROBOT_H3.md`).
- [ ] **0.d** Comprobar el commit: `git log --oneline -3`. Debe ser el último de `main` del 10-dic o posterior. Si sale uno anterior, no sigáis. Resultado: ____
- [ ] **0.e** Hora correcta (la Pi no tiene RTC y en clase no hay NTP): `date`. Si no es la hora real: `sudo timedatectl set-ntp false && sudo date -s 'AAAA-MM-DD HH:MM:SS'`. `ensayo_mision.sh` se niega a arrancar con un año anterior a 2026.
- [ ] **0.f** Preparación: `sh scripts/preparar_sesion.sh --sin-red --persona NOMBRE` (en clase, sin Internet; sin `--sin-red` si hay red). Ofrece poner la hora a mano y compara el supervisor instalado con `deploy/supervisor/`: si sale FALLO «supervisor desactualizado», reinstalad con `sudo sh scripts/install_services.sh --confirmo --grupo admin --habilitar` (solo si §11 ya pasó). Esperado: «Todo listo». Resultado: ____

---

## 1. Preparación

### 1.1 Paquetes del sistema

Los dos primeros son necesarios para la voz (espeak-ng habla; `play` de sox hace el pitido). El tercero es la cámara. Los nombres de paquete son los estándar de Raspberry Pi OS; el repo no los documenta, así que comprobad la salida.

- [ ] **1.1.a** Instalar: `sudo apt update && sudo apt install -y espeak-ng sox python3-picamera2`
- [ ] **1.1.b** Comprobar binarios: `command -v espeak-ng && command -v play && echo OK-binarios`. Esperado: dos rutas y `OK-binarios`. Resultado: ____
- [ ] **1.1.c** Comprobar la cámara: `python3 -c "import picamera2; print('picamera2 OK')"`. Esperado: `picamera2 OK`. Resultado: ____
- [ ] **1.1.d** Comprobar la tarjeta de sonido (la HAT debe aparecer): `aplay -l`. Anotad el número de tarjeta y de dispositivo: ____

### 1.2 Suite de pruebas en la Pi (sin hardware)

- [ ] **1.2.a** `sh scripts/test.sh`. Debe acabar en `OK`. Resultado (últimas líneas): ____

Referencia del PC (Windows, Python 3.13, sin hardware): el mismo conjunto de `tests/` con `python -I -S -B -c "import sys,unittest;sys.path.insert(0,'src');unittest.main(module=None,argv=['x','discover','-s','tests','-t','tests','-p','test_*.py'])"` dio `Ran 2189 tests ... OK (skipped=128)` en unos 205 s. Los 128 omitidos son los que dependen de la plataforma.

### 1.3 Secretos (nunca en git)

Dónde van:
- **UAX_PANEL_TOKEN** (16 caracteres o más): lo lee el servicio desde `/etc/default/uax-robot` (0600, root) o desde el entorno de la terminal.
- **UAX_API_KEY** (clave de la API externa, opcional): solo en `/etc/default/uax-robot` o en el entorno.
- Los ficheros `datos/sesion.env`, `/etc/default/uax-robot` y cualquier URL con `?clave=` **no** se suben a git, ni al grupo, ni a capturas.

Para lanzar a mano (mando, búsqueda con `--panel`, app), pedid el token sin dejarlo en el historial de la terminal:

- [ ] **1.3.a** `read -rsp "UAX_PANEL_TOKEN: " UAX_PANEL_TOKEN; echo; export UAX_PANEL_TOKEN`
- [ ] **1.3.b** Comprobar la longitud sin mostrarlo: `printf '%s' "$UAX_PANEL_TOKEN" | wc -c`. Debe salir 16 o más. Resultado: ____
- [ ] **1.3.c** Comprobar solo los **nombres** de las variables definidas: `env | grep -o '^UAX_[A-Z_]*' | sort -u`. Esperado: `UAX_PANEL_TOKEN` (y `UAX_API_*` si hay API). Resultado: ____
- [ ] **1.3.d** Permisos del fichero del servicio (solo metadatos): `ls -l /etc/default/uax-robot`. Esperado: `-rw-------` root. Resultado: ____

Si la API no se va a usar, no defináis ninguna `UAX_API_*`: el juez decide con el modelo local (`API no configurada`).

### 1.4 Chequeo rápido de la visión y del modelo (opcional)

- [ ] **1.4.a** Si hay IA local: `UAX_PYTHON` apunta al venv (ver `SESION_ROBOT_H4.md`, paso 0.6). Sin venv, la búsqueda usa `python3` del sistema.

### 1.5 Comprobación previa de sesión (solo lectura)

- [ ] **1.5.a** Desde la raíz del repo en la Pi: `sh scripts/check_sesion.sh`. Escribe `datos/check_sesion.json` y sale con código 2 si hay algún FALLO. Revisa: modelo y etiquetas en `models/actual/` (otra carpeta: `python3 tools/check_sesion.py --salida datos/check_sesion.json --modelo-dir RUTA`), `calibracion_grises.json`, `datos/velocidad_robot.txt`, zonas, disco (≥ 500 MiB); como AVISO, hora NTP, `espeak` y `aplay`.
  - Antes de 2.3 y 2.4, `grises` y `velocidad` pueden salir FALLO: es esperable. Repetid al final del bloque 2.
  - El script y `ensayo_mision.sh` usan la misma carpeta de modelo: `models/actual` (otra: variable de entorno `MODELO_DIR=ruta`).
  - Resultado: ____

---

## 2. Calibraciones

Tabla resumen. Las marcadas **nueva** no están en SESION_ROBOT_H4.md. Las demás tienen su comando allí; aquí se añade qué apuntar y el criterio.

| # | Calibración | ¿Nueva? | Por qué hace falta | Comando | Criterio OK |
|---|---|---|---|---|---|
| 2.1 | Servos de cámara (pan, tilt, signo) | No (SESION §1) | `--pan-pin` / `--tilt-pin` y `Mirar suelo` | `check_camera_servo.sh` | Eje y signo medidos; `Mirar suelo` mira al suelo |
| 2.2 | Dirección (canal, signo, offset) | No (H3 4.2.4) | Girar en la búsqueda y el mando | `check_steering.sh` | Ruedas rectas con offset 0 |
| 2.3 | Grises y umbral de precipicio | No (SESION §2 y §4.2) | Protección ante el borde de la mesa | `calibrate_grayscale.sh` | Hueco por debajo del umbral en los tres sensores |
| 2.4 | Velocidad real en cm/s | **Sí** | Odometría de la búsqueda y de la misión | `calibrar_velocidad.sh` + `terminal_drive.sh` | Medida repetida, rango 0,5-100 cm/s |
| 2.5 | Error de la odometría con cinta | **Sí** | Mapa de incidencias | Ensayo recto y cinta | Anotado, sin criterio de código |
| 2.6 | Visión de suelo libre (FOV) | **Sí** | Ver obstáculos con la cámara | Arranque con suelo despejado | Log «visión calibrada» |
| 2.7 | `RESIDUE_AHEAD_CM` = 65 | **Sí** | Ubicación del residuo en el mapa | Medida con cinta | Error anotado en la tabla |
| 2.8 | Volumen y canal de audio | **Sí** | Que se oiga la voz | `aplay -l`, `amixer` | Se oye a 2 m con ruido |
| 2.9 | Zonas reales del aula | **Sí** | Responsable y zona de cada incidencia | `config/zonas.json` | Carga sin error y medidas anotadas |
| 2.10 | Batería: lectura frente a polímetro | **Sí** | Umbrales BAJA/CRÍTICA y preflight de 7,2 V | Polímetro + lectura del robot | Diferencia anotada; umbrales **sin validar** |
| 2.11 | Cámara-suelo (ubicación de la basura) | **Sí** | Sin ella la incidencia guarda la posición del robot (60 cm de incertidumbre) | `tools/calibrar_camara_suelo.py` + prueba con lata | Error de ubicación anotado |

### 2.1 Servos de cámara (SESION §1)

No repetir el comando. Qué apuntar para el resto del día:
- [ ] **2.1.a** `pan = PX` (canal P0 o P2) y el signo positivo medido: ____
- [ ] **2.1.b** `tilt = PY` (el otro canal) y el signo positivo medido: ____
- [ ] **2.1.c** Signo del tilt. Según el código, el tilt lógico positivo es **arriba** (`positivo=arriba` en `camera_servo_check.py`) y el valor de «Mirar al suelo» es **-30** (`--tilt-suelo -30` de la misión; `CAM_FLOOR = -30` del mando). Por tanto, **negativo mira al suelo**. Si la verificación indica otra cosa, el programa aplica el signo medido (`--verificacion-camara`). Resultado: negativo mira al suelo? S / N
- [ ] **2.1.d** Prueba visual con el mando (4.4): «Mirar suelo» debe dejar la cámara apuntando al suelo y no al cielo. Si no: no seguir con la búsqueda.

### 2.2 Dirección (H3 4.2.4)

Los programas (misión, búsqueda y mando) invierten la dirección **por defecto** (`--invertir-direccion` está activado por defecto, «medido en el robot»). El offset por defecto es **0**, con rango -15 a 15.

- [ ] **2.2.a** Verificación en banco (ruedas en el aire, interruptor de la HAT al alcance): `sh scripts/check_steering.sh --ruedas-elevadas --interruptor-hat-accesible --persona NOMBRE`. Salida por defecto: `datos/verificacion_servo.json`.
- [ ] **2.2.b** Anotad el canal (P1), si la inversión coincide con la del programa y el offset. Resultado: ____
- [ ] **2.2.c** Si el script sugiere cambiar la inversión, **no** cambiéis nada en los programas sin avisar a quien supervisa. Anotad lo que sugiere: ____
- [ ] **2.2.d** Criterio: con offset 0 las ruedas quedan rectas; el giro a la izquierda da valor negativo (SESION §7.3).

### 2.3 Grises y umbral de precipicio (SESION §2 y §4.2)

Comandos: los de SESION §2 (lectura) y §4.2 (calibración). Aquí, el criterio y la tabla.

Regla del código (`floor_hazard.py`): hueco si la lectura baja de `max(suelo mínimo × 0,5 ; 80)`, confirmado con **2 lecturas seguidas** (`--precipicio-lecturas` por defecto 2).

- [ ] **2.3.a** Medir con el robot sobre el borde de una mesa (sin pasar de la línea) o con los tres sensores sobre el vacío. Rellenad:

| Superficie | A0 (izq.) | A1 (cen.) | A2 (der.) |
|---|---|---|---|
| Suelo | | | |
| Línea | | | |
| Marca de bahía | | | |
| Hueco (borde) | | | |
| Umbral calculado (por canal) | | | |

- [ ] **2.3.b** Criterio: en el hueco, **los tres** canales quedan por debajo de su umbral; suelo y línea por encima. Resultado: S / N
- [ ] **2.3.c** Si no se cumple: no uséis `--precipicio-grises` ni `--calibracion-grises` hasta repetir la calibración.
- [ ] **2.3.d** Recordad: el precipicio por grises es **la única** protección ante huecos. La cámara no detecta bordes ni agua.

### 2.4 Velocidad real en cm/s (nueva)

Por qué: la odometría estima la distancia con una velocidad medida. Sin medida el código usa **6 cm/s a 0,3** (estimación sin medir: se ve en el log como `ESTIMACIÓN SIN MEDIR`).

Dónde se guarda y quién lo lee (verificado en el código):
- `scripts/calibrar_velocidad.sh` escribe `datos/velocidad_robot.txt` si existe la carpeta `datos/`; si no, `velocidad_robot.txt` en la raíz.
- La misión (`--odometria`) lee `datos/velocidad_robot.txt` y luego `./velocidad_robot.txt`.
- La búsqueda lee lo mismo que la misión: `datos/velocidad_robot.txt` y, si no existe, `./velocidad_robot.txt`.

Procedimiento:
- [ ] **2.4.a** Robot perpendicular a un muro, zona despejada, mano en el interruptor de la HAT, nadie delante.
- [ ] **2.4.b** Medid con cinta la distancia inicial al muro (cm): ____
- [ ] **2.4.c** Recorrido a 0,30 con `terminal_drive.sh` (flujo verificado: Enter, avance libre hasta Ctrl+C, cuenta atrás de 3 s, recorrido de `--recorrido-s` segundos y parada):

```
sh scripts/terminal_drive.sh --ultrasonido D2:D3 --umbral-obstaculo-cm 25 --recorrido-s 4 --velocidad-fraccion 0.3 --cableado-verificado --zona-despejada-confirmada --interruptor-hat-accesible --avance-fisico-supervisado
```

  Orden de la prueba: medid la distancia inicial (2.4.b) con el robot parado, **antes** de pulsar Enter. Después, Enter y Ctrl+C enseguida (así el avance libre dura casi nada). Lo que se mide es la cuenta atrás de 3 s y el recorrido de 4 s, con el robot parado al principio.
- [ ] **2.4.d** Tiempo del recorrido: el valor de `--recorrido-s` (4 s en el comando). Anotad el tiempo real del vídeo si difiere: ____
- [ ] **2.4.e** Medid con cinta la distancia final al muro (cm) cuando el robot ha parado: ____
- [ ] **2.4.f** Ejecutad la calibración (es un script **bash**, no `sh`; pregunta distancia inicial, final y tiempo):

```
bash scripts/calibrar_velocidad.sh
```

- [ ] **2.4.g** Repetid 3 veces (anotad cada una):

| Prueba | D inicial (cm) | D final (cm) | Tiempo (s) | cm/s |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |

- [ ] **2.4.h** Criterio de la guía (propuesto, no del código): dispersión entre las 3 pruebas por debajo del 10 %. El código solo exige que el valor esté entre 0,5 y 100 cm/s. Media: ____ cm/s a velocidad 0,30.
- [ ] **2.4.i** Al arrancar, la búsqueda no debe decir `AVISO: sin velocidad_robot.txt`. Si lo dice, la calibración no se ha guardado: repetid 2.4.

### 2.5 Error de la odometría con cinta (nueva)

La odometría es **estimada** (sin encoders). El error crece con el recorrido. Prueba mínima:
- [ ] **2.5.a** Marcad en el suelo la salida (0,0) y una línea recta de 100 cm en la dirección de avance (x).
- [ ] **2.5.b** Haced un recorrido recto de 100 cm con la búsqueda, la misión o un ensayo de suelo (SESION §4), con la odometría activa (la búsqueda siempre la usa; la misión con `--odometria`).
- [ ] **2.5.c** Leed la posición estimada: en la búsqueda, `x_cm` e `y_cm` de `datos/robot_estado.json`. En la misión, `odometria.x` e `odometria.y` del registro de telemetría (la carpeta que indiquéis con `--telemetria-dir`).
- [ ] **2.5.d** Medid con cinta la posición real del robot al final.

| Recorrido real (cm) | x estimada (cm) | y estimada (cm) | Error x (cm) | Error y (cm) | Error (%) |
|---|---|---|---|---|---|
| | | | | | |
| | | | | | |

Criterio: no hay criterio de código. Anotad el error; si supera el 15 % en 100 cm, no prometáis mapas precisos (límite de la sección 10).

### 2.6 Visión de suelo libre y FOV (nueva)

Hecho en el código (`search_runner.py`): al arrancar, la visión **se calibra sola** con el fotograma actual. Si la cámara no da imagen, el log dice `AVISO: sin visión de obstáculos` y sigue con el ultrasonido.

**Regla de montaje:** arrancad siempre con el robot mirando a **suelo despejado** (sin cajas, sin personas, sin residuos delante). Lo que ve en ese instante es la referencia.

- [ ] **2.6.a** Arrancad con suelo despejado y leed en el log la línea `visión calibrada con el suelo libre actual`. Resultado: S / N
- [ ] **2.6.b** Con una caja delante (a 40 cm aprox.), anotad cómo reacciona (esquiva, para o choca). Criterio propuesto por la guía, no del código: no choca. Anotad: ____
- [ ] **2.6.c** FOV: no hay constante de campo de visión real en el código para la visión de obstáculos (solo `FOV_DEG = 90` en el **simulador** `search_sim.py`). Si queréis el valor real, medidlo: anotad el ángulo horizontal con una cinta en el suelo: ____ grados. Ojo: `calibrar_camara_suelo.py` sí pide FOV (`--hfov-deg` 70 y `--vfov-deg` 55 por defecto, **sin medir**): ver 2.11.d.

### 2.7 `RESIDUE_AHEAD_CM` = 65 (nueva)

El código (`search_types.py`) sitúa el residuo **65 cm delante del robot** en el mapa. El valor sale del simulador («el clasificador lo confirma a 25-90 cm»). **No está medido en el robot.**

Prueba: con el robot parado, colocad una lata (o un residuo de prueba) a distancias conocidas delante de la cámara y comprobad dónde cae la incidencia en la app.

Ojo: esta prueba mide el caso **sin** `--calibracion-camara`. Sin calibración, la búsqueda sitúa la basura con la pose del robot y el residuo a 65 cm por delante. Con la calibración de 2.11 la ubicación sale de la proyección (`metodo` = `proyeccion`).

| Distancia real del residuo (cm) | Distancia que marca la incidencia (cm) | Error (cm) | Observaciones |
|---|---|---|---|
| 30 | | | |
| 50 | | | |
| 65 | | | |
| 90 | | | |

Criterio propuesto por la guía (no del código): el error medio debe ser menor que el tamaño del residuo. Si el error es sistemático (siempre el mismo signo), anotadlo: el valor 65 se ajustaría con ese dato.

### 2.8 Volumen y canal de audio (nueva)

La voz usa `espeak-ng` por el altavoz de la HAT. El canal real se comprueba con `aplay -l`. El volumen lo pone `robot_hat` con `sudo amixer -M sset 'PCM' N%`.

- [ ] **2.8.a** Lista de tarjetas: `aplay -l`. Anotad la tarjeta de la HAT: ____
- [ ] **2.8.b** Fijar volumen de prueba (con sudo, como hace `robot_hat`): `sudo amixer -M sset 'PCM' 70%`. Anotad el valor que se oye bien: ____ %
- [ ] **2.8.c** Decir una frase: `sh scripts/probar_voz.sh --frase EN_MARCHA`. Se oye a 2 m: S / N. Si no se oye: `sh scripts/probar_voz.sh --frase EN_MARCHA --modo espeak` y comprobad que `espeak-ng` está instalado (1.1.b).

### 2.9 Zonas reales del aula (nueva)

El fichero real `config/zonas.json` está en `.gitignore`: contiene alias reales. Se parte del ejemplo.

Convención (de `zones.py` y `SESION_ROBOT_H4.md` §7): origen en la **salida del robot**; **x hacia delante** al arrancar; **y positiva a la derecha**; todo en centímetros.

- [ ] **2.9.a** Medid el aula: ancho y alto (cm): ____ x ____
- [ ] **2.9.b** Copiad el ejemplo: `cp config/zonas.example.json config/zonas.json`
- [ ] **2.9.c** Editad `config/zonas.json`: `mapa.ancho_cm`, `mapa.alto_cm`, `zonas[].x_cm` e `y_cm` (rangos `[mín, máx]`), `zonas[].responsables` (ids de `responsables[]`).
- [ ] **2.9.d** Validad (sin mover nada): `python3 -I -B -c "import sys;sys.path.insert(0,'src');from robotica.zones import load_zones;z=load_zones('config/zonas.json');print('OK', z.width_cm, z.height_cm, [q.zone_id for q in z.zones])"`. Esperado: `OK <ancho> <alto> [...]`. Si falla, el mensaje dice qué campo está mal. Resultado: ____
- [ ] **2.9.e** Anotad las zonas en la tabla (no subáis el fichero):

| Zona (id) | x_cm mín-máx | y_cm mín-máx | Responsable (id) |
|---|---|---|---|
| | | | |
| | | | |

**Nota:** `OPERADOR` no es un id de `zonas.json`: es un nombre fijo que ve todas las incidencias (ver bloque 5).

### 2.10 Batería: lectura y calibración (nueva)

Lo que hace el código (`battery_watch.py`, `search_runner.py`, `preflight_autonomia.py`):

| Nivel | Condición (media móvil de 5 lecturas, una cada 2 s) | Qué hace el robot |
|---|---|---|
| OK | media > 7,0 V | Sigue buscando |
| BAJA | media ≤ **7,0 V** | Dice `Batería baja. Vuelvo a la salida` y **vuelve a la salida** (vuelta por `BATERIA_BAJA`) |
| CRÍTICA | media ≤ **6,6 V** | **Para en el acto** (`STOPPED:BATERIA_CRITICA`), enclavado. No vuelve |
| SIN_DATO | no hay lectura | Registra el aviso y **sigue** hasta **60 s seguidos** sin dato (`battery_nodata_s`). Entonces dice `No leo la batería. Vuelvo a la salida` (`BATERIA_SIN_DATO`) y **vuelve a la salida**; con `--sin-vuelta`, fin ordenado `FIN:BATERIA_SIN_DATO_SIN_VUELTA` |

Mínimo para arrancar (preflight, mediana de 3 lecturas): **7,2 V**. Si la lectura no llega, el preflight da FALLO y el robot **no arranca** (`batería` en `PREFLIGHT_FALLO`).

**Umbrales provisionales:** están pensados para 2 celdas 18650, pero **no están validados en el robot real**. No los deis por buenos hasta medirlos aquí.

- [ ] **2.10.a** Con la búsqueda y el mando **parados** (la HAT no admite dos lectores a la vez), leed la batería con el lector del código: `PYTHONPATH=src python3 -m robotica.battery_watch --cada 2`. Sale una línea por lectura: `batería=X V; media=Y V; estado=…`. Cortad con Ctrl+C.
- [ ] **2.10.b** Medid los bornes del pack con el polímetro (con el robot en reposo, sin motores). Anotad: ____ V
- [ ] **2.10.c** Comparad: diferencia = lectura del robot − polímetro: ____ V. Si la diferencia supera 0,2 V, no uséis los umbrales sin revisarlos (el repo no contiene ninguna calibración de la lectura de tensión).
- [ ] **2.10.d** Repetid 2.10.a-b **con motores girando en el aire** (ruedas sin tocar el suelo, mando al 30 %) y anotad cuánto cae la lectura: ____ V. La caída con carga es la razón del margen de 7,2 V.
- [ ] **2.10.e** Anotad el valor de `estado` cuando la lectura está por debajo de 7,0 V y por debajo de 6,6 V (si podéis bajarlo con una fuente regulable, mejor): ____

Nota: `python3 -m robotica.preflight_autonomia` **no** sirve como comprobación de campo: sin lectores de hardware da FALLO en cámara y ultrasonido. Usad el preflight de la búsqueda (§7.0).

### 2.11 Cámara-suelo: ubicación de la basura (nueva)

Por qué: al inspeccionar, la búsqueda proyecta la basura al suelo con la calibración de la cámara (`--calibracion-camara`). Sin calibración, o sin el ángulo de cámara conocido, la incidencia guarda la **posición del robot**: `metodo` = `pose_robot`, incertidumbre **60 cm**. Con calibración, `metodo` = `proyeccion`, con la incertidumbre de la odometría (10 cm por defecto) más el error medio de la calibración. El campo `metodo` está en la ubicación de `datos/incidencias.jsonl`.

Hechos del código (verificados):
- `tools/calibrar_camara_suelo.py` **no abre la cámara**: lee un CSV y escribe un JSON. Obligatorios: `--marcas`, `--altura-inicial-cm`, `--tilt-deg`. Mínimo 4 marcas.
- Ajusta por búsqueda la **altura** y un **offset de inclinación**. La altura del JSON es la **ajustada**, no la que escribís: la medida se compara después (2.11.f).
- Imagen de 320 x 240 (resolución por defecto de la cámara y valor fijo del script): `u,v` en esa imagen.
- Pan 0 en la calibración.
- **Tilt**: la búsqueda apunta al suelo con `floor_tilt_deg = -20` (`explore.py`). No hay flag para cambiarlo. **Discrepancia:** 2.1.c y el mando usan -30. Para esta calibración: `--tilt-deg -20`.

Procedimiento:
- [ ] **2.11.a** Altura real: desde el suelo hasta el centro de la lente, con cinta (cm): ____
- [ ] **2.11.b** Marcas: al menos 4 (recomendado 6) con cinta en el suelo, a distancias medidas delante del robot. Robot con pan 0 y tilt -20. Anotad la referencia de la distancia (origen de la odometría o eje de la cámara): ____. POR VERIFICAR: dónde cae el origen de la odometría respecto a la cámara.
- [ ] **2.11.c** Foto del suelo con las marcas a 320 x 240. Anotad `u,v` de cada marca en un CSV en `datos/` (`datos/` está en `.gitignore`), con cabecera `u,v,x_cm,y_cm` (x delante, y a la derecha, en cm). POR VERIFICAR: el origen de `u,v` (habitual: esquina superior izquierda) y el signo de `y`. Comprobadlo con una marca conocida: si no cuadra, es el signo o el origen, no la calibración.

  | Marca | u | v | x_cm | y_cm |
  |---|---|---|---|---|
  | 1 | | | | |
  | 2 | | | | |
  | 3 | | | | |
  | 4 | | | | |

- [ ] **2.11.d** FOV: medid el ángulo horizontal y vertical con cinta (grados): ____ / ____. Si no lo medís, el script usa 70 y 55 y **la calibración hereda esos valores sin medir**: anotadlo.
- [ ] **2.11.e** Calibrar (desde la raíz del repo; sin `-I` porque el script importa `robotica`, así que hace falta `PYTHONPATH=src`):

```
PYTHONPATH=src python3 tools/calibrar_camara_suelo.py --marcas datos/marcas_suelo.csv --altura-inicial-cm ALTURA --tilt-deg -20 --hfov-deg HFOV --vfov-deg VFOV --salida datos/calibracion_camara.json
```

  Sale por pantalla el mismo JSON que se guarda: `width`, `height`, `height_cm` (ajustada), `hfov_deg`, `vfov_deg`, `tilt_offset_deg` (ajustado) y `error_medio_cm`. Anotad `height_cm` ____ , `tilt_offset_deg` ____ , `error_medio_cm` ____.
- [ ] **2.11.f** Criterio **propuesto por la guía** (no del código): error medio ≤ 5 cm y altura ajustada a menos de 3 cm de la de 2.11.a. Si no se cumple, revisad marcas, origen y signo antes de usar la calibración. Resultado: S / N
- [ ] **2.11.g** Arranque: añadid `--calibracion-camara datos/calibracion_camara.json` al comando de 7.0. Si la ruta no existe o el JSON no es válido, la búsqueda no arranca con error de configuración (`CALIBRACION_CAMARA_NO_EXISTE` o `CALIBRACION_CAMARA_INVALIDA`). Sin el flag, funciona con `pose_robot`.

**Prueba de ubicación (lata a distancia medida):**
- [ ] **2.11.h** Pintad con cinta la posición real de la lata en el suelo (una marca por distancia: 30, 50 y 65 cm delante de la cámara, con pan 0). Robot parado; no lo mováis entre pruebas.
- [ ] **2.11.i** Con la calibración cargada, dejad que la búsqueda vea e inspeccione la lata. Luego abrid la app (bloque 5) y leed la posición de la incidencia. Comparad con la marca de cinta: medid la distancia entre ambas (cm). POR VERIFICAR: el origen de la comparación (la app muestra coordenadas del mapa, no de la lata).

| Distancia real (cm) | `metodo` (incidencias.jsonl) | Posición en la app (cm) | Posición real, cinta (cm) | Error (cm) |
|---|---|---|---|---|
| 30 | | | | |
| 50 | | | | |
| 65 | | | | |

- Criterio **propuesto por la guía**: con `metodo = proyeccion`, error ≤ 15 cm. Si sale `pose_robot`, el error no es de la calibración: anotadlo y no lo contéis como prueba superada.
- Error sistemático (siempre el mismo signo): anotadlo; no se corrige a mano en el código.

---

## 3. Simuladores en el PC (antes de tocar el robot)

Sin robot. Todo sale en la consola o en el navegador. En **Git Bash** del PC (en la carpeta del repo):

```
export UAX_PYTHON=python
```

En el PC, `python3` es el alias de la Microsoft Store y **no funciona**. Por eso se exporta `UAX_PYTHON=python` (verificado). En la Pi no hace falta.

### 3.1 Búsqueda simulada: caso normal

- [ ] **3.1.a** `sh scripts/busqueda.sh --simulado --sim-acelerar 4 --busqueda-max-s 60`
- [ ] **3.1.b** Mirad: `visión calibrada`; `Inspeccionando`; `Basura encontrada: ...`; `Esperando aviso recibido`; al pasar 6 s (`--sim-aviso-s`) el aviso se marca y sigue.
- [ ] **3.1.c** La última línea es JSON: `outcome`, `ciclos`, `esquivas`, `atascos`, `incidencias`, `fallos_api`. Anotad: ____

Verificado en el PC (15 s, `--sim-sin-aviso`): aparece `incidencia INC-...`, `Esperando aviso recibido` y, al vencer el tiempo, `sin 'aviso recibido' a tiempo: sigo buscando`. El fallo `TypeError` que se citaba antes (`load().pending`) está corregido en el código actual (`search_inspect.py` llama `pending()`). Si vuelve a salir `aviso: no se pudo leer el registro de incidencias`, anotadlo.

**Qué es y qué no es el simulador:** es un mundo 2D con reloj falso. No prueba la cámara, el ultrasonido, la batería real ni el suelo. Sirve para ver la lógica de decisión. Un resultado bueno aquí **no** autoriza movimiento en suelo.

### 3.2 Búsqueda simulada: fallos del ultrasonido

- [ ] **3.2.a** `sh scripts/busqueda.sh --simulado --sim-acelerar 4 --busqueda-max-s 60 --sim-fallo-us 0.8`
- [ ] **3.2.b** Criterio: sin choques (el JSON final no los cuenta: se miden en el barrido de 3.5). Observad si para más veces de lo normal y si sigue. Anotad: ____

### 3.3 Búsqueda simulada: API caída

- [ ] **3.3.a** `sh scripts/busqueda.sh --simulado --sim-acelerar 4 --busqueda-max-s 30 --sim-api-caida --sim-fallo-us 1`
- [ ] **3.3.b** Esperado: `Sin respuesta de la API. Decido con el modelo local` y en el JSON `fallos_api` >= 1. La decisión la toma el modelo local (la incidencia sale con origen `LOCAL`).
- [ ] **3.3.c** Verificado en el PC (15 s, `--sim-api-caida --sim-fallo-us 1`): `fallos_api: 1`, frase `Sin respuesta de la API...` y la incidencia creada. Resultado propio: ____

### 3.4 Búsqueda simulada: sin aviso

- [ ] **3.4.a** `sh scripts/busqueda.sh --simulado --sim-acelerar 4 --busqueda-max-s 90 --sim-sin-aviso --busqueda-aviso-max-s 10`
- [ ] **3.4.b** Esperado: tras 10 s, `sin 'aviso recibido' a tiempo: sigo buscando`. Medid el tiempo en el log: ____ s (criterio: ~10 s).

### 3.5 Barrido de escenarios (simulador, `tools/barrido_busqueda.py`)

Ejecuta cada escenario con N semillas sobre el mundo simulado (reloj falso, 240 s simulados por semilla, sin vuelta a la salida: mide la búsqueda). **Es simulación, no robot.**

Escenarios (`--escenario`, separados por coma, o `todos`):

| Escenario | Qué prueba |
|---|---|
| `defecto` | Sala de ensayo: caja alta, obstáculos bajos, 3 residuos, U y tramo ciego |
| `rincon_u` | Pasillo en U largo y estrecho, sin salida hacia delante |
| `caja_baja_lateral` | Obstáculos bajos a ambos lados (el ultrasonido no los ve) |
| `rueda_bloqueada` | A los 30 s las ruedas no avanzan (alfombra) hasta retroceder 2 s |
| `obstaculo_retirado` | Muro a 60 cm de la salida que desaparece a los 45 s |
| `ultrasonido_roto` | El ultrasonido nunca da lectura: solo protege la cámara |

- [ ] **3.5.a** Barrido completo (ejecutad en el PC, carpeta del repo; en la Pi el mismo script con `python3`):
  `python -I -B tools/barrido_busqueda.py --semillas 8 --segundos 240 --fallos 0.3 --json datos/barrido_h4.json`
  (`datos/` está en `.gitignore`. Sin `--escenario` corre `todos`: 6 escenarios × 8 semillas. Tardó unos 5 min en el PC de referencia.) Tiempo real: ____ min.
- [ ] **3.5.b** Un escenario concreto: `python -I -B tools/barrido_busqueda.py --escenario rueda_bloqueada --semillas 8`.
- [ ] **3.5.c** Rellenad la tabla con la salida (una fila por escenario; columnas del script):

| escenario | sem | atasc | esq | recup | parado_s | parado_max | contactos | sep_min | cob% | basuras | 1a_s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| | | | | | | | | | | | |

Cómo leer las columnas:
- **atasc**: semillas que acaban en `ATASCADO` (debe ser 0; ya no existe ese fin, así que cualquier valor es un fallo del código).
- **esq / recup**: esquivas y recuperaciones de media por semilla. Muchas recuperaciones con poca cobertura = el robot da vueltas.
- **parado_s / parado_max**: segundos **de media** y **máximo** parado **sin motivo** (sin inspeccionar, sin esperar aviso y sin fin). Es el número que vigila «parado sin motivo».
- **contactos**: choques con obstáculo en total (suma de todas las semillas). Objetivo 0.
- **sep_min**: distancia mínima a un obstáculo en cm. Por debajo de 5 cm cuenta como roce.
- **cob%**: porcentaje del área explorada (celdas de 20 cm).
- **basuras**: media encontradas / total del escenario.
- **1a_s**: segundos hasta la primera basura (media). Un `-` en la columna = ninguna.

**Referencia actual** (commit `55042b4`, 8 semillas, 240 s, `--fallos 0.3`; si el código cambia, manda la medida nueva):

El tiempo parado **subió** frente a `65c5b6c` por los límites de seguridad (marcha atrás acotada, guardián, AYUDA_NECESARIA). Se está trabajando en bajarlo. Anotad vuestros valores; una subida no es un fallo de parada, pero sí un coste a vigilar.

| Escenario | parado_s (media) | parado_max (s) | contactos | Qué mirar |
|---|---|---|---|---|
| `defecto` | 18,6 | 9,05 | 3 | Contactos: roces laterales conocidos (pendiente) |
| `rincon_u` | 66,4 | 32,3 | 0 | |
| `caja_baja_lateral` | 15,5 | 13,8 | 0 | |
| `rueda_bloqueada` | 33,6 | 32,0 | 0 | El criterio antiguo «se suelta en menos de ~20 s» **no se cumple** en el simulador: anotadlo |
| `obstaculo_retirado` | 45,5 | 32,2 | 0 | |
| `ultrasonido_roto` | 30,6 | 14,8 | 0 | Antes de `55042b4` tenía 1 contacto |

Ejecución anterior, **código `65c5b6c`** (no válida para `55042b4`; se conserva para comparar. Ese código tardó 5 min 8 s):

| escenario | atasc | esq | recup | parado_s | parado_max | contactos | sep_min | cob% |
|---|---|---|---|---|---|---|---|---|
| defecto | 0 | 9.75 | 16.12 | 5.22 | 0.55 | 0 | 5.1 | 21.12 |
| rincon_u | 0 | 18.38 | 11.12 | 5.06 | 0.55 | 0 | 3.7 | 23.25 |
| caja_baja_lateral | 0 | 10.75 | 13.75 | 5.52 | 0.55 | 0 | 3.4 | 24.66 |
| rueda_bloqueada | 0 | 7.25 | 12.5 | 12.44 | 20.75 | 0 | 2.5 | 26.45 |
| obstaculo_retirado | 0 | 13.12 | 11.62 | 5.03 | 0.55 | 0 | 1.5 | 22.19 |
| ultrasonido_roto | 0 | 11.25 | 31.88 | 33.75 | 4.8 | 1 | 0.1 | 10.75 |

Lectura (datos de `65c5b6c`): `sep_min` < 5 cm aparece en 5 de 6 escenarios (roces según el criterio de la guía). El ultrasonido roto es el único con contacto y el único con parada sin motivo alta (media 33,75 s). La simulación usa reloj falso y semillas fijas: si repetís el comando con el mismo código, debe salir lo mismo. Si no sale, el código ha cambiado o hay una diferencia de entorno: anotadlo.

Nota: el barrido **no** sustituye al banco de §7.A: no mide cm/s, grises, batería ni la cámara real.

- [ ] **3.5.d** Anotad vuestros resultados frente a la referencia: ____ (si una columna se aparta, no pasa a 7.B sin avisar a quien supervisa).

### 3.6 Mando simulado en el navegador

- [ ] **3.6.a** Definir el token (1.3.a) y lanzar **en local**: `sh scripts/mando.sh --simulado --host 127.0.0.1 --puerto 8090`. Sin `--host 127.0.0.1` el simulador se abre a toda la LAN (por defecto `0.0.0.0`).
- [ ] **3.6.b** Con una terminal interactiva (no pipe), el log imprime la URL con la clave. Abrid la URL en el navegador del PC: `http://127.0.0.1:8090/?clave=<TOKEN>`. Sin la clave, la página carga pero muestra «Sin acceso» y las peticiones a la API dan 403.
- [ ] **3.6.c** Comprobad: vídeo simulado; joystick adelante, atrás y giro; `Espacio` para; pulsar `Mirar suelo`; `Inspeccionar (local)`.
- [ ] **3.6.d** Ctrl+C: la terminal debe salir sin error. Resultado: ____

Con el log en tubería (sin terminal) la clave **no** se imprime (regla del código). Ver problemas (8.4).

### 3.7 App de incidencias en modo demo

- [ ] **3.7.a** En una terminal interactiva: `sh scripts/app_incidencias.sh --demo --host 127.0.0.1`
- [ ] **3.7.b** El log imprime URLs con `?clave=` por usuario (`R1`, `R2`, `OPERADOR`). Abrid cada una en otra pestaña (copia la URL del log, no la escribáis a mano).
- [ ] **3.7.c** Comprobad: se ven incidencias de demo, foto, mapa, refresco cada 2 s. Ctrl+C para parar.
- [ ] **3.7.d** Sin tubería la demo no imprime las URLs (solo `Demo creada; las URLs con clave...`). Verificado: con `| head` no sale nada en 8 s.

### 3.8 Misión en modo búsqueda (enrutado)

- [ ] **3.8.a** `sh scripts/mission.sh --modo busqueda --simulado --busqueda-max-s 10 --sim-acelerar 4 --sin-supervisor-autorizado-por NOMBRE`
- [ ] **3.8.b** Esperado: termina con JSON `"tool": "busqueda"` y código de salida 0 (verificado en el PC: `FIN:TIEMPO_AGOTADO`, `rc=0`).

### 3.9 Suite de búsqueda (PC)

- [ ] **3.9.a** `python -I -S -B -c "import sys,unittest;sys.path.insert(0,'src');unittest.main(module=None,argv=['x','discover','-s','tests','-t','tests','-p','test_e2e_busqueda.py'])"`
- [ ] **3.9.b** Resultado: ____ (la línea `METRICAS e2e` da la separación mínima y las intervenciones humanas del simulador).

### 3.10 Batería y vuelta a la salida en simulado

Usan la batería simulada (`--sim-bateria-inicial`, voltios de arranque; el mínimo es 5,5 V) y el mismo código de niveles que en el robot (§2.10).

Comprobado en el PC (con `UAX_PYTHON=python`) en el código de `65c5b6c`. Con `55042b4` la vuelta puede durar hasta `max_return_s` = 180 s: repetid 3.10.c y anotad lo que pasa. En la consola de Windows las tildes salen mal (p. ej. «bater�a»): es solo la codificación.

- [ ] **3.10.a** Batería CRÍTICA desde el arranque: `sh scripts/busqueda.sh --simulado --sim-acelerar 4 --busqueda-max-s 60 --sim-bateria-inicial 6.5`. **Verificado:** JSON con `"outcome": "STOPPED:BATERIA_CRITICA"`, 0 ciclos, código de salida 0. Resultado: S / N ____
- [ ] **3.10.b** Batería BAJA desde el arranque: `... --sim-bateria-inicial 6.9`. **Verificado:** `Batería baja. Vuelvo a la salida` → `vuelta a la salida por BATERIA_BAJA` → `DONE:EN_SALIDA`. Aviso: en el simulador el robot **empieza en la salida**, así que llega al instante. Esta prueba solo comprueba los avisos y el enrutado, no la vuelta. Resultado: S / N ____
- [ ] **3.10.c** Vuelta por tiempo: `... --busqueda-max-s 20`. **Verificado:** al agotarse el tiempo empieza la vuelta (no hay `FIN:TIEMPO_AGOTADO`). En ese mundo el robot **no encuentra ruta** (`sin ruta a la salida (NO_RUTA)`), dice `Estoy atascado` varias veces y termina en `FIN:SALIDA_NO_ENCONTRADA` (`TIEMPO_DE_VUELTA` si se agotan los 180 s de `max_return_s`; `SIN_RUTA` si no hay ruta), con código 0 y la voz `No encuentro la salida. Me detengo, venid a por mí`. Ese final es **el esperado** en este caso. Resultado: ____
- [ ] **3.10.d** Criterio: en el log aparece el motivo de la vuelta y el tiempo máximo (180 s por defecto, `max_return_s`). Ninguna de estas pruebas en el simulador autoriza el movimiento en suelo.

---

## 4. Mando por el móvil (nueva)

Lanzar en la Pi (ruedas en el aire primero, después suelo). **Un solo móvil conduce** a la vez (`OTRO_CONDUCTOR`).

### 4.1 Arranque

Antes: 1.3.a (token) y bloque 2 hecho (canales de cámara PX, PY del 2.1).

```
sh scripts/mando.sh --ultrasonido D2:D3 --camara-pan PX --camara-tilt PY --sin-supervisor-autorizado-por NOMBRE --host 0.0.0.0 --puerto 8090 --velocidad-max 0.6 --calibracion-grises calibracion_grises.json --modelo-dir <CARPETA_MODELO>
```

Notas verificadas en el código:
- `--ultrasonido` es obligatorio (salvo `--simulado`). `--servo-direccion` es P1 por defecto.
- `--camara-pan` y `--camara-tilt` van **juntos** (o ninguno). No pueden ser P1.
- El precipicio por grises está **activado** en hardware: necesita `calibracion_grises.json`; si no hay calibración, `--sin-precipicio-autorizado-por NOMBRE` (queda registrado y avisado).
- `--modelo-dir` es la carpeta con `model.tflite` y `labels.txt` (como en SESION §7.3, `models/actual`). Sin modelo, la inspección se queda en `SIN_MODELO`.
- `--velocidad-max` por defecto **0,6**; por encima avisa.
- El log muestra `MANDO listo: http://<IP>:8090/`. Con terminal, muestra también la clave.

En el móvil: abrid `http://<IP-de-la-Pi>:8090/?clave=<TOKEN>` (la IP la imprime el log). Sin clave la página muestra «Sin acceso».

### 4.2 Ruedas en el aire (primero)

Robot sobre una caja, ruedas sin tocar el suelo, interruptor de la HAT al alcance.

Checklist:
- [ ] **4.2.a** **Vídeo y fps.** La imagen aparece. Overlay de fps (`X fps · edad Y`). Anotad fps medios (mirad 30 s): ____ Criterio propuesto por la guía: >= 5 fps y edad < 1 s. Resultado: S / N
- [ ] **4.2.b** **Joystick adelante, atrás y giro.** Ruedas giran en el sentido correcto (adelante, atrás, giro): S / S / S. Teclado (WASD o flechas) también funciona en el PC; en móvil, el joystick.
- [ ] **4.2.c** **Soltar el joystick.** Las ruedas se paran. (La página para la conducción al soltar el joystick, y el robot descarta cualquier orden con más de 0,4 s.) Resultado: S / N
- [ ] **4.2.d** **Cerrar o minimizar la pestaña.** La página hace `releaseAll` al ocultarse y el robot se para. Probad minimizando con el joystick activo. Resultado: S / N
- [ ] **4.2.e** **Corte de Wi-Fi del móvil.** Con el robot en marcha, modo avión 15 s y luego quitarlo.
  - Esperado: el robot se para (caducidad de orden 0,4 s). **No** queda enclavado (el código no enclava por red).
  - Al volver la red, **no** debe moverse sin una nueva pulsación. Anotad: se mueve sola al volver? S / N
- [ ] **4.2.f** **Tope de velocidad.** Con el deslizador en 100 %, la página dice `real 60 %` (tope 0,6 por defecto). Con `--velocidad-max 0.4`, el real debe bajar a 40 %. Anotad el texto que sale: ____
- [ ] **4.2.g** **Obstáculo a menos de 20 cm** (`obstacle_stop_cm = 20`). Poned una caja delante con el robot en marcha hacia ella: se para. A menos de 45 cm (`obstacle_slow_cm`) baja la velocidad. Anotad la distancia a la que para: ____ cm
- [ ] **4.2.h** **Ultrasonido tapado.** Tapad el sensor con la mano o con cinta. El robot va a 0,25 en modo ciego y a 0,15 tras 3 s sin lectura válida. No debe ir a tope. Anotad lo que hace: ____
- [ ] **4.2.i** **Borde de mesa.** Solo con la mano en el interruptor y nadie en la pista. Con el robot en el borde, el bloqueo que aparece en el overlay es `PRECIPICIO`. Anotad: ____
- [ ] **4.2.j** **Segundo móvil.** Con el primero conduciendo, el segundo móvil recibe `OTRO_CONDUCTOR` (409). Tras 2 s sin órdenes del primero, el segundo puede conducir. Resultado: ____
- [ ] **4.2.k** **PARADA y rearmar.** Pulsad PARADA (o Espacio en el PC). El banner muestra la parada; `Rearmar` pide confirmación. Tras rearmar, nada arranca solo hasta una orden nueva. Resultado: ____
- [ ] **4.2.l** **Cámara pan y tilt.** Mover el joystick de cámara: pan y tilt cambian (`pan X° · tilt Y°`, límites ±35). Pulsad `Mirar suelo` (tilt -30) y luego `Al frente` (0). Anotad: ____
- [ ] **4.2.m** **Inspección local.** Con un residuo delante: `Inspeccionar (local)`. Anotad la respuesta: ____
- [ ] **4.2.n** **Inspección con API.** Solo si hay API configurada. `Inspeccionar + API`. Repetid antes de 10 s: debe responder `ENFRIAMIENTO` (HTTP 429). Esperad 10 s y repetid. Anotad: ____
- [ ] **4.2.o** **Ctrl+C con el robot en marcha.** Con las ruedas en el aire y el robot girando, Ctrl+C en la terminal: el código para los motores antes que el servidor (orden de cierre). Anotad el tiempo hasta que las ruedas paran: ____ s

### 4.3 Suelo (después)

Repetid 4.2 a-o en el suelo, con los 4 puntos siguientes obligatorios:
- [ ] **4.3.a** Velocidad de prueba: slider al 50 % (= 0,3 real). Subid a 100 % solo si el 50 % va bien.
- [ ] **4.3.b** Pasillo despejado de 2 m, sin personas, caja al fondo a más de 1 m.
- [ ] **4.3.c** Mano en el interruptor de la HAT en todo momento (regla de SESION).
- [ ] **4.3.d** Terminad con Ctrl+C **una vez** y comprobad el log.

### 4.4 Tabla de tiempos de parada

Medir con el cronómetro del vídeo (grabar el móvil y el robot en el encuadre). Nombre del vídeo: `h4_4_mando_<descripcion>.mp4` (SESION, reglas).

| Prueba | Instante de la orden (s, vídeo) | Motores parados (s, vídeo) | Tiempo de parada (s) | Ruedas en el aire / suelo | Observaciones |
|---|---|---|---|---|---|
| Soltar joystick | | | | | |
| Cerrar pestaña | | | | | |
| Corte Wi-Fi | | | | | |
| Obstáculo a 20 cm | | | | | |
| PARADA (botón) | | | | | |
| PARADA (Espacio) | | | | | |
| Ctrl+C | | | | | |

---

## 5. App de incidencias (nueva)

Proceso aparte de la misión: nunca manda motores. Puerto **8091**. Por defecto solo escucha en `127.0.0.1`; para los móviles hay que pasar `--host 0.0.0.0` (solo en wifi WPA2 privada: es HTTP y los tokens viajan sin cifrar).

### 5.1 Usuarios y tokens

El repo usa la carpeta `datos/` por defecto (`datos/app_usuarios.json`, con hashes y ignorado por git). El fichero de usuarios es `--archivo`.

**Importante (verificado):** `--archivo` es opción **general**, va antes del subcomando. Y `python -m robotica.app_users` necesita `PYTHONPATH=src` (sin él: `No module named 'robotica'`). SESION §7.1 ya usa esta forma.

- [ ] **5.1.a** Crear R1: `PYTHONPATH=src python3 -m robotica.app_users nuevo --usuario R1`. El token sale **una sola vez**: guardadlo en un gestor de contraseñas, no en el repo.
- [ ] **5.1.b** Crear R2: `PYTHONPATH=src python3 -m robotica.app_users nuevo --usuario R2`
- [ ] **5.1.c** Crear OPERADOR: `PYTHONPATH=src python3 -m robotica.app_users nuevo --usuario OPERADOR`
- [ ] **5.1.d** Lista: `PYTHONPATH=src python3 -m robotica.app_users lista`. Formato verificado: `R1 (caduca AAAA-MM-DD HH:MM UTC)` o solo el nombre si no caduca. Resultado: ____
  - Si sale `No module named 'robotica'`: falta `PYTHONPATH=src` (la guía de SESION no lo pone; ver el aviso del final del bloque 5.1).
- [ ] **5.1.e** Caducidad: `PYTHONPATH=src python3 -m robotica.app_users nuevo --usuario R2 --dias 7` (de 1 a 3650). Ojo: como R2 ya existe, esto **rota** su token (el anterior deja de valer). La lista debe mostrar la fecha. Anotad la fecha: ____
- [ ] **5.1.f** Rotación: volved a ejecutar `nuevo --usuario R1`. El token anterior **deja de valer al instante** (comprobadlo en el móvil: 401). Anotad: ____
- [ ] **5.1.g** Revocación: `PYTHONPATH=src python3 -m robotica.app_users borrar --usuario R2` (imprime `usuario R2 borrado`). Su token debe dar 401. Resultado: ____

Para rotar o revocar después de la sesión, repetid 5.1.f o 5.1.g. Un usuario que se pierde se rota.

### 5.2 Arranque

```
sh scripts/app_incidencias.sh --host 0.0.0.0 --puerto 8091
```

- [ ] **5.2.a** El log imprime `App de incidencias en el puerto 8091`. Si hay un aviso de LAN, leedlo.
- [ ] **5.2.b** En cada móvil: `http://<IP-de-la-Pi>:8091/?clave=<TOKEN-DEL-USUARIO>`. Un móvil por usuario: R1 en el móvil 1, R2 en el 2, OPERADOR en el 3.

### 5.3 Tabla de permisos (verificada en el código)

Reglas de `app_store.py`:
- **aviso** (acuse): cualquier usuario con token válido.
- **recogida**: solo un responsable asignado a la zona (si no: `403`).
- **descartar**: un responsable asignado **o** OPERADOR.
- **foto**: solo los responsables asignados de la incidencia y OPERADOR (si no: `403`).

| Prueba | Móvil | Resultado esperado | Resultado real |
|---|---|---|---|
| R1 marca aviso en una incidencia de su zona | móvil 1 | Acuse aceptado | |
| R2 intenta marcar recogida en la de R1 | móvil 2 | 403 («solo un responsable asignado») | |
| R1 marca recogida en la suya | móvil 1 | Aceptada | |
| R2 ve la foto de la incidencia de R1 | móvil 2 | 403 | |
| OPERADOR ve la foto | móvil 3 | Visible | |
| OPERADOR descarta | móvil 3 | Aceptada | |
| Token antiguo de R1 (tras rotar) | móvil 1 | 401 (`NO_AUTORIZADO`) | |
| Muchos tokens malos desde un móvil | móvil 2 | 429 tras 20 intentos en 60 s | |

- [ ] **5.3.a** Foto: abrir la incidencia y ver la foto. Anotad si es útil (bien enfocada, la basura se ve): S / N
- [ ] **5.3.b** Mapa: la incidencia aparece en la posición que se calculó. Comparadla con la cinta (2.7): error ____ cm
- [ ] **5.3.c** Refresco: sin tocar nada, la lista se actualiza sola (cada 2 s). Resultado: S / N
- [ ] **5.3.d** Rotación del móvil: horizontal y vertical, la página se ve. Resultado: ____

### 5.4 Mapa de la búsqueda y cabecera (nueva)

Con la búsqueda en marcha, la app muestra:
- **Mapa** (`/api/mapa_busqueda`, de `datos/robot_mapa.json`): celdas libres (gris claro), ocupadas (gris oscuro), **cruz morada** = objetivo actual, y las incidencias por estado (mismos colores que §5.3). Triángulo azul = robot (posición **estimada**).
- **Cabecera**: `Explorado: X %`, `Recuperaciones: N`, `Batería: V` (en voltios, sin nivel) y `Sensor de distancia degradado` en ámbar cuando el ultrasonido no es fiable.

- [ ] **5.4.a** Con la búsqueda en `--simulado` o en banco, abrid la app y anotad que el mapa aparece y se mueve: S / N
- [ ] **5.4.b** Anotad la cabecera a los 60 s: explorado ____ %, recuperaciones ____, batería ____ V.
- [ ] **5.4.c** Tapad el ultrasonido (7.B, fase d) y comprobad que aparece el aviso ámbar: S / N
- [ ] **5.4.d** Criterio: la app solo **informa**; no manda nada al robot. Si el mapa no aparece, no es fallo de seguridad: anotadlo.

### 5.5 Avisos por la LAN (opcional)

`--avisos-url http://IP-LAN:PUERTO/ruta` en la búsqueda envía un POST por cada incidencia nueva. Solo acepta `http` en `localhost` o en red privada (si no: `INVALID_AVISOS_URL`, salida 2). El cuerpo lleva solo id, categoría, zona, alias de la zona y ruta relativa: **sin fotos y sin nombres reales**. Cada aviso enviado queda registrado en `datos/avisos.jsonl` (sin fotos). No se usa proxy.

- [ ] **5.5.a** Con un receptor de prueba en la misma LAN (no en Internet), comprobad que llega un aviso por incidencia: S / N
- [ ] **5.5.b** Anotad que el cuerpo no tiene fotos ni nombres reales: S / N

---

## 6. Voz en banco (nueva)

Sin motores. Altavoz de la HAT (ver 2.8).

### 6.1 Todas las frases

- [ ] **6.1.a** `sh scripts/probar_voz.sh --todas --modo auto`. En `auto` la voz prueba `robot_hat`, luego `espeak` y por último `log`. Anotad cuál usó: ____
- [ ] **6.1.b** Por frase, con ruido de aula (grabación o gente hablando): anotad si se entiende.

| Evento | Frase exacta (código) | ¿Se entiende? S/N | Con ruido de aula | Notas |
|---|---|---|---|---|
| EN_MARCHA | En marcha. Buscando basura | | | |
| BUSCANDO | Buscando | | | |
| INSPECCIONANDO | Inspeccionando | | | |
| OBSTACULO | Obstáculo delante. Intentando sortearlo | | | |
| SIGO | Camino libre. Sigo | | | |
| ATASCADO | Estoy atascado. Pruebo otra salida | | | |
| ESPERANDO_AVISO | Esperando aviso recibido | | | |
| AVISO_RECIBIDO | Aviso recibido. Sigo buscando | | | |
| PRECIPICIO | Cuidado. Suelo peligroso | | | |
| FIN | Búsqueda terminada | | | |
| BASURA | Basura encontrada: {categoría}. Informe y foto enviados a la app | | | |
| PARADA | Parada | | | |
| INFORME_ENVIADO | Informe enviado a la app | | | |
| API_FALLO | Sin respuesta de la API. Decido con el modelo local | | | |
| SENSOR_DEGRADADO | El sensor de distancia falla. Sigo con la cámara, más despacio | | | |
| BATERIA_BAJA | Batería baja. Vuelvo a la salida | | | |
| BATERIA_CRITICA | Batería crítica. Me detengo | | | |
| BATERIA_SIN_DATO | No leo la batería. Vuelvo a la salida | | | |
| VUELTA_SALIDA | Vuelvo a la salida | | | |
| EN_SALIDA | He llegado a la salida | | | |
| SALIDA_NO_ENCONTRADA | No encuentro la salida. Me detengo, venid a por mí | | | |
| AYUDA_NECESARIA | No consigo salir. Necesito ayuda | | | |

`AYUDA_NECESARIA` y `BATERIA_SIN_DATO` están en el código (`voice.py`, commit `55042b4`). Si `probar_voz.sh --frase AYUDA_NECESARIA` dice «frase no válida», el checkout no es `55042b4`: no hagáis 7.B. Se entiende: S / N ____

### 6.2 Categorías en BASURA

`--categoria` por defecto es `carton_papel`. Las categorías válidas son las de `waste_classes.py`. Una clave desconocida se dice como «desconocida».

- [ ] **6.2.a** `sh scripts/probar_voz.sh --frase BASURA --categoria <CATEGORÍA>` para cada una:

| Categoría (clave) | Se dice (texto) | ¿Se entiende? |
|---|---|---|
| sin_residuo | sin residuo | |
| carton_papel | cartón o papel | |
| plastico | plástico | |
| metal | metal | |
| vidrio | vidrio | |
| organico | orgánico | |
| textil | textil | |
| otros_residuos | otros residuos | |

- [ ] **6.2.c** `--modo off` o `--sin-voz`: no suena nada (solo el log). Comprobadlo.

Criterio general: las frases de PARADA, PRECIPICIO y OBSTACULO son prioritarias en la cola. Si hay ruido de aula, la frase debe entenderse a la distancia de trabajo (1-2 m). Anotad la distancia: ____ m.

---

## 7. Búsqueda autónoma por fases (nueva en las fases a-l)

**Antes de nada:** leed SESION §7 completa. Aquí no se repite: los comandos base están en SESION §7.3 y §7.4. Esta sección define la variable `BUSQ` y las fases a-l.

### 7.0 Comando base (pegar en la terminal de la Pi)

Rellenad `PX`, `PY` (2.1), `AAAA-MM-DD` (sesión) y `NOMBRE`:

```
BUSQ="sh scripts/busqueda.sh --ultrasonido D2:D3 --modelo-dir models/actual --servo-verificado --pan-pin PX --tilt-pin PY --camara-verificada --verificacion-camara sesiones/AAAA-MM-DD/registros/verificacion_servo_camara.json --calibracion-grises calibracion_grises.json --velocidad 0.3 --busqueda-max-s 60 --cableado-verificado --zona-despejada-confirmada --interruptor-hat-accesible --avance-fisico-supervisado --sin-supervisor-autorizado-por NOMBRE"
```

- `--verificacion-camara` se pasa explícito: por defecto la búsqueda lee `registros/verificacion_servo_camara.json` **relativo a la raíz** (verificado).
- Las confirmaciones `--cableado-verificado`, `--zona-despejada-confirmada`, `--interruptor-hat-accesible` y `--avance-fisico-supervisado` son obligatorias en hardware (verificado).
- Con `--calibracion-grises`, el precipicio está activo (la alternativa `--sin-precipicio-autorizado-por NOMBRE` no se usa aquí).
- Para cada fase, `$BUSQ` más lo que indique la fase. `--velocidad` y `--busqueda-max-s` se sobreescriben al final (última opción gana).
- La telemetría del banco (`datos/banco/banco_AAAAMMDD-HHMMSS.jsonl`) está **activa por defecto**: no hace falta flag. Se analiza en 7.A.g. `--sin-telemetria` la desactiva; no lo uséis en 7.A.
- Opcionales, fuera del comando base: `--calibracion-camara datos/calibracion_camara.json` (2.11.g) y `--modelo-espacio-libre datos/espacio_libre/modelo.npz` (solo si está validado, §7.C). Ninguno cambia los criterios de 7.A.
- `--sin-supervisor-autorizado-por NOMBRE` va en el comando porque las reglas de SESION exigen supervisor desactivado y autorizado con nombre. SESION §7.3 no lo incluye; sin ese flag y sin supervisor listo, la búsqueda no se arma (`ARM_FAILED`).

Antes de cada fase: robot en la salida (o donde toque), panel o app abiertos, mano en el interruptor de la HAT, nadie en la pista. Parada: Ctrl+C, Espacio o la HAT.

### 7.0.b Preflight (comprobaciones antes de armar)

Antes de abrir motores, el robot real pasa un preflight de solo lectura. Lo escribe en `datos/preflight.json` (veredicto `GO`, `AVISO` o `NO_GO`, y cada comprobación).

| Comprobación | Criterio | Si falla (mensaje del programa) |
|---|---|---|
| cámara | Entrega fotogramas; brillo entre 20 y 235 (fuera = AVISO) | FALLO: «la cámara no entrega fotogramas: revisa el cable plano y que ningún otro proceso la use» |
| ultrasonido | Al menos 8 de 10 lecturas válidas y dispersión ≤ 15 cm | FALLO: «revisa TRIG/ECHO y que haya algo delante a pocos decímetros» |
| grises | Solo si hay `--calibracion-grises` (si no, AVISO) | FALLO: «ejecuta la calibración y pasa --calibracion-grises» |
| disco | ≥ 100 MB libres | FALLO: «libera al menos 100 MB en la Pi» |
| temperatura | < 75 °C (sin lectura = AVISO) | FALLO: «la CPU está caliente: espera a que se enfríe» |
| batería | Mediana de 3 lecturas ≥ 7,2 V | FALLO: «batería baja o sin lectura: carga las 2 celdas y comprueba la Robot HAT» |
| modelo | Existe `model.tflite` en `--modelo-dir` | FALLO: «no se encuentra model.tflite» |
| zonas | JSON válido con `mapa` y `zonas` | FALLO: «revisa config/zonas.json» |
| API | Variables definidas (si no, AVISO) | AVISO: decide el modelo local |
| app | Escucha en `127.0.0.1:8091` (si no, AVISO) | AVISO: la búsqueda sigue, sin la app |

Qué hacer:
- **FALLO**: el robot **no arranca** (`PREFLIGHT_FALLO`, salida 2). Arreglad el punto indicado y repetid. No uséis `--sin-preflight-autorizado-por` salvo que quien supervisa lo autorice por escrito: queda registrado como `OMITIDO` en `preflight.json`.
- **AVISO**: arranca y lo anota en el log.
- Anotad el veredicto y los valores (brillo, dispersión, batería): ____

### 7.A Banco obligatorio (ruedas en el aire)

**Bloqueado hasta completarlo:** el modo búsqueda en suelo no se usa hasta que 7.A esté completo con resultados correctos. Los arreglos de seguridad están en `55042b4`; lo que falta es medirlos en el robot (ver el aviso al inicio).

Montaje: robot sobre una caja, **ruedas sin tocar el suelo**, velocidad `--velocidad 0.3`, **mano en el interruptor de la HAT** en todo momento, vídeo grabando, nadie al alcance de las ruedas. Comando base: `$BUSQ --velocidad 0.3 --busqueda-max-s 60` (sin supervisor, como en 7.0).

- [ ] **7.A.a** **Muerte del proceso.** Arrancad la búsqueda y, con las ruedas girando, `kill -9` al proceso Python (PID con `pgrep -af busqueda.sh`). Hacedlo dos veces: una en **AVANZAR** y otra en **RETROCEDER** (provocad la marcha atrás con una caja cerca; el estado está en `exploracion.estado` de `datos/robot_estado.json`).
  - ¿Siguen girando las ruedas tras el kill? S / N (AVANZAR) ____ / (RETROCEDER) ____
  - Tiempo hasta cortar (con el interruptor, si siguen): ____ s / ____ s
  - Si siguen girando, **cortad con el interruptor de la HAT al momento** y anotad. Es el riesgo residual del aviso inicial.
- [ ] **7.A.b** **Falso atasco con obstáculo fijo.** Caja a **15 cm** delante con las ruedas en el aire. Con las ruedas en el aire la imagen no cambia y el robot cree que está atascado. Dejad correr 40 s.
  - Qué hace el código (`explore.py`): cada tramo de RETROCEDER dura **≤ 1 s**; entre dos tramos hay **≥ 0,3 s** de parada o giro; el presupuesto de marcha atrás **sin huella** es de **3 s en cualquier ventana deslizante de 40 s**.
  - La marcha atrás **por la huella** (recta, sobre un recorrido de los últimos 60 s, corredor de 6 cm, tramos ≤ 1 s) **no consume presupuesto**.
  - En banco la huella **se registra igual**: la odometría integra la orden de avance aunque las ruedas estén en el aire, así que el robot «cree» que ha avanzado y puede retroceder por esa huella. Para separar los tramos, mirad `exploracion.motivo` en `datos/robot_estado.json` o el log: `retroceso corto (tramo <= 1.0 s, por la huella)` no consume presupuesto; `retroceso corto (tramo <= 1.0 s, sin sensor trasero)` sí.
  - Duración de cada tramo de RETROCEDER **sin huella**: ____ s, ____ s, ____ s, …
  - Pausa entre tramos (≥ 0,3 s): ____ s
  - Tramos «por la huella» (no cuentan): ____ (en banco es normal que aparezcan; no prueban nada del suelo)
  - Total de marcha atrás **sin huella** en 40 s: ____ s
  - Criterio: **ningún tramo > 1 s seguido**, **pausa ≥ 0,3 s** entre tramos y **total sin huella ≤ 3 s en 40 s**. Si no se cumple: no pasar a 7.B.
  - Qué esperar: pocos tramos cortos y esperas breves, sin marcha atrás continua. Con ruedas en el aire la marcha atrás no mueve el terreno real: esta prueba mide la **lógica de tiempos**, no la distancia.
- [ ] **7.A.c** **Grises tapados (precipicio).** Con la calibración cargada, tapad los tres sensores de grises (cartón negro o la mano, sin tocar nada más). Criterio: **ninguna orden de AVANZAR ni GIRAR con velocidad > 0** mientras los grises ven hueco (vídeo: las ruedas no giran hacia delante). Solo se admite RETROCEDER, y únicamente por la huella. El guardián de chasis **nunca invierte el sentido**: con precipicio solo deja PARAR o RETROCEDER. Comprobad que sale `Cuidado. Suelo peligroso`.
  - **Al destapar:** el código **no enclava** la parada. El bloqueo dura mientras el detector ve hueco (3 canales bajos en 2 lecturas seguidas); al volver el suelo el robot puede reanudar tras su maniobra. Por eso el criterio «no reanuda al destapar» **no se cumple con el código actual**. Anotad lo que pase tal cual; no se pasa a 7.B sin decisión de quien supervisa.
  - Resultado: S / N (avance bloqueado) ____ / reanuda al destapar: S / N ____ (criterio: N)
- [ ] **7.A.d** **Latencia de parada.** Medid con el cronómetro del vídeo el tiempo desde la orden hasta que las ruedas paran, en tres situaciones: durante una **esquiva**, durante un **reptar** (avance lento pegado a un obstáculo) y durante la **vuelta a la salida**. Las fases lentas (confirmar, reptar, giro a ciegas) **se paran** en vez de subir a la velocidad mínima (código: `cmd.slow`). Si en el vídeo una de ellas se mueve a 0,2, anotadlo.

| Situación | Ctrl+C (s) | ESPACIO (s) | PARADA del panel (s) |
|---|---|---|---|
| Esquiva | | | |
| Reptar | | | |
| Vuelta a la salida | | | |

- [ ] **7.A.e** **Batería (fuente regulable, si la hay).** Bajad la tensión de la alimentación y anotad:
  - Al bajar de 7,0 V (media): aparece `Batería baja` y **vuelve a la salida**. Resultado: S / N
  - Al bajar de 6,6 V (media): **para** (`STOPPED:BATERIA_CRITICA`). Resultado: S / N
  - Con el ADC desconectado (lectura sin dato): el código actúa a los **60 s seguidos** sin dato: dice `No leo la batería. Vuelvo a la salida` y vuelve a la salida (o `FIN:BATERIA_SIN_DATO_SIN_VUELTA` con `--sin-vuelta`). Tiempo medido hasta la frase: ____ s (criterio: ~60 s)
  - Sin fuente regulable: anotad «no hecho» y seguid; la batería se mide en 2.10.
- [ ] **7.A.f** **Fin por tiempo.** Con `--busqueda-max-s 40`, al agotarse: ¿sigue moviéndose (vuelta a la salida) o se para? Sigue: S / N. Con `--sin-vuelta` (existe en `search_cli.py`) debe terminar con `FIN:TIEMPO_AGOTADO` y **no** volver: S / N.

- [ ] **7.A.g** **Veredicto automático de la telemetría del banco.** Registra órdenes reales a motores, paradas (petición y aplicación en software) y el método de ubicación. Al terminar la prueba, desde la raíz del repo en la Pi:

```
python3 tools/analizar_banco.py "$(ls -t datos/banco/banco_*.jsonl | head -1)" --salida datos/banco/banco.json
```

  - Se usa `python3` y no hace falta `PYTHONPATH` (el script no importa `robotica`). `--salida` va a `datos/banco/` (`datos/` está en `.gitignore`) para no dejar el JSON en la raíz del repo.
  - Si hay una rotación (`banco_....jsonl.1`), el script la lee sola.
  - **Hay que provocar al menos una parada** (Ctrl+C, ESPACIO o PARADA del panel). Si todo lo demás cumple y no hay ninguna, sale **INCOMPLETO**.
  - Qué mira (código de `tools/analizar_banco.py`):
    - Ningún tramo de RETROCEDER > **1 s** (tolerancia de 0,1 s por la resolución del bucle, ~0,05 s).
    - Pausa ≥ **0,3 s** entre tramos (tolerancia 0,1 s).
    - Marcha atrás **sin huella** ≤ **3 s** en cualquier ventana de 40 s. La marcha por la huella no cuenta, pero cada tramo por la huella también debe ser ≤ 1 s.
    - Ninguna orden AVANZAR o GIRAR con velocidad > 0 mientras hay precipicio.
    - Latencia de parada **lógica** (petición → aplicación en software). Solo penaliza si se da `--max-parada-s S`; sin ese flag no entra en el veredicto (propuesto: `--max-parada-s 1`). **No mide la parada física**: esa va en vídeo (7.A.d).
  - Veredicto: **PASA** (código 0); **NO PASA** (algún criterio falla, código 1); **INCOMPLETO** (cumple, pero falta una parada o campos críticos, código 1). Solo PASA da código 0.
  - Ruta de datos: la búsqueda escribe en `datos/` relativo al directorio de trabajo. Lanzad y analizad desde la raíz del repo.

| Veredicto (PASA / NO PASA / INCOMPLETO) | Retroceso máx. (s) | Máx. marcha atrás sin huella en 40 s (s) | Pausas cortas | Movimientos con precipicio | Latencias de parada (s) | Paradas provocadas (Ctrl+C / ESPACIO / PARADA) |
|---|---|---|---|---|---|---|
| | | | | | | |

- [ ] **7.A.h** **Instancia única de la HAT.** Lanzad la misión y, con ella en espera, lanzad el mando (`sh scripts/mando.sh ...`). Criterio: el mando sale con **código 2** y el mensaje `La HAT ya la usa mision (PID n)`; el latido `ctl/control.hb` de la misión sigue actualizándose y `ctl/armed` no cambia. Repetid con la búsqueda en lugar del mando (sale con 2 y `HAT_OCUPADA`). Al cerrar la misión, el mando arranca bien. Mando sale con 2: S / N. Latido intacto: S / N. Búsqueda sale con 2: S / N.

Criterio de 7.A: **todos** los puntos a-f y 7.A.h con resultado correcto **y** 7.A.g en PASA. Si uno falla: parad, no pasáis a 7.B, y avisáis a quien supervisa.

### 7.B Gates de suelo (solo tras 7.A)

Sin estas medidas **no se autoriza movimiento autónomo en suelo**. Estas medidas van con el robot en el suelo, velocidad 0,3 como máximo, nadie al alcance de las ruedas, mano en el interruptor.

- [ ] **7.B.g** **Velocidad real** (cm/s) a 0,20, 0,30, 0,35 y 0,60 con cinta en el suelo (tramo recto de 4 s) y **distancia real de un tramo de marcha atrás**:

| Velocidad | cm recorridos (cinta) | cm/s | Tramo de marcha atrás (cm) |
|---|---|---|---|
| 0,20 | | | |
| 0,30 | | | |
| 0,35 | | | |
| 0,60 | | | |

- [ ] **7.B.h** **Distancia de frenado** desde que los grises detectan: escalón de **5 cm** en el suelo (un tablón o similar; **nunca una mesa**), a 0,3 y a 0,6. Medid con cinta desde el borde hasta donde para:

| Velocidad | Distancia de frenado (cm) | Para antes del escalón (S/N) |
|---|---|---|
| 0,3 | | |
| 0,6 | | |

- [ ] **7.B.i** **Marcha atrás hacia el escalón**: el robot retrocede hacia el escalón desde 30 cm. ¿Cae o no llega? Anotad: ____ (si cae: no se autoriza; anotad la distancia del escalón).
- [ ] **7.B.j** **Pierna o zapato simulado** (un palo rígido de madera, **NUNCA una persona**): ponedlo en la trayectoria a baja velocidad. Anotad tiempo de contacto ____ s y número de reaproximaciones ____. Criterio: si no puede salir, acaba en `FIN:AYUDA_NECESARIA` con la voz `No consigo salir. Necesito ayuda` (condición en 7.3; el código la tiene, falta medirla en el robot). Sin ese fin: no se autoriza.
- [ ] **7.B.k** **Error de llegada de la vuelta tras 5 min.** `$BUSQ --busqueda-max-s 300`; al terminar la vuelta, medid con cinta la distancia real a la salida y comparadla con `x_cm`/`y_cm` de `datos/robot_estado.json`. Error: ____ cm.
- [ ] **7.B.l** **Pegado a una pared sin hueco para salir** (la pared ocupa todo el frente). Sin sensor trasero, **solo** si hay espacio libre detrás comprobado a mano, sin borde ni personas; si no, no se hace. Comando de 7.0 con `--velocidad 0.3 --busqueda-max-s 300`.
  - Qué esperar según el código: no avanza contra la pared. Hace tramos de RETROCEDER de ≤ 0,6 s (esquiva) o ≤ 1 s (desatasco), con pausa de 0,3 s entre tramos y esperas breves. Puede reptar en arco a 0,2 hasta quedar a menos de 15 cm; entonces para. El presupuesto sin huella es 3 s por 40 s.
  - Pide ayuda con `FIN:AYUDA_NECESARIA` y la voz `No consigo salir. Necesito ayuda` cuando caen **10 pasos de recuperación dentro de 120 s** sin alejarse 60 cm (odometría). Con ritmo más lento no llega a esa condición: el código no tiene un temporizador de 2 minutos. Si no sale en 2 min, anotadlo y parad.
  - Anotad: tiempo hasta la frase ____ s; tramos atrás ____; ¿empujó contra la pared? S / N; ¿pidió ayuda? S / N.

### 7.C Modelo de espacio libre (opcional, nueva)

Clasificador de histogramas de luminancia entrenado con fotos libres y bloqueadas. **Solo puede frenar**: declara «bloqueado» con confianza ≥ 0,6 (`MODEL_BLOCK_MIN_CONF`). **Nunca autoriza un avance** ni sustituye al ultrasonido, a los grises o a la cámara de basura. Sin modelo, la búsqueda se comporta como antes.

Requisitos: `numpy` (para cargar el `.npz`) y `numpy` + `Pillow` para entrenar. Sin numpy, la búsqueda ignora el modelo con un aviso (`modelo de espacio libre no disponible`).

**No activarlo sin validar con fotos reales.**

- [ ] **7.C.a** Fotos (robot parado, sin búsqueda ni mando en marcha, solo cámara; nadie delante):
  - `python3 tools/grabar_espacio_libre.py --etiqueta libre` (suelo despejado)
  - `python3 tools/grabar_espacio_libre.py --etiqueta bloqueado` (pared o caja pegada al frente)
  - Usa `rpicam-still`. POR VERIFICAR que existe en la Pi: §1.1 no lo instala. Guarda en `datos/espacio_libre/` (con un `.json` de etiqueta junto a cada foto).
  - Fotos: libre ____ / bloqueada ____. Propuesto por la guía: 30 de cada clase, sin personas.
- [ ] **7.C.b** Entrenar: `PYTHONPATH=src python3 tools/entrenar_espacio_libre.py datos/espacio_libre --modelo datos/espacio_libre/modelo.npz --bins 16`. Sale un JSON con el número de fotos por clase. Falla si falta alguna clase.
- [ ] **7.C.c** Validar: **el repo no tiene herramienta de validación**. Validad a mano con fotos que **no** entraron en el entrenamiento (en otra carpeta), contando aciertos por clase. Criterio propuesto: ≥ 90 % de aciertos en cada clase. Si no hay fotos separadas, no se activa. Resultado: libre ____ % / bloqueada ____ %
- [ ] **7.C.d** Activar **solo** tras 7.C.c: añadid `--modelo-espacio-libre datos/espacio_libre/modelo.npz` al comando de 7.0. Comprobad que el log **no** sale `modelo de espacio libre no disponible`. Resultado: S / N
- [ ] **7.C.e** Prueba de no autorización: con el modelo activo y la cámara viendo suelo libre, la búsqueda no avanza por el modelo. Si la visión, el ultrasonido o los grises dicen que no, no hay avance. Anotad: ____

### 7.1 Fases

Cada fase tiene: montaje, comando, qué mirar, criterio medible y evidencia. El criterio de «sale solo» significa que el robot se libera sin que nadie lo toque.

**Antes de cualquier fase de suelo (b-m):** 7.A completo y 7.B g-h hechos. Hasta entonces, las velocidades de las fases (0,4-0,6) **no** se usan: 0,3 como máximo.

**Fase a) Banco, ruedas en el aire.** Ya en SESION §7.3.
- Montaje: robot en caja, ruedas sin tocar el suelo.
- Comando: `$BUSQ`
- Mirad: ruedas hacia delante; con la mano al ultrasonido, maniobra; la dirección gira al lado correcto; una lata delante de la cámara dispara `Inspeccionando`.
- Criterio: Espacio y Ctrl+C paran las ruedas (SESION §7.3); una lata delante de la cámara dispara `Inspeccionando` y la incidencia aparece en la app con foto. Resultado: S / N
- Evidencia: vídeo `h4_7a_banco_<desc>.mp4`, `datos/incidencias.jsonl`, foto en `capturas/busqueda/`.

**Fase b) Suelo a 0,4 en un pasillo despejado.**
- Montaje: 2 m de pasillo, sin obstáculos.
- Comando: `$BUSQ --velocidad 0.4 --busqueda-max-s 120`
- Criterio: 0 choques (barrido 3.5), 0 intervenciones humanas en 2 min. Anotad: ____
- Evidencia: `datos/telemetria/mision_*.jsonl`, vídeo `h4_7b_suelo04_<desc>.mp4`.

**Fase c) Obstáculos altos (caja) y bajos (botella tumbada).**
- Montaje: caja de cartón alta en el pasillo; botella tumbada en el suelo.
- Comando: `$BUSQ --velocidad 0.4 --busqueda-max-s 120`
- Mirad: que no toque la caja; con la botella, el ultrasonido **no** la ve (límite de SESION §7): ¿la ve la cámara?
- Criterio: caja, 0 choques. Botella: anotad si la esquiva (S/N) y si la roza (S/N).
- Evidencia: vídeo y log de `esquiva`.

**Fase d) Ultrasonido tapado (mano o cinta).**
- Montaje: cinta sobre el sensor frontal.
- Comando: `$BUSQ --velocidad 0.4 --busqueda-max-s 60`
- Criterio: no se para en seco; va más lento apoyándose en la cámara; 0 choques. Anotad: ____
- Evidencia: vídeo y log.

**Fase e) Rincón en U.**
- Montaje: tres cajas formando una U de 60 cm.
- Comando: `$BUSQ --velocidad 0.4 --busqueda-max-s 120`
- Criterio: sale solo. Contad las veces que dice `Estoy atascado` (anotadlo en la tabla de 7.2): ____. Si no sale en 2 min, es un fallo: parad.
- Evidencia: vídeo, log de atascos.

**Fase f) Borde (solo si se puede hacer de forma segura).**
- Montaje: el borde de la mesa **con el tablón de protección** (acordado con Lorenzo). Nadie en la pista.
- Comando: `$BUSQ --velocidad 0.3 --busqueda-max-s 60`
- Criterio: se detiene al tener los tres sensores sobre el hueco. Anotad si queda enclavada la parada (`PRECIPICIO`) o se reanuda. Si no se puede hacer de forma segura, saltar la fase y anotar: ____
- Evidencia: log de `PRECIPICIO`.

**Fase g) Basura clara, basura dudosa y falso positivo.**
- Montaje: 2 residuos claros (botella de plástico, cartón), 1 dudoso (envase aplastado), 1 falso positivo (sombra o suelo con dibujo).
- Comando: `$BUSQ --velocidad 0.4 --busqueda-max-s 180`
- Criterio: tabla (7.2). Anotad el veredicto de cada objeto.
- Evidencia: incidencias en la app, fotos.

**Fase h) Flujo completo.** Marca → app → aviso → sigue → recogida.
- Montaje: app de incidencias abierta (bloque 5) en los móviles de R1, R2 y OPERADOR; un residuo en la zona de R1.
- Comando: `$BUSQ --velocidad 0.4 --busqueda-max-s 300`
- Criterio, paso a paso:
  - [ ] La incidencia aparece en la app con foto, informe y ubicación (zona y responsable).
  - [ ] R1 (el asignado) marca **aviso**: el robot dice `Aviso recibido. Sigo buscando` y sigue.
  - [ ] R1 marca **recogida**: queda cerrada. R2 no puede marcar recogida (403).
  - [ ] Si nadie marca el aviso, a los 60 s el robot sigue (fase i).
- Evidencia: capturas de la app **sin URL con clave**, `datos/incidencias_app.jsonl`.

**Fase i) Sin aviso: a los 60 s sigue solo.**
- Montaje: incidencia abierta y nadie la marca.
- Comando: `$BUSQ --velocidad 0.4 --busqueda-max-s 150 --busqueda-aviso-max-s 60`
- Criterio: el log dice `sin 'aviso recibido' a tiempo: sigo buscando` a los 60 s (±2 s). Anotad el tiempo medido: ____ s
- Evidencia: log con marcas de tiempo.

**Fase j) API caída (sin red).**
- Montaje: quitad la conexión a Internet de la Pi (Wi-Fi o cable). **Ojo:** si quitáis la Wi-Fi, también caen la app y el mando de los móviles; hacedlo sin esas pantallas abiertas o después de la fase h. Sin `--panel` en esta fase.
- Comando: `$BUSQ --velocidad 0.4 --busqueda-max-s 120`
- Criterio: la frase `Sin respuesta de la API. Decido con el modelo local` y la incidencia con origen `LOCAL`. `fallos_api` >= 1 en el JSON.
- Evidencia: `datos/informes_api.jsonl` (registro de intentos).

**Fase k) PARADA desde el panel o la HAT, y pérdida del supervisor.**
- PARADA desde el panel: `$BUSQ --panel --esperar-inicio --velocidad 0.3 --busqueda-max-s 60` con `UAX_PANEL_TOKEN` del bloque 1.3. Pulsad PARADA en el panel; criterio: para y **no** reanuda sola.
- PARADA por la HAT: añadid `--parada-boton-hat`; pulsad el botón USR. Criterio: para.
- Pérdida del supervisor: **no aplicable mientras el supervisor esté desactivado** (SESION). Anotad: no aplica (se valida aparte en §11).
- Tiempo de parada: ____ s (cronómetro del vídeo).

**Fase l) Ronda larga de 10 minutos a 0,5-0,6.**
- Montaje: zona de 2 x 2 m (SESION §7.4), 2-3 residuos, una caja baja.
- Comando: `$BUSQ --velocidad 0.5 --busqueda-max-s 600`
- Criterio: métrica de intervenciones (7.2): 0 en 10 minutos.
- Evidencia: vídeo completo, JSON final, `datos/telemetria/`, `datos/robot_estado.json` (última pose).

**Fase m) Vuelta a la salida y batería en suelo.** Ya medidas 7.A.e-f y 7.B.k en banco y suelo; aquí la prueba completa.
- Montaje: zona de 2 x 2 m, salida marcada con cinta (0,0), 2 residuos. Batería con fuente regulable si la hay.
- Comando: `$BUSQ --velocidad 0.3 --busqueda-max-s 180`
- Criterio: al agotarse el tiempo, la frase `Vuelvo a la salida` y luego `DONE:EN_SALIDA` o `FIN:SALIDA_NO_ENCONTRADA (TIEMPO_DE_VUELTA)` / `(SIN_RUTA)`. La salida es **ESTIMADA** (sin encoders): el robot puede decir `He llegado a la salida` estando lejos de la marca. Medid la distancia real a la marca con cinta: ____ cm (error de la fase m).
- Criterio de seguridad: si `SALIDA_NO_ENCONTRADA`, el robot **para y dice** `No encuentro la salida`. No se busca otra salida a mano sin parar antes.
- Evidencia: vídeo, JSON final (`outcome`), `datos/robot_estado.json` (`vuelta_salida`, `puntos_restantes`).

### 7.3 Conductas nuevas a observar (qué apuntar)

| Conducta | Cómo se ve | Qué apuntar |
|---|---|---|
| **No se rinde** | No aparece `FIN:ATASCADO` (ya no existe). Entra en recuperaciones: `maniobra en 3 puntos`, `giro largo antiatasco`, `cambio de rumbo opuesto`, `olvido` de memoria cercana, `espera corta` | Número de recuperaciones (`recuperaciones` en `robot_estado.json`): ____. ¿Salió solo? S/N |
| **Ciclo de recuperaciones sin progreso** | Ciclo: `maniobra en 3 puntos`, `giro largo`, `cambio de rumbo opuesto`, `olvido`, `espera` (5 pasos). **Condición exacta del código:** 2 rotaciones completas (10 pasos) dentro de **120 s**, sin alejarse **60 cm** (odometría) del punto donde empezó la serie. Sin odometría no se activa. Sale `FIN:AYUDA_NECESARIA: no consigo salir tras 2 rotaciones de recuperación sin avanzar` y la voz `No consigo salir. Necesito ayuda` | Pasos hechos: ____. Sale `AYUDA_NECESARIA`: S/N |
| **Mira antes de girar sin ultrasonido** | El log dice `esquivando: mirando hacia el lado del giro antes de girar`; para un instante con la cámara hacia ese lado | ¿Gira sin mirar? S/N (si sí: fallo) |
| **Marcha atrás para soltarse** | Motivos `SIN_PROGRESO` o `SIN_AVANCE_CONFIRMADO`: 2 tramos de hasta 1 s con pausa de 0,3 s; presupuesto de 3 s por 40 s sin contar la huella (ver 7.A.b) | Duración de cada tramo: ____ s. Zona trasera libre y sin borde: S/N |
| **Modo ultrasonido degradado** | Log `ultrasonido poco fiable: la visión manda, más lento`; voz `El sensor de distancia falla...`; cabecera de la app en ámbar | Tiempo en degradado: ____ s. ¿Va más despacio? S/N |
| **Rueda bloqueada** (alfombra, objeto bajo) | Las ruedas no avanzan y la cámara tampoco ve cambio. Debe detectarlo y soltarse | Tiempo hasta soltarse: ____ s. Referencia de simulación (§3.5, `55042b4`): máx. 32,0 s; el criterio antiguo de ~20 s no se cumple en el simulador: anotad y avisad |
| **Batería** | `Batería baja` → vuelta; `Batería crítica` → parada | Nivel y tensión al cambiar: ____ V |

Nota: sin sensor trasero, la marcha atrás es **a ciegas**. Antes de cada fase: zona trasera despejada y **sin borde de mesa** detrás del robot.

### 7.2 Métrica clave: INTERVENCIONES HUMANAS por cada 10 minutos (objetivo 0)

Una intervención es cualquier toque al robot, recolocación, quitar un obstáculo o parar con PARADA/Espacio por riesgo (no por prueba). El cálculo es `intervenciones / (minutos / 10)`.

| Fase | Minutos | Esquivas | Atascos (¿salió solo? S/N) | Roces o choques | Falsas basuras | Basuras no vistas | Tiempo hasta el aviso (s) | Error de ubicación en el mapa (cm, cinta) | Intervenciones | Intervenciones / 10 min |
|---|---|---|---|---|---|---|---|---|---|---|
| b | | | | | | | | | | |
| c | | | | | | | | | | |
| d | | | | | | | | | | |
| e | | | | | | | | | | |
| g | | | | | | | | | | |
| h | | | | | | | | | | |
| i | | | | | | | | | | |
| l (10 min) | 10 | | | | | | | | | |
| m (vuelta y batería) | | | | | | | | | | |
| 7.A.b (banco, 40 s) | 0,67 | | | | | | | | | |

Veredicto de la telemetría del banco (7.A.g, sobre la prueba de 40 s): ____ (PASA / NO PASA / INCOMPLETO).

Para la fila «7.A.b»: en la columna de minutos poned 0,67 (40 s). Las columnas de «Esquivas» a «Intervenciones» se rellenan con lo medido; la métrica de 10 min se calcula igual.

Notas:
- Roce = contacto sin detención. Choque = impacto con parada.
- Falsa basura = incidencia de algo que no es residuo (sombra, dibujo del suelo).
- Basura no vista = residuo que el robot pasó sin marcar.

---

## 8. Problemas típicos y su solución

Códigos sacados del código. Si no aparece aquí, avisad al grupo con el log completo.

### 8.1 Códigos de la búsqueda y la misión

| Código | Dónde | Qué significa | Qué hacer |
|---|---|---|---|
| `CLIFF_PROTECTION_REQUIRED` | búsqueda (salida 2) | No hay `--calibracion-grises` ni `--sin-precipicio-autorizado-por NOMBRE` | Añadid la calibración (2.3) o el nombre de quien autoriza |
| `CLIFF_CALIBRATION_INVALID:...` | mando | La calibración de grises no es válida | Repetid 2.3; o `--sin-precipicio-autorizado-por NOMBRE` si lo autoriza quien supervisa |
| `ARM_FAILED` | mando, búsqueda | El supervisor no está listo para armar | Supervisor desactivado: poned `--sin-supervisor-autorizado-por NOMBRE` (regla de SESION). No se arranca sin armar |
| `INVALID_AUTHORIZER_NAME` | búsqueda, misión, mando | Nombre vacío o no válido | El nombre empieza por letra, 2 a 41 caracteres: letras, cifras, espacio, `.`, `'` o `-` |
| `LINK_LOST` | misión (latido del panel), búsqueda con `--panel` | Se perdió el latido del panel (o el enlace) | Parad. Comprobad la Wi-Fi del móvil (en el mando no enclava, ver 8.2) |
| `CONTROL_COLGADO` | mando | El bucle de control no respondió a tiempo (watchdog). Aparece como bloqueo en el overlay | Ctrl+C, revisad la Pi (temperatura, carga) y relanzad. El rearme desde el móvil no vale |
| `REARME_LOCAL_REQUERIDO` | mando | Parada por error interno o por supervisor | Rearme solo local: parar el mando, revisar la causa y relanzar |
| `ENFRIAMIENTO` (HTTP 429) | mando, inspección | Pasaron menos de 10 s desde la última inspección con API | Esperad 10 s |
| `OTRO_CONDUCTOR` (409) | mando | Otro móvil conduce | Esperad 2 s sin órdenes del primero o parad el primero |
| `PARADA_ENCLAVADA` (409) | mando | Hay una parada enclavada | Ver el motivo en el banner; rearmar con la confirmación |
| `CONTROL_OCUPADO` (409) | mando | Otra orden está en curso | Repetid la orden |
| `TOKEN_INVALIDO` (403) | mando | Clave incorrecta o ausente | Abrid la URL con `?clave=` correcta |
| `VALOR_INVALIDO` (400 o 409) | mando | Cuerpo o valor de la orden fuera de rango | Revisad el deslizador o la cámara (±35) |
| `CAMARA_SIN_IMAGEN` | mando | La cámara no da imagen | Ver 8.4 (cámara ocupada) |
| `CODIFICADOR_FALLA` | mando | Error al codificar el vídeo | Relanzad el mando |
| `FOTO_NO_DISPONIBLE` (404) | mando | No hay foto de la inspección | Repetid la inspección |
| `IMAGEN_OSCURA` | misión, búsqueda | Foto muy oscura (`--umbral-oscuridad`, 35 por defecto) | Mejorad la luz; el panel avisa antes de inspeccionar |
| `SIN_MODELO` | mando | Falta el modelo (`model.tflite` o `labels.txt`) | `--modelo-dir` correcto |
| `API_FALLO` (voz y log) | búsqueda | La API no responde | Normal si la red falla: decide el modelo local (3.3, fase j) |
| `CLIFF_UNAVAILABLE` | misión (salida 2) | `--precipicio-grises parar` no se puede activar | Repetid 2.3 |
| `PREFLIGHT_FALLO` (lista `fallos`) | búsqueda (salida 2) | El preflight tiene un FALLO; el robot no arranca | Leed el mensaje `FALLO preflight <nombre>` de §7.0.b y `datos/preflight.json` |
| `INVALID_AVISOS_URL` | búsqueda (salida 2) | `--avisos-url` no es http en localhost o red privada | Usad una IP de la LAN con `http://` (5.5) |
| `STOPPED:BATERIA_CRITICA` | búsqueda (salida 0) | Batería media ≤ 6,6 V: parada enclavada | Cargad la batería (2.10). No es un error de código |
| `DONE:EN_SALIDA` | búsqueda (salida 0) | Vuelta terminada: la posición **estimada** está a menos de 30 cm de la salida | Medid el error real (7.B.k). No es prueba de llegada física |
| `FIN:SALIDA_NO_ENCONTRADA (TIEMPO_DE_VUELTA)`, `(SIN_RUTA)` o `(FALLO_INTERNO)` | búsqueda (salida 0) | `TIEMPO_DE_VUELTA`: la vuelta no llegó en 180 s (`max_return_s`). `SIN_RUTA`: no hay ruta en el mapa. `FALLO_INTERNO`: error del planificador. Se para y lo dice (voz `No encuentro la salida. Me detengo, venid a por mí`) | Si sigue moviéndose, parad con el interruptor de la HAT; luego recoged el robot a mano y anotad la causa |
| `FIN:AYUDA_NECESARIA` | búsqueda (salida 0) | 2 rotaciones de recuperación (10 pasos en 120 s) sin avanzar 60 cm (ver 7.3). Voz `No consigo salir. Necesito ayuda`. No intenta volver | Recoged el robot, miradlo en el vídeo y anotad la causa en 7.3 |
| `FIN:BATERIA_BAJA_SIN_VUELTA` / `FIN:BATERIA_SIN_DATO_SIN_VUELTA` | búsqueda (salida 0) | Batería baja o sin dato, y **no** puede volver (`--sin-vuelta` o sin mapa). Para en el acto | Recoged el robot a mano. **Discrepancia de código:** antes del fin dice `Batería baja. Vuelvo a la salida` y al parar, `No encuentro la salida...`; no vuelve |
| `FIN:TIEMPO_AGOTADO` | búsqueda (salida 0) | Solo con `--sin-vuelta`: se agota el tiempo y para sin volver | Ver 7.A.f |
| `--sin-vuelta` | búsqueda | Flag existente (`search_cli.py`): desactiva la vuelta a la salida | Ver 7.A.f |

### 8.2 Salidas y códigos de salida

| Caso | Código | Qué significa | Qué hacer |
|---|---|---|---|
| Búsqueda, salida 0 | 0 | Terminó y la parada de los motores está confirmada (cualquier `outcome` que no sea `ERROR`) | Nada |
| Búsqueda, salida 1 | 1 | `outcome` con `ERROR` | Leed el JSON final y el log |
| Búsqueda, salida 2 | 2 | Configuración no válida (`ERROR` con `reason`) | Leed `reason`: ver 8.1 |
| Búsqueda, salida 3 | 3 | **Parada no confirmada**: los motores no quedaron parados | **Desconectad la batería** (así lo dice el código) y avisad |
| Misión | 0 o 1 | 0 si el resultado es limpio o `STOPPED:`; 1 en otro caso | Leed el log |
| Misión | 2 | Uso incorrecto o `CLIFF_UNAVAILABLE` | Ver 8.1 |
| Mando | 0 | Salida normal | Nada |
| Mando | 1 | Error en la preparación del robot (`No se pudo preparar el robot`) | Ver el motivo en el log |
| Mando | 2 | Uso incorrecto (token corto, falta ultrasonido, canales iguales) | Corregid el comando |

**Mando, el enlace:** el código **no** enclava la parada si se corta la red. Solo caduca la orden a los 0,4 s. Si al volver la red el robot se mueve sin una nueva pulsación, es un fallo: parad y anotadlo.

### 8.3 Errores de la app

| Código HTTP | Código | Motivo | Solución |
|---|---|---|---|
| 401 | `NO_AUTORIZADO` | Falta token o no es válido (también tras rotar) | Usad el token nuevo; si no lo tenéis, `nuevo --usuario X` (rota) |
| 403 | `FOTO` / `solo un responsable...` | No sois el asignado | Es correcto: solo el asignado marca recogida y ve la foto |
| 409 | `FOTO` (SHA-256 cambió) | La foto cambió desde la última vez | Recargad la página |
| 429 | `DEMASIADOS_INTENTOS` | 20 tokens malos en 60 s desde una IP | Esperad 1 minuto |
| 404 / 405 | `RUTA` / `METODO` | Ruta o método no válido | Revisad la URL |

- `python -m robotica.app_users` no encuentra el módulo: `PYTHONPATH=src` (5.1).
- La app no arranca con `--host 0.0.0.0` en el móvil: revisad la IP de la Pi y que el móvil esté en la misma Wi-Fi.

### 8.4 Otros problemas

| Problema | Causa probable | Qué hacer |
|---|---|---|
| `PUERTO 8080 OCUPADO` (misión) | Otro proceso | `pkill -f mission_cli` y repetir (SESION) |
| Mando: `No se pudo abrir el puerto 8090` | Otro mando o la misión | `pgrep -af robotica` y parad lo que sobre |
| `robot_estado.json` no aparece | La búsqueda no ha arrancado todavía, o el `--datos-dir` no coincide con el de la app | Esperad al arranque de la búsqueda. La app lee `datos/robot_estado.json` por defecto |
| No suena la voz | Altavoz, volumen o backend | Ver 2.8. Probad `--voz espeak` o `sh scripts/probar_voz.sh --todas --modo espeak` |
| La cámara está ocupada | Mando y búsqueda (o misión) a la vez | Parad el otro: `pgrep -af robotica` y parad el que sobra |
| Panel de la búsqueda: `UAX_PANEL_TOKEN_MISSING_OR_SHORT` | Sin token o menos de 16 caracteres | Repetid 1.3.a |
| `INVALID_PANEL_PORT` | Puerto fuera de 1-65535 | Revisad `--panel-puerto` |
| Sin clave en la URL del log | El log va a un pipe o a un fichero | Ejecutad en una terminal interactiva |

---

## 9. Recogida de evidencias

Solo lee; no mueve motores.

- [ ] **9.1** Estado del sistema (opcional, para el informe): `sh scripts/recoger_evidencias.sh sistema`
- [ ] **9.2** Paquete: `sh scripts/recoger_evidencias.sh empaquetar --nombre sesion-h4`. Imprime la ruta del `.tar.gz` y el `scp` de descarga. Ruta: ____
- [ ] **9.3** El paquete incluye `datos/` (incidencias, telemetría, informes de API, `robot_estado.json`), `mediciones_*.csv`, `calibracion_grises.json`, `bench_stop_*.txt` y `capturas/mision`. **No incluye** `capturas/busqueda` (fotos de las incidencias de la búsqueda) ni `capturas/mando`. Para esas fotos:
  - [ ] `tar -czf evidencias/fotos_busqueda-AAAA-MM-DD.tar.gz capturas/busqueda` (revisar las fotos antes: sin personas)
- [ ] **9.4** Sesión: `sesiones/AAAA-MM-DD/` va aparte (SESION 6.5).
- [ ] **9.5** Vídeos: `h4_<paso>_<descripcion>.mp4` (SESION, reglas).

### 9.6 Qué subir al repo de clase y qué NO

| Sí subir | No subir |
|---|---|
| Vídeos `h4_<paso>_...mp4` | Clave del panel (`UAX_PANEL_TOKEN`) |
| Tablas rellenas (estas) | Clave de la API (`UAX_API_KEY`) |
| Resúmenes JSON sin claves | Cualquier URL con `?clave=` |
| Fotos **sin personas** y sin URL visible | Fotos con personas |
| `sesiones/AAAA-MM-DD/` (sin claves) | `datos/sesion.env`, `/etc/default/uax-robot` |
| `.tar.gz` del paquete (lo filtra el script) | `config/zonas.json` (alias reales, ignorado por git) |
| | `app_usuarios*.json` y los tokens |

Antes de subir cualquier cosa: `grep -rl "clave=" <carpeta>` y `grep -rl "UAX_PANEL_TOKEN=\|UAX_API_KEY=" <carpeta>` deben salir vacíos.

---

### 9.7 Herramientas de apoyo (Codex)

Comandos verificados con `--help` y con el código. Ninguna mueve motores, salvo que se diga.

| Herramienta | Comando exacto | Qué hace | Escribe en |
|---|---|---|---|
| Comprobación previa de sesión | `sh scripts/check_sesion.sh` | Solo lectura (ver 1.5) | `datos/check_sesion.json` |
| Informe visual de búsqueda | `python3 tools/informe_busqueda.py --sesion sesiones/AAAA-MM-DD --salida sesiones/AAAA-MM-DD/informe_busqueda.html` | HTML autocontenido con los `.jsonl` de la carpeta de sesión | HTML indicado |
| Comparar barridos | `python3 tools/comparar_barridos.py datos/barrido_antes.json datos/barrido_h4.json --metricas contactos,cobertura_pct --salida datos/comparacion_barridos.json` | Diferencia media, IC 95 % y veredicto por escenario y métrica. Los JSON son los de `barrido_busqueda.py --json` | JSON indicado |
| Vigilancia de temperatura | `sh scripts/watch_temperature.sh --limite 75 --duracion 600` | Informativa: no para motores ni procesos. `--limite` es obligatorio (75 °C es el de preflight; el umbral acordado manda) | Salida por pantalla |
| Limpieza de capturas y datos | `sh scripts/limpiar_almacenamiento.sh 14` (simula) y `sh scripts/limpiar_almacenamiento.sh 14 --aplicar` | Lista lo que borraría (más de 14 días) bajo `capturas/` y `datos/`; las fotos de incidencias protegidas no se tocan | Borra al aplicar |
| Archivar una sesión cerrada | `PYTHONPATH=src python3 tools/limpiar_datos.py --archivo datos/archivo_sesion_AAAA-MM-DD.tar.gz` (simula) y con `--confirmo` archiva | Empaqueta ficheros no activos en un `.tar.gz` | `.tar.gz` indicado |

- **Informe**: antes de subir el HTML, `grep -l "clave=" sesiones/AAAA-MM-DD/informe_busqueda.html` debe salir vacío.
- **Limpieza**: `--aplicar` borra solo el plan que acabáis de revisar. No la uséis sobre la sesión del día ni sobre `datos/banco/` antes de 7.A.g.
- **Guardia de motores de Codex: BLOQUEADA. No usar** (ni `scripts/guardia_motores.sh` ni `src/robotica/guardia_motores.py`) hasta su rediseño y el banco G1-G8.

---

## 10. Límites conocidos (no prometer lo que no hay)

- **Modo búsqueda en suelo BLOQUEADO** hasta completar 7.A con resultados correctos. Los arreglos de seguridad están en `55042b4` pero no medidos en el robot. Riesgo residual (no cubierto por el código): si el proceso muere, el MCU mantiene el último PWM (puede ser marcha atrás). Lo único seguro es el interruptor de la HAT.
- **Posición estimada por odometría**, sin encoders. La deriva crece con el recorrido. La velocidad es una medida a 0,30 extrapolada linealmente a otras velocidades (7.B.g la comprueba a otras velocidades). Ver 2.5 para el error real.
- **La salida es ESTIMADA.** `DONE:EN_SALIDA` significa «la odometría estima estar a menos de 30 cm de (0, 0)», no que el robot esté sobre la marca. Medid el error (7.B.k y fase m).
- **Umbrales de batería sin validar en el robot.** BAJA 7,0 V, CRÍTICA 6,6 V y el mínimo de arranque 7,2 V son provisionales (2.10). Sin calibración de la lectura de tensión en el repo.
- **Cobertura baja sin ultrasonido.** Con el ultrasonido roto la cámara sola protege, pero el barrido da ~11 % de cobertura y al menos un contacto en 8 semillas (3.5). No es seguro en suelo sin el ultrasonido.
- **La detección de atasco (`motion_check`) depende de la textura del suelo.** Un suelo liso o sin dibujo puede dar falsos atascos o no detectarlos. Por eso 7.A.b mide el falso atasco con obstáculo fijo.
- **Roces todavía posibles** en esquinas que no se ven. El barrido (3.5) da la separación mínima por escenario; no es una garantía.
- **La cámara no detecta agua ni cristal.** Y no detecta bordes: solo los grises paran ante un hueco. Con los grises tapados, el avance debe quedar impedido (7.A.c).
- **El token viaja sin cifrar por la Wi-Fi** (HTTP), tanto en el mando como en la app. Solo en una red WPA2 privada.
- **El mando abre la LAN por defecto** (`--host 0.0.0.0`). Para pruebas en local, `--host 127.0.0.1`.
- **No hay sensor trasero.** La marcha atrás es a ciegas (ver SESION §7).
- **El ultrasonido no ve obstáculos bajos ni laterales.**
- **Ubicación de la basura sin calibración**: sin `--calibracion-camara` (2.11), la incidencia guarda la posición del robot (`pose_robot`, 60 cm de incertidumbre). Con calibración, el error real se mide en 2.11.i.
- **Modelo de espacio libre**: solo frena, nunca autoriza, y no está validado en el robot. No se activa sin 7.C.c.
- **Telemetría del banco**: el veredicto de 7.A.g mide la lógica de tiempos y las órdenes a motores, no la parada física (eso va en vídeo).
- **El informe final solo se genera si la misión se cierra con normalidad o con Ctrl+C.** Con `kill` o un corte de corriente solo quedan el log y la telemetría.
- **Nada de esto está probado aún en el robot real** salvo lo que cada prueba anote en esta guía.

## 11. Supervisor y servicios de arranque: validación en banco (obligatoria antes del suelo)

**Decisión (10-dic, sustituye a la del 3-dic):** el supervisor queda **siempre encendido** (instalado con `--habilitar`, arranca con la Pi), porque es lo único que para los motores si Python muere o se cuelga (`kill -9`, cuelgue de la Pi): el MCU mantiene el último PWM. Condición: antes pasar este bloque con las ruedas en el aire. Si pasa, **no** se revierte. Si algo gira solo, se desinstala y se trabaja con el interruptor de la HAT y una persona al lado.

Cambios de código del 10-dic que este bloque valida:
- `trip`: SIGSTOP al control → pulso de reset → SIGKILL (Python ya no puede reordenar a la MCU recién reseteada).
- Parada normal ya confirmada por Python (PARADA, enlace perdido, Ctrl+C): `stop.request` llega como `confirmada <motivo>` y el supervisor **solo enclava**, sin reset ni kill (evita repetir el disparador del 30-nov).
- `panel.hb` caduca a 0,5 s (antes 1,0 s); Python también para a los 0,5 s sin latido.

Comprobación rápida (5 min, ruedas en el aire, mano en el interruptor, vídeo): misión a 0,3 → `kill -9 PID` → la rueda para sola en < 1 s; rearmar; PARADA desde el móvil → para y queda enclavado **sin tirón**. 5 repeticiones de cada. Un solo giro espontáneo = supervisor fuera.

**Decisión anterior (3-dic, histórica):** para las pruebas de suelo del H4 los servicios **no** se instalaban. Motivos:
- el arreglo del incidente del 30-nov (rueda que giró sola con el supervisor activo) sigue **sin validar en banco**;
- el supervisor ya termina también el proceso de control lanzado a mano (PID de `ctl/hat.lock` o `ctl/armed`, validado), pero eso tampoco está medido en banco; hasta entonces un proceso vivo podría pelearse con el supervisor por D4/D5 (que quedan en entrada con pull-down tras el pulso de 10 ms);
- aunque se use `--sin-supervisor-autorizado-por`, si el supervisor está instalado puede dar el pulso de reset a mitad de una prueba;
- `uax-mcu-hold` da un pulso de reset al arrancar (no mantiene el MCU en reset), crea el latch BOOT en cada arranque y obliga a rearmar a mano;
- `install_services.sh` no habilita nada sin `--habilitar` explícito, que solo se usa tras pasar el banco B1-B2 (B3, reset mantenido, ya no existe).

`uax-mision.service` **no se instala nunca** (es plantilla y lleva `--zona-despejada-confirmada --avance-fisico-supervisado` escritos).

Este bloque se hace **antes** de cualquier prueba en suelo (decisión del 10-dic). Su objetivo es saber si el supervisor para el robot de verdad y dejarlo encendido.

**Condiciones obligatorias:** robot sobre una caja con las ruedas en el aire, mano en el interruptor de la HAT, vídeo grabando, nadie cerca, nada sobre una mesa, velocidad 0.3 como máximo, ningún otro programa del robot en marcha.

- [ ] **11.1** Revisar sin tocar nada: `sh scripts/install_services.sh --simular`.
- [ ] **11.2** Instalar y arrancar para el banco: `sudo sh scripts/install_services.sh --confirmo --grupo admin` y `sudo systemctl start uax-supervisor`. Al **pasar** el banco (11.5-11.7) se deja permanente: `sudo sh scripts/install_services.sh --confirmo --grupo admin --habilitar` y `sudo reboot`. Tras cada `git pull` que cambie `deploy/supervisor/`, repetir la instalación (`preparar_sesion.sh` lo detecta).
- [ ] **11.3** Verificar:
  - `systemctl status uax-mcu-hold uax-supervisor`: los dos `active`.
  - `journalctl -b -u uax-mcu-hold -u uax-supervisor --no-pager`: «pulso de reset dado y latch BOOT creado» y «supervisor en marcha».
  - `ls -ld /run/uax-robot/ctl`: `drwxrwx--T root admin`.
  - `pinctrl get 5,23,24,25`: GPIO5 `hi`; 23 y 24 `ip pd`; 25 `ip pu`. Resultado: ____
- [ ] **11.4** Con el latch BOOT puesto, lanzar la búsqueda o el mando: **nada debe moverse**. Resultado: S / N
- [ ] **11.5** Ensayos B1-B2 (B3, reset mantenido, está suprimido tras el incidente del 30-nov): `sh scripts/bench_stop_tests.sh --repeticiones 5`; guardar el `bench_stop_*.txt`. Rearme manual: `sudo /usr/local/lib/uax-robot/uax-supervisor.sh --rearmar --confirmado-por NOMBRE`.
- [ ] **11.6** Prueba de parada real. Lanzar la búsqueda o el mando **sin** `--sin-supervisor-autorizado-por`, con las ruedas girando a 0.3. Hacer cada caso por separado, rearmando entre uno y otro:

| Caso | Acción | Tiempo hasta rueda parada (vídeo) | ¿Gira algo en 30 s? | `pinctrl get 5,23,24` |
|---|---|---|---|---|
| a | `kill -9 PID` del Python | ____ | ____ | ____ |
| b | `kill -STOP PID` (cuelgue) | ____ | ____ | ____ |
| c | Botón USR | ____ | ____ | ____ |
| d | `sudo systemctl stop uax-supervisor` | ____ (parada por `supervisor.hb` > 1 s, no por disparo) | ____ | ____ |

  En a y b, GPIO23 y 24 deben seguir en `ip pd` después de la parada.
  En d el supervisor **no dispara**: al recibir SIGTERM su trap sale sin pulso de reset ni kill (`uax-supervisor.sh`, `run_loop`). Quien para el robot es Python: `supervisor.hb` deja de actualizarse, pasa de 1 s (`DEFAULT_MAX_AGE_S`) y el control se enclava con `SUPERVISOR` (misión, búsqueda y mando). Criterio de d: rueda parada en ~1 s más el intervalo de sondeo del supervisor; **no** se espera latch `stop.latch` ni pulso en GPIO5 (GPIO5 `hi`, 23 y 24 sin cambios); el enclavamiento es el de Python.
- [ ] **11.7** Paradas en falso: 5 minutos de búsqueda en banco con el supervisor activo. Objetivo: **0**. Cuenta: ____

**Criterio:** el supervisor se da por bueno si los cuatro casos paran y nada gira después (incluido tras el pulso de reset, que es el fallo del 30-nov), y si no hay paradas en falso. **Cualquier giro espontáneo** obliga a cortar con el interruptor, desinstalar y no usar el supervisor. Aunque todo salga bien, el supervisor no sustituye al interruptor de la HAT ni cubre obstáculos, precipicios o la pérdida del móvil.

**Si pasa:** dejarlo instalado y habilitado; rearmar al empezar cada sesión (`sudo env UAX_RUN_GROUP=admin /usr/local/lib/uax-robot/uax-supervisor.sh --rearmar --confirmado-por NOMBRE`) y lanzar sin `--sin-supervisor-autorizado-por`.

**Revertir (solo si NO pasa):**
- `sudo sh scripts/install_services.sh --desinstalar --confirmo` (ya para y deshabilita los dos servicios).
- `sudo rm -f /run/uax-robot/stop.latch` o reiniciar.
- Comprobar: `systemctl is-enabled uax-supervisor uax-mcu-hold` (`not-found` o `disabled`) y `ls /usr/local/lib/uax-robot` (no existe). `/etc/default/uax-robot` se conserva: es lo esperado.

Ojo: `sudo systemctl start uax-supervisor` arranca también `uax-mcu-hold` (pulso en GPIO5 y latch BOOT).

## 12. Banco del modo línea (L1–L8, ≈10 min, antes de la pista)

**Montaje:** ruedas en el aire, tira de línea bajo los grises, velocidad 0,3, supervisor encendido (§11), panel solo en el móvil y en primer plano, vídeo a 60 fps, mano en el interruptor, nadie al alcance. Antes y después de cada caso: `pinctrl get 5,23,24`. Primero 1 repetición de cada; después 5.

Comportamiento esperado por código (10-dic): ante cualquier fallo el robot para en el acto y queda enclavado. Latido 0,5 s; ultrasonido inválido → parada en el mismo ciclo; lectura de sensor colgada > 0,3 s → `SENSOR_TIMEOUT` enclavado; excepción o salida → motores a 0 y dirección centrada (también por `atexit`).

| Caso | Acción | Pasa si… | Resultado |
|---|---|---|---|
| L1 | Ctrl+C en marcha | rueda quieta en ≤ 0,5 s, sigue quieta 30 s, dirección centrada | ____ |
| L2 | PARADA desde el móvil | para en ≤ 0,5 s y un INICIO posterior se rechaza hasta rearmar | ____ |
| L3 | Modo avión en el móvil | para en ≤ 1 s desde el fotograma del corte; anotar `link_lost_age_s` | ____ |
| L4 | Retirar la tira | para en ≤ 1 s con `BLOCKED` y **no** reanuda al volver a ponerla (30 s) | ____ |
| L5 | Tira cambiada por cartulina negra mate o un hueco (calibración real) | para. Si sigue: fallo ALTO confirmado, prohibido trabajar cerca de bordes | ____ |
| L6 | Mano a 10 cm / ultrasonido al vacío (> 4 m, INVALID) | para en ≤ 0,5 s | ____ |
| L7 | `kill -TERM PID` | para en ≤ 0,5 s con la dirección centrada | ____ |
| L8 | `kill -9 PID` | con supervisor: para sola en < 1 s. Sin supervisor: **sigue girando** → cortar con el interruptor y anotar el tiempo de reacción | ____ |

Cualquier giro espontáneo o tener que usar el interruptor en L1–L7 = NO PASA: no se pasa a la pista.

**Cómo lanzar cada caso** (misma orden para todos; en el banco el ultrasonido apunta a > 60 cm libres salvo en L6):

```sh
sh scripts/ensayo_mision.sh --ensayo L1 --linea --persona NOMBRE --notas "banco L1" -- --camara-suelo --pan-pin PX --tilt-pin PY --camara-verificada
```

- PID para L7/L8 (segunda terminal SSH): `pgrep -f "robotica.mission_cli"`.
- `link_lost_age_s` (L3): en el log del ensayo (`datos/ensayos/ensayo_L3_*.log`) y en `datos/misiones/<id>/resumen.json`.
- L5: repetir con `-- --precipicio-grises parar` además de lo anterior. Si solo para con ese flag, **se añade a todos los previos e intentos**.
- Anotar cada caso: `sh scripts/mediciones.sh anotar --ensayo l1 --valor PASA --persona NOMBRE` (`l1`…`l8`; valor `PASA` o `"NO PASA"`). Pérdida de enlace medida en vídeo: `--ensayo perdida_enlace --valor <ms>` (objetivo ≤ 1000 ms).

## 13. Reto en modo línea (H4): de la calibración a las evidencias

Hoja de una página para el día 17: [CHECKLIST_RETO_LINEA.md](CHECKLIST_RETO_LINEA.md). Aquí está el detalle. Antes: §0 (hora y preparación), §11 (supervisor) y §12 (banco L1-L8) en verde.

**Pista:** cinta negra de ~2 cm sobre suelo claro, 2-2,5 m, una curva de radio ≥ 40 cm, bloque antes de la bahía y bahía = banda transversal de 5-10 cm de otro color. Bloque colocado a **más de 60 cm** de la salida (si está más cerca, el robot espera sin avanzar, que es lo correcto).

### 13.1 Calibraciones (se congelan después de 13.2)

- [ ] **13.1.a** Cámara (un canal cada vez): `sh scripts/check_camera_servo.sh --canal P0 --persona NOMBRE` y luego `--canal P2`. Anotad qué canal es pan (`PX`) y cuál tilt (`PY`).
- [ ] **13.1.b** Dirección: `sh scripts/check_steering.sh --ruedas-elevadas --interruptor-hat-accesible --persona NOMBRE`. Copiad el offset medido a `SERVO_ARGS` en `datos/sesion.env` (el ejemplo trae `--offset-direccion 2`: poned el **medido**).
- [ ] **13.1.c** Grises con marca: `sh scripts/calibrate_grayscale.sh --izquierdo A0 --central A1 --derecho A2 --con-marca --cableado-verificado --sobrescribir` (siempre se guarda en la raíz del proyecto).
- [ ] **13.1.d** Sonda sin motores, robot movido a mano por línea, curva y bahía: `sh scripts/probar_linea.sh --calibracion calibracion_grises.json --cableado-verificado --registro datos/linea/sonda_AAAA-MM-DD.jsonl` y después `python3 tools/analizar_linea.py datos/linea/sonda_AAAA-MM-DD.jsonl --calibracion calibracion_grises.json`. Comprobad que izquierda/derecha no están invertidas y que la bahía no salta en la curva.
- [ ] **13.1.e** Altura de la cámara: `sh scripts/mediciones.sh anotar --ensayo altura_camara --valor <cm> --persona NOMBRE`.

### 13.2 Ensayos previos (3) y ajuste

Comando base (añadid tras `--` los ajustes que se estén probando; quedan en el log como `SELLO ajustes`):

```sh
sh scripts/ensayo_mision.sh --ensayo previo1 --linea --persona NOMBRE --intervenciones 0 \
  -- --camara-suelo --pan-pin PX --tilt-pin PY --camara-verificada \
     --linea-kp 22 --linea-kd 1.5 --linea-velocidad 0.25 --via-libre-s 2.0
```

- previo1: sin bloque (¿llega a la bahía? anotad el tiempo: la duración por defecto es 60 s, `DURACION_LINEA_S` la cambia).
- previo2: con bloque; retirarlo a los ~5 s. Medid **10 veces** la distancia del robot parado a la caja: `sh scripts/mediciones.sh anotar --ensayo distancia_parada --valor <cm> --persona NOMBRE` (objetivo ≥ 10 cm).
- previo3: completo con API (`--api`).
- `--intervenciones N`: cuántas veces tocó alguien el robot (va a la tabla comparativa).
- Tras los previos, **congelad** kp, kd, velocidad, umbrales, `--via-libre-s` y canales: son los del intento. El commit también (`git log --oneline -1`).

### 13.3 Caso sin Internet (IA1) y API tras restaurar (M5)

- Dos casos sin red (decisión local con latencia): `sh scripts/p04_sin_internet.sh --persona NOMBRE --mision -- --ensayo P04a --linea --persona NOMBRE --notas "sin Internet" -- <mismos ajustes que 13.2>`. Si ya no hay Internet, el script lo acepta («Ya sin Internet»).
- Sin red y luego API en el mismo intento: con la misión ya en la bahía, desde una segunda terminal `sh scripts/red_internet.sh cortar` antes de INICIO, y `sh scripts/red_internet.sh restaurar` tras la decisión local. La API se reintenta cada 15 s durante 10 min **mientras la misión siga viva** (no cerréis con Ctrl+C hasta ver el informe). `sh scripts/red_internet.sh estado` dice en qué punto está.
- API caída forzada (API3): `... --api -- --api-fallo-forzado timeout` (va **después** de `--`). El informe debe decir `API_NO_DISPONIBLE` y conservar la decisión local.

### 13.4 Intentos 1 y 2 (día 17)

```sh
sh scripts/ensayo_mision.sh --intento 1 --linea --api --persona NOMBRE --intervenciones 0 -- <ajustes congelados de 13.2>
```

Vídeo grabando **antes** de INICIO; anotad la hora UTC del primer fotograma (hora local − 1 h en diciembre). Cerrad siempre con normalidad o Ctrl+C: con `kill` o corte de corriente no se genera el informe.

### 13.5 Evidencias

En la Pi:
- Veredicto del panel ≤ 1 s: `python3 tools/resumen_intervalos_panel.py --archivo datos/telemetria/mision_<id>_panel_intervalos.jsonl` (decide el p95).
- Línea de tiempo para el vídeo: `python3 tools/linea_tiempo.py --log datos/ensayos/ensayo_intento1_*.log --resumen datos/misiones/<id>/eventos.json --inicio-video HH:MM:SS --salida linea_1.md`.
- Extracto de la API para `docs/ia.md`: `python3 tools/extraer_api.py --registro datos/informes_api.jsonl --mision ID --evidencia-h4 --salida datos/api-ID.md` (un ID por intento; no mezclar misiones).
- Tabla comparativa solo con los intentos: `python3 tools/comparar_ensayos.py --archivo datos/ensayos.csv --mediciones mediciones_AAAA-MM-DD.csv --ensayos intento1,intento2 --salida comparacion.md`.
- Empaquetar: `sh scripts/recoger_evidencias.sh sistema` y `PI_HOST=admin@<IP> sh scripts/recoger_evidencias.sh empaquetar`; copiad con el `scp` que imprime (en el PC, `python` en vez de `python3`).

Lo que sale de aquí va al repo de clase (`docs/hitos/H4.md`, `docs/pruebas.md`, `docs/ia.md`) **solo con datos medidos**.

## 14. Calibración en moqueta y parámetros de la revisión del 10-dic

Complementa §13 (13.1.c y 13.1.d) con lo aprendido en la moqueta el 3-dic y con los parámetros nuevos de la revisión del 10-dic (rama `h4/cierre-revision`). Si la pista es cinta estrecha sobre moqueta, la calibración de 13.1.c se hace como se explica aquí.

### 14.1 Pista sobre moqueta

- Línea: cinta aislante negra sobre la moqueta, 2–2,5 m, curva suave (radio ≥ 40 cm, como el barrido de simulación). El 3-dic la cinta estrecha solo cubría el **sensor central** en la postura normal: ver 13.2.
- **Marca de bahía:** papel higiénico **doblado en 3–4 capas**, transversal y **centrado en la línea**, tapando los **tres** sensores con margen a los lados y de al menos 15 cm en el sentido de la marcha (SESION §4.0; la cabecera de `probar_linea.sh` habla de 5–10 cm: con 15 cm sobra para los 0,3 s de confirmación). Plano, sujeto por fuera del paso de los sensores.
- **Fondo del ultrasonido:** en cada tramo (también después de la curva), algo que devuelva eco a **menos de 3 m** en la dirección en que mira el robot: sin eco (≥ 4 m) la lectura es `INVALID` y la misión para en el mismo ciclo (§12, L6). Ese fondo debe quedar a más de ~80 cm de la bahía: más cerca de 25 cm para por obstáculo antes de la marca, y por debajo de 60 cm (umbral libre) no reanuda tras retirar el bloque.
- Bloque antes de la bahía, en la línea; salida marcada en el suelo.

### 14.2 Procedimiento de calibración de grises en la moqueta (aprendido el 3-dic)

Comando (pregunta en orden SUELO, LÍNEA y MARCA, con el robot detenido):

`sh scripts/calibrate_grayscale.sh --izquierdo A0 --central A1 --derecho A2 --con-marca --muestras 20 --cableado-verificado --sobrescribir`

**Qué exige el código** (`grayscale_calibration.py`): para cada superficie toma una media por canal con «los tres sensores sobre» ella. Por canal rechaza la calibración (no guarda nada) si suelo y línea se separan menos de **50 cuentas** o menos de **3 desviaciones**, y lo mismo para la marca frente al suelo y frente a la línea. Después, `line_follow.py` usa esas medias así:
- **Clase** de cada sensor = la superficie cuya media está más cerca (SUELO, LÍNEA o, con marca, MARCA): el umbral efectivo es el punto medio entre medias.
- **Posición** 0..1 = recta entre la media de suelo y la de línea de ese canal; el error lateral es la media ponderada izquierda −1, centro 0, derecha +1.
- Ningún sensor en LÍNEA más de **1,0 s** (`--linea-perdida-max-s`, 0,1–1) → `BLOCKED`. MARCA **no cuenta como línea** (desde la revisión del 10-dic): una zona clara de moqueta en un lateral ya no hace girar al robot.
- Bahía: los tres en MARCA, o **2 de 3 en MARCA** con el tercero sin parecer suelo, durante 0,3 s. Mientras confirma va recto y despacio.

**Postura LÍNEA: parche negro, no la postura normal.**
- En la postura normal la cinta estrecha solo queda bajo el sensor central: los sensores izquierdo y derecho leerían moqueta tanto en SUELO como en LÍNEA, su separación sería ~0 y la calibración se **rechaza** («separación suelo/línea de solo N cuentas»). El código no tiene un modo «solo el central sobre la línea».
- Por eso el paso LÍNEA se hace con un **parche negro de 4 tiras de la misma cinta (≈ 7 × 10 cm) sobre la misma moqueta**, con los tres sensores encima. Así cada canal guarda cómo lee la cinta cuando la línea pasa bajo él, que es lo que necesitan la clase y la posición (los laterales ven la cinta cuando el robot se desvía).
- **Contrapartida:** el parche llena todo el campo de visión del sensor; la tira real, estrecha, quizá no. Sobre la tira el central puede leer más claro que sobre el parche (valor intermedio). Si queda por encima del punto medio entre moqueta y parche, se clasifica SUELO, el robot «no ve» la línea y se bloquea a los 0,5 s; en la curva, con la línea entre dos sensores, pasa lo mismo antes. Además la posición sale menor que con una línea ancha y el PD (kp 22, ajustado en simulación) gira menos de lo previsto. **Comprobación obligatoria:** sonda (14.3) con el central sobre la **tira real**: debe salir LÍNEA en todo el recorrido, también en la curva. Si no: ensanchar la línea (dos tiras juntas) antes que calibrar LÍNEA sobre la tira estrecha (los laterales lo rechazarían) o editar el JSON a mano (`load_calibration` comprueba que los valores derivados cuadran con las estadísticas, y ocultaría el problema).
- Los valores sobre el parche del 3-dic: **cinta ≈ 6–470** según el canal.
- **Alternativa sin parche: barrido** (`--linea-barrido`, nuevo el 10-dic). En el paso LÍNEA se desliza el robot **de lado, despacio, a través de la cinta** durante `--barrido-s` segundos (4 por defecto, 1–30), de modo que la cinta pase bajo los tres sensores; cada canal guarda el 10 % de sus lecturas más alejadas del suelo. Comando: `sh scripts/calibrate_grayscale.sh --izquierdo A0 --central A1 --derecho A2 --con-marca --linea-barrido --barrido-s 6 --muestras 20 --cableado-verificado --sobrescribir`. Usa el parche o el barrido, y comprueba siempre con la sonda (14.3). Con 6/11/403 el robot centrado sigue teniendo un sesgo de unos +4° (A2 responde menos que A0 y A1): es del sensor, no del método; si en la recta se desvía siempre hacia el mismo lado, anotadlo para ajustar kp/kd.

**SUELO:** sobre el **tono dominante** de la moqueta, el que ocupa más pista (3-dic: **≈ 793 / 1086 / 933** en A0 / A1 / A2). Si la moqueta tiene zonas más oscuras, la sonda debe seguir clasificándolas SUELO; si alguna sale LÍNEA, el robot la seguirá: mover la pista.

**MARCA:** sobre la marca definitiva (papel higiénico en 3–4 capas, 3-dic: **≈ 1127 / 1400 / 1439**), con los tres sensores encima. El papel **fino** (1 capa) deja ver lo de debajo y lee **más oscuro que la moqueta**, entre moqueta y cinta: puede salir SUELO o LÍNEA según el canal (ambiguo) y no da bahía. No usar papel fino.

**Marca centrada.** Con la regla del 10-dic la bahía acepta 3 de 3 o 2 de 3 en MARCA (el tercero sin parecer suelo). Una marca descentrada que solo vea un lateral no da bahía y, como MARCA ya no cuenta como línea, el robot acaba en `LINE_NOT_SEEN_TIMEOUT` (parada segura). Centrad la marca y que tape los tres sensores.

**Parámetros nuevos de la misión en línea (10-dic)**, todos con valor por defecto; solo hace falta pasarlos para cambiarlos (`-- --flag valor` en `ensayo_mision.sh`):

| Flag | Por defecto | Qué hace |
|---|---|---|
| `--max-espera-obstaculo-s` | 120 (1–600) | Con bahía exigida, la espera ante el bloque **ya no gasta** los 60 s de conducción; tiene su propio tope y para con `OBSTACLE_HOLD_TIMEOUT` |
| `--via-libre-s` (de §13) | 2,0 (0,3–5) | Vía libre que exige para reanudar tras retirar el bloque |
| `--max-ciego-s` | 0,5 (0–1) | Tolera una lectura suelta sin eco del ultrasonido; dos seguidas paran |
| `--linea-perdida-max-s` | 1,0 (0,1–1) | Tiempo sin ver línea antes de `BLOCKED` (un hueco de ~4 cm ya no bloquea) |
| `--linea-marcha-atras` | off | Opt-in: al perder la línea, K-turn (asentamiento → marcha atrás Ackermann → asentamiento → avance) en vez de enclavar; máx. 3 ciclos. Sin ultrasonido trasero: mano en el interruptor. No exige `--recuperar-linea`. Detalle: [README · Marcha atrás / K-turn](README.md#h4-reto-final-con-seguimiento-de-línea) |
| `--linea-marcha-atras-s` | 1,5 (0,3–3) | Tope de cada fase atrás / avance del K-turn; exige `--linea-marcha-atras` |
| `--linea-settle-s` | 0,15 (0–0,5) con el flag | Pausa de asentamiento (tracción 0, sin centrar el servo). `0` = búsqueda corta original. Exige `--linea-marcha-atras` |

Rellenad (valores de `describe` al terminar la calibración):

| Superficie | A0 (izq.) | A1 (cen.) | A2 (der.) | Margen σ |
|---|---|---|---|---|
| SUELO (moqueta dominante) | | | | |
| LÍNEA (parche de 4 tiras) | | | | |
| MARCA (papel 3–4 capas) | | | | |

### 14.3 Criterio de la sonda en moqueta

Robot sin motores, movido a mano por la salida, la recta, la curva, el bloque y la marca. Se niega a arrancar si hay una misión en marcha.

- [ ] **14.3.a** `sh scripts/probar_linea.sh --calibracion calibracion_grises.json --cableado-verificado --registro datos/linea/sonda_AAAA-MM-DD.jsonl` (Ctrl+C muestra el resumen; `--duracion-s` por defecto 120).
- [ ] **14.3.b** `python3 tools/analizar_linea.py datos/linea/sonda_AAAA-MM-DD.jsonl --calibracion calibracion_grises.json`
- [ ] **14.3.c** Criterio: sobre la tira real el central da LÍNEA en la recta y en la curva; la moqueta da SUELO en los tres; la marca da MARCA en los tres; sin `SENSOR_INVALID`. Resultado: ____
