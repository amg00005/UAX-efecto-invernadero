# Software del robot de inspección ambiental de residuos

Repositorio de código del PiCar-X: [UAX-efecto-invernadero](https://github.com/amg00005/UAX-efecto-invernadero). Contiene solo el software que se ejecutará en la Raspberry Pi, sus pruebas y los scripts de operación.

La documentación, la arquitectura, el inventario y las evidencias evaluables están en el [repositorio de clase](https://github.com/EuropeanValley/robotic-and-automation-proyecto-final-group-3). Allí se incorpora el código una vez revisado y probado. Este repositorio no publica nada en el de clase automáticamente.

> **Sesión final H3 (30 nov – 1 dic):** guía exprés con un comando por paso y los planos del vídeo en [SESION_FINAL_H3.md](SESION_FINAL_H3.md). Guía detallada de referencia: [SESION_ROBOT_H3.md](SESION_ROBOT_H3.md).

## Alcance y límites

Desde el 18 de noviembre de 2026 la aplicación del equipo es la **inspección ambiental de residuos** en una zona delimitada (antes, inspección de plantas en un invernadero; el nombre del repositorio se conserva). El robot recorre una ruta conocida, se detiene en una bahía, toma una foto y una medida, y la IA local decide si la bahía está limpia (`sin_residuo` → `OK`) o hay un residuo de algún material (→ `INCIDENCIA`). El reto académico, la decisión y sus requisitos están en el repositorio de clase.

Fuera de alcance, salvo decisión registrada del equipo:

- ningún movimiento sin supervisión humana ni navegación libre;
- la aplicación, la web y la IA (local o externa) **nunca** envían órdenes a los motores;
- sin garantía de detección de obstáculos o de residuos, y sin recogida ni contacto con los objetos;
- la app de incidencias con mapa, zonas y responsables es una ampliación posterior, separada del control del robot.

## Seguridad

El avance físico sigue las puertas D0–D6 documentadas en la [arquitectura del repositorio de clase](https://github.com/EuropeanValley/robotic-and-automation-proyecto-final-group-3/blob/main/docs/arquitectura.md#puertas-de-seguridad-y-calendario-de-hitos). No se abre una puerta sin la evidencia de la anterior. En resumen: D0–D1 misión, inventario, alimentación y corte; D2 arranque de la Pi sin HAT; D3 software sin hardware; D4 cámara con tracción inhibida; D5 banco con ruedas elevadas; D6 rondas lentas y supervisadas.

- Una orden de software no garantiza una parada física. Existe un supervisor independiente del proceso Python ([H3](#supervisor-de-parada-independiente-h3)), pero **no está validado**: su eficacia depende de los ensayos de banco B1–B2. La única parada física es el interruptor de la HAT.
- No energizar ni mover actuadores hasta cumplir las condiciones de la puerta correspondiente con un procedimiento aprobado.
- No ejecutar `Picarx()`, scripts del fabricante ni el centrado de servos del fabricante (`ZERO`). El centrado de la dirección de la misión H3 (`steering_backend.center()`) es otra cosa: solo se usa con `--servo-verificado`, tras medir canal, signo y corrección en banco.
- Apagar la Raspberry (`shutdown`) no corta la batería de la HAT.

## Qué hay actualmente

- `src/robotica/safety.py`: regla lógica sin hardware. Un resultado `True` solo significa que **esta regla no bloquea** la orden; no acredita autorización humana ni condiciones físicas, no lee sensores, no detiene una orden en curso ni corta alimentación. Cualquier excepción debe tratarse como bloqueo.
- `src/robotica/contracts.py`: contrato puro para las simulaciones de H2: observaciones con calidad, unidad y hora, y solicitudes lógicas de ronda. No importa SDK/GPIO ni implementa una parada física, actuadores o comunicación con la HAT.
- `src/robotica/simulated_sensors.py`, `src/robotica/simulated_controller.py` y `src/robotica/simulation_flow.py`: base determinista de H2 para ensayar lecturas de ultrasonido y tres canales de grises, caducidad, inhibición y STOP lógico. Solo modelan datos y estados: no leen sensores ni actúan motores. `tests/test_h2_simulation.py` prueba que la cadena no llama al controlador ante lecturas inválidas, antiguas o con secuencia repetida.
- `src/robotica/diagnostics.py` y `scripts/preflight.sh`: consulta de solo lectura del sistema de la Pi (modelo, memoria, hora, temperatura del SoC e indicadores `throttled`). No usa SDK, red, GPIO ni actuadores. Se ejecutó en la sesión del 10 de noviembre: Pi 5 Rev 1.1, 8 GB, 42,2 °C y `throttled=0x0`; el reloj de la Pi no estaba sincronizado.
- `src/robotica/camera_check.py` y `scripts/check_camera.sh`: enumeración de cámaras sin guardar imágenes. Se identificó una `ov5647`; no acredita por sí sola la captura ni la seguridad del robot.
- `src/robotica/camera_capture.py` y `scripts/check_capture.sh`: captura manual de un JPEG en una ruta nueva y conserva el archivo solo si supera la validación estructural local. Se capturó una imagen `2592×1944` el 10 de noviembre, pero no consta si esa sesión ya usaba la validación, añadida ese día en `2001e56`; la captura acredita la cadena técnica, no enfoque, iluminación, contenido ni seguridad.
- `src/robotica/camera_validation.py`: comprueba una foto **ya guardada**: que el archivo existe, que su tamaño está entre un mínimo y un máximo y que es un JPEG válido. No abre la cámara, no usa el SDK y no evalúa enfoque, iluminación ni contenido. Detalle en [validar una foto guardada](#validar-una-foto-guardada). Responsable: Amaia.
- `src/robotica/external_report.py`: prepara la consulta del informe externo de residuos (foto validada + texto con la distancia del ultrasonido, el estado local y la clase de residuo del modelo local) y valida la respuesta (`observacion`, `riesgo`, `recomendacion`). **No envía nada**, no abre conexiones ni lee claves: el cliente HTTPS sigue pendiente de la decisión de privacidad. Detalle en [preparar el informe externo](#preparar-el-informe-externo). Responsable: Amaia.
- `src/robotica/incident_log.py`: registro de incidencias de residuos en `datos/incidencias.jsonl` (solo añade líneas): fecha, bahía, clase, confianza, motivo y foto con su SHA-256, para que una persona las revise. `python -m robotica.incident_log listar | retirar <id> | descartar <id>`. Aún no está conectado a la misión. No mueve el robot. Responsable: Amaia.
- `src/robotica/real_photo_eval.py` y `scripts/evaluate_real_photos.sh`: evalúan la IA local con fotos **reales** de la cámara, etiquetadas en `validacion_real/<clase>/` (carpeta ignorada por Git). Dan el acierto, los **falsos OK** (residuo dado por limpio), la matriz de confusión, la latencia y un barrido de umbrales en `datos/evaluacion_real/`. Responsable: Amaia.
- `tools/dataset_manifest.py`: inventario del dataset con el origen, la licencia y el SHA-256 de cada foto, y una huella única del dataset para versionarlo junto al modelo. Falla si hay fotos de origen desconocido. Responsable: Amaia.
- `src/robotica/mission_state.py`: base pura de H3 para el estado lógico de una misión supervisada. Acepta intenciones caducables `INICIO`/`PARADA`; consume identificadores de inicio para evitar reenvíos, prioriza una `PARADA` y pasa a `SAFE_STOPPED` al perder el enlace local, sin reanudar al reconectar. No abre red, no lee sensores ni ordena motores: ese estado no acredita inmovilidad, corte físico, autenticación ni autorización humana.
- `src/robotica/telemetry.py`: contrato puro para la futura vista del panel local. Conserva estado, enlace, decisión local, estado de API y hora de la distancia; distingue distancia `FRESH`, `STALE`, `INVALID` y `UNKNOWN`, sin mostrar como actual un valor no positivo, futuro o antiguo. La API externa nunca sustituye la decisión local y el módulo no publica datos ni emite órdenes.
- `src/robotica/hardware_sensors.py`: puente de **solo lectura** que recibe un backend inyectado explícitamente. No importa SDK/GPIO ni crea `Picarx()`, PWM, servos o motores. Un canal debe declararse y verificarse físicamente antes de leerse; si falta esa evidencia, el SDK o la lectura fallan, responde `UNKNOWN` o `INVALID`, nunca una medición permisiva.
- `src/robotica/robot_hat_backend.py`: integración opt-in de Robot HAT V4 para ADC y ultrasonido, usando las APIs oficiales directas y nunca `Picarx()`. El SDK se importa y los objetos físicos se crean solo al pedir una lectura de un `SensorBinding` verificado; hasta entonces no carga `robot_hat`. No asigna A0/A1/A2 a izquierda/centro/derecha, no configura PWM y no habilita movimiento. Además de las pruebas con SDK falso, el backend se usó para lecturas reales de ADC y ultrasonido con `robot-hat 2.5.8`, registradas en el [repositorio de clase](https://github.com/EuropeanValley/robotic-and-automation-proyecto-final-group-3/blob/main/docs/pruebas.md#seguimiento-de-sensores--2026-11-12). No acredita por sí solo cableado, calibración ni actuación.
- `src/robotica/sensor_probe.py` y `scripts/read_sensors.sh`: sonda de **solo lectura** del ultrasonido y los canales ADC de grises, construida sobre los dos módulos anteriores. Cada canal se declara a mano y no se accede a la HAT sin `--cableado-verificado`. Cada lectura sale `VALID`, `INVALID` o `UNKNOWN` con su motivo, en texto o JSON. Nunca crea `Picarx()`, PWM, servos ni motores. Probada con un SDK falso; pendiente de probar en la Pi. Detalle en [leer los sensores](#leer-los-sensores).
- `src/robotica/thermal_watch.py` y `scripts/watch_temperature.sh`: supervisión temporal del SoC y avisos del firmware; no corta alimentación ni detiene otros programas. Ejecutada durante 30 s en la Pi el 17 nov, con SoC entre 41,1 y 42,2 °C y `throttled=0x0`.
- `src/robotica/terminal_drive.py`, `src/robotica/terminal_drive_cli.py` y `scripts/terminal_drive.sh`: demostración del vídeo de H2 en una sola terminal (lectura del ultrasonido, avance de hasta 15 s parado con Ctrl+C y recorrido temporizado). Siempre ordena velocidad cero al terminar cada fase; es una parada lógica, no un corte físico. Se ejecutó en el robot el 17 de noviembre: las lecturas, `OPERATOR_STOP` por Ctrl+C y parada por obstáculo quedaron registradas como P02c en el repositorio de clase. Detalle en [vídeo H2](#vídeo-h2-lectura-avance-parado-con-ctrlc-y-recorrido-una-sola-terminal).
- **H3 (sin ensayar en el robot):** misión autónoma supervisada (`mission_runner.py`, `autonomy.py`, `steering_backend.py`, `scripts/mission.sh`), panel web local (`web_panel.py`), árbitro de paradas (`stop_arbiter.py`, `control_bus.py`), supervisor de parada independiente del proceso Python (`deploy/`, `heartbeat.py`, `supervisor_link.py`) e IA local MobileNetV2 (`vision_model.py`, `local_inference.py`, `tools/train_mobilenet.py`). Detalle en [H3: misión autónoma supervisada](#h3-misión-autónoma-supervisada).
- `tests/`: pruebas automáticas con entradas controladas. Comprueban el software, no el robot.
- `scripts/test.sh`: ejecuta solo las pruebas automáticas en Linux o en la Pi. El diagnóstico `preflight.sh` se ejecuta por separado.
- `PRUEBAS_REALES.md`: decisiones pendientes antes de encender y objetivos de las pruebas en la Raspberry. Los resultados se registran en el repositorio de clase.
- `app.py`: muestra información del entorno Python; no controla el robot.
- `pyproject.toml` y `.github/workflows/tests.yml`: Python 3.11 o superior, solo biblioteca estándar; la CI prueba 3.11 y 3.13 sin hardware.

## Movimiento protegido preparado

`guarded_motion.py` prepara una única orden de avance con guardia *fail-closed*: solo invoca el backend cuando el ultrasonido frontal es válido, reciente, nuevo y está por encima del umbral; también bloquea con parada lógica, enlace no disponible, límites incorrectos o cualquier error de lectura. Siempre solicita `stop()` al salir.

`robot_hat_motion_backend.py` es el adaptador opt-in para la HAT V4. No importa `robot_hat` ni crea PWM o motores al importar o construirlo. La comprobación individual del 17 de noviembre identificó la rueda física izquierda en `P12/D5` con polaridad `+1` de avance y la derecha en `P13/D4` con polaridad `-1`. El giro diferencial solicita para `LEFT` izquierda atrás/derecha adelante y para `RIGHT` lo inverso. Debe observarse y registrarse en banco antes de usarlo en suelo. No incluye lanzador automático ni abre D5/D6: `COMPLETED` solo indica que el software terminó el pulso y solicitó velocidad cero; no acredita corte físico, watchdog independiente, inmovilidad ni misión autónoma.

Las pruebas con SDK falso cubren lectura inválida, obstáculo, dato antiguo o repetido, error de SDK, límites, parada final y carga perezosa. D5 se cerró para H2 con P01 y su evidencia; cualquier ejecución física posterior se revisa, sincroniza con la Pi y se prepara para el alcance avanzado de H3/D6.

El lanzador `scripts/guarded_forward.sh` deja esa separación visible. Exige declarar el canal y el umbral de obstáculo; sin `--pulso-fisico` solo comprueba y produce una línea JSON. Para pedir un pulso real de como máximo 30 % durante 300 ms exige además `--pulso-fisico --entiendo-limites-d5 --enlace-local-confirmado`. Esas opciones son trazabilidad de la sesión, no autorización ni sustituto de D5.

## Comprobar la lógica

En Windows PowerShell, desde la raíz del repositorio:

```powershell
$env:PYTHONPATH = "src"
python -B -m unittest discover -s tests -v
```

En Linux o en la Raspberry:

```sh
sh scripts/test.sh
```

La primera pasada es aislada (`python3 -I -S`, solo biblioteca estándar), así que las pruebas que necesitan Pillow o numpy se omiten. Si Pillow se puede importar, una segunda pasada sin `-S` ejecuta esos módulos (`test_image_brightness`, detector de fotos oscuras `IMAGEN_OSCURA`, y `test_paste_augment`). Solo esa pasada: `TEST_SOLO_PILLOW=1 sh scripts/test.sh`.

## Diagnóstico de la Raspberry

```sh
sh scripts/preflight.sh
```

Si la HAT está conectada o puede alimentar la actuación, solo se ejecuta en la Pi después de registrar las [decisiones previas](PRUEBAS_REALES.md#decisiones-previas-a-cualquier-futura-sesión-con-la-hat-conectada): que el programa solo lea no hace segura la alimentación. Cada dato que no se puede leer aparece como `DESCONOCIDO` con su motivo. La salida no comprueba batería, HAT, parada física ni inmovilidad y no autoriza movimiento.

La comprobación de cámara se ejecuta con `sh scripts/check_camera.sh` una vez aprobadas las condiciones descritas en el [plan de sensores](PRUEBAS_REALES.md#plan-de-sensores). La enumeración y captura se observaron el 10 de noviembre; sus límites están registrados en el [repositorio de clase](https://github.com/EuropeanValley/robotic-and-automation-proyecto-final-group-3/blob/main/docs/pruebas.md#plan-y-resultados-de-pruebas). La lectura de ultrasonido y escala de grises ya tiene contrato (`hardware_sensors.py`), backend de Robot HAT V4 (`robot_hat_backend.py`) y sonda (`read_sensors.sh`); hubo lecturas manuales con el backend, pero falta confirmar cada cable y orientación y ejecutar la sonda sin habilitar actuación. Las pruebas ambientales requieren sensores adicionales.

Tras enumerar la cámara, crear localmente la carpeta ignorada `capturas/` con `mkdir -p capturas` y ejecutar `sh scripts/check_capture.sh capturas/prueba.jpg`. Así la foto de prueba no se añade al repositorio por accidente; hay que revisarla a mano. Para vigilar el procesador durante una prueba supervisada, `sh scripts/watch_temperature.sh --limite NUMERO` exige el límite en grados previamente acordado. Son herramientas independientes: el monitor no interrumpe la captura ni otros procesos. Sus condiciones y límites están en [pruebas reales](PRUEBAS_REALES.md).

## Leer los sensores

`scripts/read_sensors.sh` lee el ultrasonido frontal y hasta tres canales ADC de grises con un solo comando, sin escribir Python a mano. Solo se ejecuta en la Pi tras cumplir las condiciones del [borrador para sensores de la HAT](PRUEBAS_REALES.md#borrador-para-sensores-de-la-hat-todavía-no-autorizado): leer no hace segura la alimentación.

Ningún canal tiene valor por defecto. Quien ejecuta la sonda declara qué pines y canales ha comprobado en el robot, y lo confirma con `--cableado-verificado`:

```sh
sh scripts/read_sensors.sh --ultrasonido D2:D3 \
    --gris-izquierdo A0 --gris-central A1 --gris-derecho A2 \
    --cableado-verificado --muestras 10 --intervalo 0.5
```

| Opción | Uso |
|--------|-----|
| `--ultrasonido TRIGGER:ECHO` | Pines digitales del ultrasonido, `D0`–`D3` |
| `--gris-izquierdo`, `--gris-central`, `--gris-derecho` | Canal ADC de cada sensor de grises, `A0`–`A7`; un canal no puede repetirse |
| `--cableado-verificado` | Sin esta opción no se importa `robot_hat` ni se accede a la HAT: todo sale `UNKNOWN` |
| `--muestras N` | Rondas de lectura, de 1 a 100 (por defecto 1) |
| `--intervalo S` | Segundos entre rondas, de 0,05 a 10 (por defecto 0,5) |
| `--json` | Un único documento JSON en la salida estándar, sin texto adicional |

Cada ronda lee siempre los cuatro sensores en el mismo orden (`ultrasonic_front`, `grayscale_left`, `grayscale_center`, `grayscale_right`). Cada lectura incluye calidad, valor, unidad (`cm` o `adc_raw`), canal, motivo, hora y secuencia:

- `VALID`: valor numérico finito; en el ultrasonido, además, mayor que 0. No significa que esté dentro del rango físico del sensor ni que su interpretación haya sido calibrada o validada.
- `INVALID`: el SDK respondió con un valor inutilizable, por ejemplo `NON_POSITIVE_DISTANCE` cuando el ultrasonido devuelve `-1` por falta de eco.
- `UNKNOWN`: no hay lectura. `SENSOR_NOT_CONFIGURED` si el canal no se declaró, `PHYSICAL_CONFIGURATION_UNVERIFIED` sin `--cableado-verificado` y `BACKEND_READ_ERROR` si el SDK falla. En este último caso, `detalle` indica el tipo de error (`SDK_IMPORT_ERROR:ModuleNotFoundError` si `robot_hat` no está instalado).

El código de salida es 0 solo si todas las lecturas de los canales declarados son `VALID`; 1 en cualquier otro caso, también si no se declara ningún canal; 2 si las opciones no son válidas. El código 0 no acredita calibración ni cableado y **no autoriza movimiento**.

La sonda no importa `robot_hat` hasta la primera lectura de un canal verificado. Nunca crea `Picarx()`, PWM, servos ni motores; aun así, la HAT puede alimentar motores y servos si hay batería, así que el aislamiento físico sigue siendo obligatorio. A diferencia de los demás lanzadores, `read_sensors.sh` no usa `python3 -S`, porque `robot_hat` se instala en los paquetes del sistema; sigue usando `-I`, que ignora `PYTHONPATH` y los paquetes del usuario.

Sus pruebas (`tests/test_sensor_probe.py`) usan un SDK falso que falla si se pide `Picarx`, `PWM`, `Servo` o `Motor`, y no requieren la Pi.

## Demostración H2 en un solo flujo

`scripts/h2_demo.sh` encadena la sonda de los cuatro sensores y la guardia de avance. Primero exige que todas las lecturas solicitadas sean `VALID`; si una falla, termina con `SENSOR_BLOCKED` y no crea el backend de motores. Si la sonda pasa, la guardia vuelve a medir el ultrasonido justo antes del posible pulso. Por defecto no hay movimiento: el segundo paso solo comprueba la guardia.

```sh
# Lectura completa y comprobación de guardia, sin pulso físico.
sh scripts/h2_demo.sh --ultrasonido D2:D3 \
    --gris-izquierdo A0 --gris-central A1 --gris-derecho A2 \
    --cableado-verificado --umbral-obstaculo-cm 25 --enlace-local-confirmado

# Añade el único pulso limitado (30 %, 300 ms) tras preparar la zona y la supervisión.
sh scripts/h2_demo.sh --ultrasonido D2:D3 \
    --gris-izquierdo A0 --gris-central A1 --gris-derecho A2 \
    --cableado-verificado --umbral-obstaculo-cm 25 --enlace-local-confirmado \
    --pulso-fisico --entiendo-limites-d5
```

El segundo comando no elimina la necesidad de que una persona esté junto al interruptor de la HAT. No acredita corte bajo carga, rearme, watchdog, frenado ni inmovilidad; esas verificaciones siguen en H3/D6.

## Ensayo supervisado de 20 cm por referencia (H3/D6)

El ensayo `supervised_advance.sh` no usa tiempo como medida de distancia: frente a una caja o pared plana, perpendicular y fija, compara el rango ultrasónico inicial con el actual. Solicita parada si el rango baja al umbral de obstáculo, deja de ser válido, alcanza una reducción estimada entre 10 y 20 cm o supera cuatro segundos sin lograrlo. La reducción de rango **no es odometría** y no acredita una distancia certificada ni una parada física independiente.

Solo usar tras el ensayo H2, primero con ruedas elevadas y después en suelo seco y despejado, con una persona junto al interruptor de la HAT. La referencia debe empezar a más de `umbral + 25 cm` (por ejemplo, a más de 50 cm con umbral 25 cm):

```sh
sh scripts/supervised_advance.sh --ultrasonido D2:D3 --umbral-obstaculo-cm 25 \
    --progreso-objetivo-cm 10 \
    --cableado-verificado --referencia-plana-confirmada --zona-despejada-confirmada \
    --interruptor-hat-accesible --avance-fisico-supervisado --entiendo-limites-d6
```

No lo presentéis como una prueba H2 ni como autorización para pista autónoma. Si devuelve `OBSTACLE_STOP`, `SENSOR_BLOCKED`, `TIMEOUT`, `ACTUATION_ERROR` o `STOP_ERROR`, se detiene el ensayo y no se reintenta sin registrar y revisar la causa.

## Pulso de giro supervisado (calibración H3/D6)

`supervised_turn.sh` es el paso previo a cualquier esquiva: ejecuta **un único** pulso diferencial hacia el lado solicitado y ordena parada en cualquier salida. Para calibración solo admite 10 % o 15 % y 100, 200, 300, 500, 750 o 1000 ms; no decide la dirección, no lee sensores, no reanuda el avance y no acredita un ángulo ni una parada física independiente. Solo se usa primero con ruedas elevadas y después en suelo despejado, con una persona junto al interruptor de la HAT y registrando vídeo de cada sentido.

```sh
sh scripts/supervised_turn.sh --direccion LEFT --velocidad-fraccion 0.15 --duracion-ms 300 --cableado-verificado \
    --zona-despejada-confirmada --interruptor-hat-accesible \
    --giro-fisico-supervisado --entiendo-limites-d6
```

El resultado `COMPLETED` solo acredita que se emitió el pulso y la orden lógica de parada. Antes de enlazarlo con `obstacle_avoidance.py`, hay que repetir `LEFT` y `RIGHT`, medir y documentar el giro observado, y leer de nuevo el ultrasonido tras cada pulso.

## Parada solicitada desde terminal (demostración supervisada)

`controlled_drive.sh` permite demostrar una parada solicitada desde una segunda terminal, pero **nunca** deja una marcha indefinida: limita el avance a 10 % o 15 %, vigila como máximo cinco segundos y ordena `stop()` tanto al recibir la solicitud como al agotar ese límite. El interruptor físico de la HAT debe seguir accesible.

En una primera terminal, con la zona despejada y el robot vigilado:

```sh
sh scripts/controlled_drive.sh run --session demo-stop --velocidad-fraccion 0.15 \
    --cableado-verificado --zona-despejada-confirmada --interruptor-hat-accesible \
    --avance-fisico-supervisado --entiendo-limites-d6
```

Antes de cinco segundos, desde una segunda sesión SSH:

```sh
sh scripts/controlled_drive.sh stop --session demo-stop
```

La primera terminal debe terminar con `OPERATOR_STOP`. `WATCHDOG_STOP` acredita que se agotó el límite, no que un operador activó la parada. Ninguna de las dos salidas acredita un corte físico independiente.

## Vídeo H2: lectura, avance parado con Ctrl+C y recorrido (una sola terminal)

`terminal_drive.sh` encadena las tres acciones del vídeo de H2 en una única terminal:

1. **Lectura:** muestra varias lecturas del ultrasonido en centímetros.
2. **Avance con parada controlada:** tras pulsar Enter, avanza como máximo 15 s mostrando la distancia. Ctrl+C lo para. También para si hay un obstáculo dentro del umbral, si pasan más de 0,6 s o tres lecturas seguidas sin dato válido del ultrasonido, o si se cumplen los 15 s.
3. **Recorrido:** sin pulsar nada, tras una cuenta atrás visible de 3 s, avanza `--recorrido-s` segundos y para solo. Ctrl+C durante la cuenta atrás cancela el recorrido; durante el recorrido, lo para. Se ejecuta aunque la fase 2 haya parado por obstáculo, sensor o tiempo; no se ejecuta si falló la orden de parada o llegó `SIGTERM`/`SIGHUP` (por ejemplo, si se cae el SSH).

No arranca si la primera lectura no es válida o ya hay un obstáculo dentro del umbral. La velocidad por defecto es 30 %: es la menor que venció la carga en suelo el 17-11-2026 (al 10 % no se movió). Solo admite 20 %, 25 % y 30 %.

Con la zona despejada, el robot vigilado y el interruptor de la HAT al alcance:

```sh
sh scripts/terminal_drive.sh --ultrasonido D2:D3 --umbral-obstaculo-cm 25 --recorrido-s 3 \
    --cableado-verificado --zona-despejada-confirmada --interruptor-hat-accesible \
    --avance-fisico-supervisado
```

Ctrl+C durante el movimiento no cierra el programa: activa una bandera que el bucle revisa tras cada espera de 0,1 s o lectura en curso, y después ordena velocidad cero (`speed(0)`). **Pulsar Ctrl+C una sola vez:** un segundo Ctrl+C durante la cuenta atrás cancela el recorrido (código 130, también con velocidad cero). Al final se imprime un resumen JSON; la salida esperada es `OPERATOR_STOP` en el avance y `TIME_LIMIT` en el recorrido (código 0). Si la orden de velocidad cero falla, el programa muestra `USAR EL INTERRUPTOR DE LA HAT`.

Es una **parada lógica** desde Python, sin vigilante independiente. Si Python se congela o la Pi pierde el control, la HAT puede mantener la última orden: la parada física es el interruptor de la HAT. Las distancias recorridas no están medidas; el umbral de obstáculo (mínimo 10 cm) no es una distancia de frenado comprobada.

## Decisión de giro ante obstáculo (preparación H3)

`obstacle_avoidance.py` es una política pura para una exploración futura de **un mismo** ultrasonido orientado sucesivamente a izquierda, frente y derecha. No inventa sensores laterales, no lee la HAT ni gira motores. Con las tres lecturas recientes, válidas, en centímetros y de secuencia distinta, propone `ADVANCE`, `TURN_LEFT`, `TURN_RIGHT` o `STOP`.

Ante una lectura inválida, antigua o congelada, dos laterales bloqueados o una diferencia insuficiente entre ambos lados, propone `STOP`. Una futura capa física deberá calibrar el giro diferencial, ejecutar solo pulsos limitados y volver a explorar después de cada giro; ninguna decisión de esta política reanuda el coche automáticamente.

## H3: misión autónoma supervisada

> **Estado:** implementado y probado con robot simulado (pruebas automáticas). **No está autorizado su uso en suelo** hasta completar en banco, con las ruedas elevadas, los ensayos B1–B2 del supervisor y la verificación del servo de dirección (ver [ensayos antes del suelo](#ensayos-antes-de-usar-la-misión-en-suelo)).

`scripts/mission.sh` reúne todas las piezas de H3 en un único programa:

1. Arranca el **panel web** y espera un `INICIO` desde el móvil. Solo lo acepta si el móvil está enviando latido, la parada no está enclavada y el **supervisor externo** está activo. Prescindir del supervisor exige `--sin-supervisor-autorizado-por NOMBRE`, y entonces la parada depende solo de este proceso y del interruptor de la HAT.
2. **Conduce de forma autónoma** durante `--duracion-s` segundos (máximo 30; a ~7 cm/s son unos 2 m, que deben caber en la zona despejada) con `autonomy.py`, leyendo el ultrasonido en cada ciclo de 0,1 s. **Arranca parado** y solo se mueve tras ver la vía libre (más de `--umbral-libre-cm`) durante 2 s.
   - `--modo esperar` (lo que pide el reto): avanza recto y se detiene a `--umbral-parada-cm`. Es una **espera por obstáculo**: reanuda automáticamente cuando el obstáculo se retira y la vía sigue libre 2 s. Quien retire el bloque debe hacerlo de lado y apartarse al menos 60 cm.
   - `--modo sortear` (experimental; **no** para la demostración del reto): al acercarse a `--umbral-esquiva-cm` gira la dirección hacia `--lado-esquiva` hasta ver la vía libre y después contragira el mismo tiempo. El ultrasonido es frontal y fijo: **no ve los laterales**, así que el costado puede rozar el obstáculo. Si llega a la distancia de parada, espera como en `esperar`. Tras 4 s en un intento, 8 s de esquiva acumulada o 3 intentos, **se bloquea y la misión enclava la parada** (no reanuda).
   - Sin marcha atrás en `--modo esperar` / `--modo sortear`. En `--modo linea`, la marcha atrás es **opt-in** (`--linea-marcha-atras`; ver [H4](#h4-reto-final-con-seguimiento-de-línea)). Si el ultrasonido da una lectura no válida, para en el mismo ciclo (sin tolerancia a ciegas; reanuda solo con vía libre válida confirmada). Si la lectura del ultrasonido o de los grises no responde en 0,3 s (hilo con tope), parada enclavada `SENSOR_TIMEOUT`.
3. Al terminar el recorrido (o al llegar a la bahía en `--modo linea`) **se detiene** e inspecciona con la **IA local** (`--modelo-dir`, que se carga y comprueba antes de arrancar): toma `--fotos-estacion` fotos (3 por defecto) y vota de forma conservadora (ver [inspección en la bahía](#inspección-en-la-bahía)). La decisión `OK`/`INCIDENCIA` se muestra en el panel y el robot sigue parado.
4. **Paradas enclavadas:** `PARADA` del panel, **pérdida del latido del móvil durante más de 0,5 s**, Ctrl+C/SIGTERM/SIGHUP en la Pi, **tecla espacio/P/S** en la terminal, **botón USR de la HAT** (opcional), supervisor no listo (se comprueba en cada ciclo), esquiva bloqueada o error interno. Todas detienen los motores, centran la dirección, se piden también al supervisor externo (`ctl/stop.request`) y dejan `SAFE_STOPPED`. **Una parada enclavada nunca se reanuda sola**: para otra misión se rearma el supervisor a mano y se vuelve a lanzar el programa. La única reanudación automática es la espera por obstáculo o por sensor del punto 2 (en `--modo linea`, también una lectura de grises inválida aislada: para ese ciclo y sigue; si dura más de 0,5 s, se bloquea).

La dirección usa el **servo de dirección** (`steering_backend.py`; en la misión, canal `P1` invertido por defecto, medido en el robot el 24-11-2026, donde `P2` y `P0` mueven la cámara; limitado a ±25° también después de la corrección de centrado), no giro diferencial: las ruedas delanteras del PiCar-X no giran con los motores traseros. **Por defecto no se usa**: solo con `--servo-verificado`, después de comprobar en banco con `scripts/check_steering.sh` qué canal mueve la dirección (y no la cámara) y su signo (`--servo-direccion`, `--invertir-direccion` / `--no-invertir-direccion`), medir la corrección de centrado (`--offset-direccion`) y anotar los topes mecánicos. Sin esa opción solo se admite `--modo esperar`.

```sh
export UAX_PANEL_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(18))')"   # ≥16 caracteres; no se sube a git
echo "$UAX_PANEL_TOKEN"                    # anotarlo para abrir el panel en el móvil
export UAX_PYTHON=~/uax-venv/bin/python   # solo si se usa la IA local
sh scripts/mission.sh --ultrasonido D2:D3 --modo esperar --duracion-s 8 \
    --modelo-dir models/actual --cableado-verificado --zona-despejada-confirmada \
    --interruptor-hat-accesible --avance-fisico-supervisado
```

En el móvil: `http://<IP-de-la-Pi>:8080/?clave=<token>` y pulsar **INICIO**. Al salir se imprime un resumen JSON con el resultado y el último estado. Los umbrales (25/45/60 cm), la velocidad (30 %) y los tiempos son valores de software iniciales, **no distancias de frenado medidas**: hay que medirlos en banco y en suelo antes de fijarlos.

Módulos: `stop_arbiter.py` (parada enclavada con fuente y motivo, rearme nominal), `control_bus.py` (buzón entre panel y misión: `PARADA` se aplica en el acto), `autonomy.py` (política pura), `steering_backend.py`, `mission_runner.py` (bucle de la misión con todo inyectado) y `mission_cli.py`. Pruebas: `test_stop_arbiter_bus.py`, `test_autonomy.py`, `test_mission_runner.py` y `test_mission_cli.py`.

### Bahía por obstáculo y varias rondas

- `--estacion-por-obstaculo S` (solo `--modo esperar`): si el robot está parado por obstáculo (lectura válida dentro del umbral de parada) durante `S` segundos seguidos, se considera que ha llegado a la bahía y hace la inspección en ese momento (evento `STATION_BY_OBSTACLE`). Un sensor inválido o retirar el obstáculo reinicia la cuenta. Con `--exigir-estacion`, si se agota `--duracion-s` sin bahía, para con `STATION_NOT_REACHED` sin inspeccionar.
- `--rondas N` (1–10): varias misiones en el mismo proceso, cada una con su INICIO. A partir de la segunda hay que pulsar **R** en la terminal («robot colocado en la salida») antes de INICIO; sin R, `ROUND_NOT_CONFIRMED`. Un INICIO pulsado antes de que la ronda esté lista se rechaza (`STALE_START`). Si una ronda acaba con una parada enclavada no hay más rondas. Cada ronda imprime una línea JSON con `ronda` y `rondas`.

### Estado final, API diferida, telemetría y batería

- **Estado final decidido por la IA** (el robot sigue parado): OK → `BAHIA_LIMPIA`; INCIDENCIA → `INCIDENCIA_ABIERTA`, que bloquea la siguiente ronda (`INCIDENT_NOT_ACKNOWLEDGED`) hasta pulsar «Incidencia revisada» en el panel (`POST /api/revisada`) o la tecla **A** en la terminal. Ninguna de las dos mueve el robot.
- **API diferida por foto:** con `--api-externa`, tras inspeccionar una bahía se envía en segundo plano **una solicitud por cada foto válida** del turno (por defecto 3), en serie para respetar límites de cuota. Si una llamada falla por timeout, red o error 5xx, la misión reintenta esa foto con su distancia cada `--api-reintento-s` (15 s) durante `--api-reintentos-min` (10 min); el panel publica `api_reports` por foto y resume el conjunto en `api_state` (`AVAILABLE` si llegaron todas, `PARTIAL` o `UNAVAILABLE`), conservando siempre la decisión local. Los errores 4xx o respuestas inválidas no se reintentan.
- **Informe final automático (`mission_report.py`):** al terminar la misión (en el `finally` de `mission_cli.py`, tras esperar de forma acotada a los envíos de API en curso), se generan `informe.html` y `resumen.json` dentro de `--informes-dir` (`datos/misiones/<mission_id>/`, o en la carpeta temporal `uax-sim-*` en simulación). El HTML es autocontenido (fotos reducidas e incrustadas en base64, mapa esquemático SVG de bahías con su estado `BAHIA_LIMPIA` / `INCIDENCIA_ABIERTA`, decisiones locales e informes de la API por foto, incidencias y hoja de estilo de impresión) y es puramente informativo: un fallo al escribirlo se registra sin alterar el código de salida ni ordenar motores.
- **Telemetría registrada:** a 4 Hz en `--telemetria-dir` (`datos/telemetria/`), sin token ni rutas, con un resumen por ronda (intervalo medio y máximo, fases). El panel calcula además el intervalo real de actualización del estado y muestra en una franja fija junto a PARADA la frecuencia del latido del móvil. Tras una parada publica `stop_applied_ms` (tiempo de software hasta la orden de velocidad 0) y, en pérdida de enlace, la antigüedad del latido.
- **Fase y historial:** `phase_label` (ESPERA, DESPLAZAMIENTO, OBSTÁCULO, INSPECCIÓN, PARADA, BAHÍA LIMPIA, INCIDENCIA ABIERTA/REVISADA) y los últimos 12 eventos con su hora.
- **Batería:** tensión leída de la HAT cada 2 s (si la librería lo permite) y aviso bajo `--bateria-baja-v` (7,0 V); solo avisa, no para.

### Modo simulación (sin robot)

`--simulado` ejecuta la misión real (política, panel, IA, rondas, estados finales, API, telemetría) con un mundo simulado en `simulation.py`: movimiento a partir de las órdenes reales, caja y pared con un ultrasonido simulado (ruido ±0,5 cm), retirada de la caja (`--sim-retirar-caja-s`), cámara que genera JPEG válidos (o copia de `--sim-fotos`), IA simulada (`--sim-ia ok|incidencia|alterna`) o la real si hay modelo, pista con curva y bahía para el modo línea y batería. No importa `robot_hat` ni toca GPIO; el panel muestra «SIMULACIÓN — no hay robot». En simulación la tecla R devuelve el robot a la salida. Lanzador para el portátil: `sh scripts/simular_mision.sh [--linea]`. No simula inercia, deslizamiento, eco ni luz reales.

### H4: reto final con seguimiento de línea

Flujo del reto (pista de 2–2,5 m con curva, bloque en la pista, bahía marcada):

1. Calibrar sobre la pista: `sh scripts/calibrate_grayscale.sh --izquierdo A0 --central A1 --derecho A2 --con-marca --muestras 20 --cableado-verificado --sobrescribir` (en moqueta con cinta estrecha, LÍNEA sobre un parche negro y MARCA de papel en 3–4 capas: [GUIA §13.2](GUIA_PRUEBAS_H4.md#132-procedimiento-de-calibración-de-grises-en-la-moqueta-aprendido-el-3-dic)).
2. Comprobar sin motores, moviendo el robot con la mano: `sh scripts/probar_linea.sh --calibracion calibracion_grises.json --cableado-verificado`.
3. Ensayos previos e intentos: `sh scripts/ensayo_mision.sh --linea --previo N --persona NOMBRE` y `sh scripts/ensayo_mision.sh --linea --intento N --api --persona NOMBRE` (modo línea con `--servo-verificado`, `--exigir-estacion`, `--duracion-s 60` y `--modelo-dir models/actual`; comprueba antes la calibración y el servo). Se guardan como `previoN` / `intentoN` en `datos/ensayos/` y en `datos/ensayos.csv` con tipo `linea`. Guion del turno: [docs/GUION_RETO_17DIC.md](docs/GUION_RETO_17DIC.md).
4. Comparar con los ensayos de H3: `python3 tools/comparar_ensayos.py --solo reales --salida comparacion.md` (`--solo reales` quita las filas `[SIMULADO]` y las de patrulla).

**Ajuste:** `--linea-kp` (1–100), `--linea-kd` (0–20) y `--linea-velocidad` (0,20–0,30). `python tools/ajustar_linea_sim.py` barre kp/kd/velocidad en simulación sobre pistas con curvas de 40–100 cm: los valores por defecto (kp 22, kd 1,5) llegan al 100 % sin saturar la dirección; kp 34 reduce un 22 % el error lateral pero satura. **Solo simulación: falta validarlo en pista.**

**Duración:** máximo 30 s en recta; hasta 60 s solo en `--modo linea` (la línea acota el recorrido: sin línea más de 0,5 s, el robot se bloquea).

**Recuperación de línea hacia delante (`--recuperar-linea`, experimental, desactivada por defecto):** al perder la línea avanza a velocidad mínima girando hacia el último lado visto, como mucho `--recuperar-linea-s` (máx. 3 s), solo con el ultrasonido válido y libre, con tres recuperaciones como máximo y un tope total de tiempo sin línea; si no la recupera, bloqueo enclavado. **No usar en pista hasta medir la velocidad al 20 %, el radio de giro y la frenada, y con al menos 1 m libre a los lados** (revisión de seguridad física).

**Marcha atrás / K-turn (`--linea-marcha-atras`, desactivada por defecto):** al perder la línea **no** enclava de inmediato. Secuencia conservadora (toda la tracción pasa por `stop_arbiter` / `MissionRunner._apply`):

1. Asentamiento (`--linea-settle-s`, **0,15 s** por defecto con el flag; tracción 0 **sin** centrar el servo).
2. Marcha atrás a velocidad mínima con dirección **opuesta** al último lado visto (Ackermann: `steer_back = -last_side * max_steer`).
3. Asentamiento otra vez.
4. Avance con confirmación de línea (0,2 s continuos).

Tope por fase: `--linea-marcha-atras-s` (1,5 s por defecto; 0,3–3). Como mucho **3** ciclos por recorrido; si no recupera → `LINE_REVERSE_EXHAUSTED`. Con `--linea-settle-s 0` se comporta como la búsqueda corta original de `f8b59be` (sin asentamiento ni avance encadenado). La bahía no se evalúa durante la maniobra (`station_allowed=False`) y ni la marcha atrás ni el asentamiento suman a `--bahia-min-marcha-s`. **No exige** `--recuperar-linea`. Marcha atrás **sin** ultrasonido trasero: mano en el interruptor de la HAT.

```sh
# Pista con curvas ≥ 90° / zigzags (ensayo; mano en el interruptor)
sh scripts/ensayo_mision.sh --linea --previo N --persona NOMBRE -- --linea-marcha-atras
# Búsqueda corta sin K-turn (como antes de la unificación)
sh scripts/mission.sh --modo linea --simulado --linea-marcha-atras --linea-settle-s 0
# Simulación de portátil
sh scripts/simular_mision.sh --linea -- --linea-marcha-atras --linea-settle-s 0.15
```

Código: `line_drive.py` (`reverse_search_s` / `reverse_settle_s`), `simulation.py` (`drive_backward`). Pruebas: `tests/test_linea_marcha_atras.py` (API corta, settle 0) y `tests/test_line_recovery_kturn.py` (FSM, signos, bahía, hairpin). Checklist: [CHECKLIST_RETO_LINEA.md](CHECKLIST_RETO_LINEA.md). Guía de flags: [GUIA_PRUEBAS_H4.md §14](GUIA_PRUEBAS_H4.md#14-calibración-y-sonda-en-moqueta).

### Scripts de la sesión

| Script | Qué hace |
| --- | --- |
| `scripts/preparar_sesion.sh` | Comprueba hora, código, IA, modelo (SHA-256), supervisor, botón USR, rearme, ultrasonido, temperatura y API; genera el token del panel en `datos/sesion.env` y muestra la URL (y un QR si hay `qrencode`) |
| `scripts/ensayo_mision.sh` | Lanza la misión con la configuración de `datos/sesion.env` tras una lista de comprobación (`s` para seguir), guarda el registro en `datos/ensayos/` y una fila por ronda en `datos/ensayos.csv` |
| `tools/resumen_ensayos.py tabla` | Tabla Markdown de los ensayos con medias, para `docs/pruebas.md` |
| `scripts/p04_sin_internet.sh` | Corta solo Internet (mantiene la red local), guía los casos de IA y restaura la red al salir |
| `scripts/prueba_api.sh` | Llamada real a la API con la última foto y distancia, y fallo forzado por timeout |
| `scripts/probar_linea.sh` | H4: muestra, **sin mover motores**, qué ve cada sensor de grises y hacia dónde giraría al mover el robot con la mano por la pista; `tools/analizar_linea.py` resume los registros |
| `scripts/copiar_a_clase.sh` | Copia el código al repo de clase para la entrega (`--simular` para ver qué haría) |

### Paradas sin Ctrl+C

Además del panel, la misión escucha por defecto el **teclado** de la terminal donde se lanzó: **espacio**, **P** o **S** piden la parada y la enclavan en el siguiente ciclo de control (fuente `KEYBOARD`; latencia sin medir en el robot). Se desactiva con `--sin-parada-teclado`. Con `--parada-boton-hat` también vigila el **botón USR de la Robot HAT** (GPIO25, leído con `pinctrl get 25`, sin librerías Python nuevas): una pulsación confirmada en dos lecturas para y enclava (fuente `HAT_BUTTON`). La polaridad del botón no está medida: `--nivel-activo-boton-hat lo|hi` (por defecto `lo`). Si el botón no se puede leer al arrancar, queda desactivado (solo se registra); con `--parada-boton-hat-estricta`, la misión se para. Si deja de poder leerse **en marcha**, la misión se para siempre (`HAT_BUTTON_LOST`). El teclado no funciona si la misión no se lanza desde una terminal (por ejemplo, como servicio). Ninguna de estas paradas depende de Ctrl+C; todas son **lógicas** (dentro del proceso). Las que no dependen del proceso son el supervisor externo y el interruptor de la HAT. Código: `stop_sources.py`; pruebas: `test_stop_sources.py`.

### Inspección en la bahía

`station_inspection.py` hace la inspección cuando el robot ya está parado: toma 1–5 fotos (`--fotos-estacion`), las clasifica y decide `OK` **solo si todas las fotos válidas dicen `sin_residuo` con confianza suficiente**. Si alguna ve residuo, hay desacuerdo, baja confianza, falla la cámara o el modelo, la decisión es `INCIDENCIA` con su motivo (`WASTE_DETECTED`, `DISAGREEMENT`, `UNCERTAIN`, `CAPTURE_FAILED`, `MODEL_ERROR`, `INSUFFICIENT_PHOTOS`). Cada incidencia se añade a `--incidencias` (por defecto `datos/incidencias.jsonl`) con la bahía (`--estacion`, por defecto `BAHIA-1`) y se prepara el informe externo, que **no se envía** (no hay credenciales de la API). Pruebas: `test_station_inspection.py`.

#### Mapa de residuos (`/mapa`, Amaia)

Cada incidencia se guarda con **dónde se detectó**, y el panel la dibuja en el plano de la pista junto al robot en directo.

- **Plano de la pista (`track_map.py`):** se describe en un `pista.json` con los tramos en orden (rectas y curvas a izquierda o derecha) y la distancia de cada bahía medida por la línea desde la salida. Ver `pista.ejemplo.json`; se pasa con `--pista pista.json`. Sin `--pista` se usa la pista del simulador.
  - Coordenadas en cm: la salida es (0, 0), +x hacia delante y +y a la izquierda.
- **Posición de cada incidencia** (campo `position` de `incidencias.jsonl`):
  - la estimada en directo si la misión tiene `read_pose`: en simulación, la real del robot simulado; en el robot, la odometría cuando exista;
  - si no hay, **la de su bahía** en el plano (`source: "bahia"`).

  Los registros antiguos sin posición se siguen leyendo.
- **Mapa pequeño en el panel principal:** pista, bahías, robot con su rastro y los residuos pendientes por color. Está en la misma página que manda el latido, así que **el móvil que supervisa no tiene que cambiar de pestaña**: cambiar de pestaña para el robot por pérdida de enlace.
- **Página `/mapa`**, para revisar desde otro dispositivo o después de la misión (el botón «Copiar enlace del mapa» del panel da la dirección con la clave). Permite:
  - filtrar pendientes o todas;
  - ver el detalle con la foto;
  - marcar **«Residuo retirado»** o **«Descartar»** (añade un evento a `IncidentLog`; no se puede deshacer);
  - **exportar** a CSV (se abre en Excel) o GeoJSON en coordenadas locales de la pista.

  **No envía latidos ni puede mover el robot.**
- **Seguridad:**
  - Todas las rutas `/api/mapa*` piden la clave del panel.
  - El cliente solo pide fotos por id de incidencia, y solo se sirven JPEG de dentro de `--fotos-dir`. No se sirven rutas, enlaces simbólicos que salgan de la carpeta ni archivos de más de 3 MB.
  - El CSV neutraliza las celdas que empiezan por `=`, `+`, `-` o `@`.
- **Sin el robot:** `sh scripts/simular_mision.sh --linea --sim-ia incidencia`, y abrir el panel.
- **Pruebas:** `test_waste_map.py` (plano, posición, fotos, cierre, exportación, rutas y JavaScript), `PoseTests` y `WasteMapWiringTests`, y `test_e2e_mision.py` (`test_b4_mapa…`).

#### Prueba de oscuridad (`IMAGEN_OSCURA`, Amaia)

A oscuras el ultrasonido y los motores funcionan igual, pero la cámara saca fotos casi negras. Antes la IA daba `INCIDENCIA` por baja confianza (seguro, pero sin decir por qué); ahora el motivo es claro:

- **Foto oscura → `INCIDENCIA` con motivo `IMAGEN_OSCURA`**, sin ejecutar el modelo (a oscuras su respuesta no vale, ni siquiera un OK muy seguro). `image_brightness.py` mide el brillo medio de la foto (0–255) y la considera oscura por debajo de `--umbral-oscuridad` (35 por defecto; 0 desactiva la comprobación). Las fotos de la sesión del 24 nov con luz normal dan ~236.
- **En la bahía:** si ninguna foto ve residuo y alguna salió oscura, el motivo final es `IMAGEN_OSCURA`. Si otra foto sí ve residuo, manda `WASTE_DETECTED`. Nunca puede salir `OK`.
- **Aviso antes de la inspección:** mientras la misión espera INICIO (al preparar cada ronda y cada 20 s), hace una foto de prueba de 640×480 en un temporal, que no va a las evidencias. Si está oscuro, el panel muestra en *Conexión robot* `POCA LUZ: …` y el registro anota `LIGHT_LOW`. **Solo avisa:** no bloquea el INICIO ni hace fotos con el robot en marcha.
- **Sin el robot:** `sh scripts/simular_mision.sh --sim-ia oscura --rondas 1` enseña el aviso y la incidencia `IMAGEN_OSCURA` en el panel.

En el robot: apagad la luz (o tapad la cámara) con la misión esperando INICIO. En ≤ 20 s debe salir `POCA LUZ` en el panel; al llegar a la bahía la decisión debe ser `INCIDENCIA` con motivo `IMAGEN_OSCURA`. Si con la luz normal saliera `IMAGEN_OSCURA`, bajad el umbral (`--umbral-oscuridad 20`) y anotadlo. Pruebas: `test_image_brightness.py`, `test_local_inference.py` (`DarkImageTests`), `test_station_inspection.py` (`DarkStationTests`), `test_mission_runner.py` (`LightWarningTests`) y `test_e2e_mision.py` (`test_b2_oscuridad…`).

### Modo línea (`--modo linea`)

Sigue una línea con los tres sensores de grises (`--grises A0,A1,A2`) y se para en la bahía, marcada con una banda transversal más clara/oscura que la línea. El orden de prioridad en cada ciclo es: **obstáculo** (espera como en `esperar`) → **línea** (control PD sobre la dirección y velocidad reducida en curva) → **bahía** (parar e inspeccionar). Si pasa más de 0,5 s sin ver la línea (contando lecturas inválidas y esperas por obstáculo), se bloquea y enclava la parada (no busca girando). En ese medio segundo avanza a ciegas al 70 % de la velocidad: la distancia recorrida está sin medir. Si no llega a la bahía en `--duracion-s`, se para con `STATION_NOT_REACHED` y no inspecciona. Exige `--servo-verificado` y una calibración previa en el suelo de la pista:

```sh
sh scripts/calibrate_grayscale.sh --izquierdo A0 --central A1 --derecho A2 --con-marca --muestras 20 --cableado-verificado
sh scripts/mission.sh --ultrasonido D2:D3 --modo linea --servo-verificado --duracion-s 20 \
    --calibracion-grises calibracion_grises.json --modelo-dir models/actual --cableado-verificado \
    --zona-despejada-confirmada --interruptor-hat-accesible --avance-fisico-supervisado
```

Los canales de `--grises` deben coincidir con los de la calibración (si no, `GRAYSCALE_CHANNELS_MISMATCH`). La calibración (`calibracion_grises.json`, fuera de git) guarda por canal la media y la dispersión de suelo, línea y marca; se rechaza si no hay margen suficiente entre superficies. Las ganancias (kp 22, kd 1,5) son valores iniciales **sin ajustar en el robot**. Código: `grayscale_calibration.py`, `line_follow.py`, `line_drive.py`; pruebas: `test_grayscale_calibration.py`, `test_line_follow.py`, `test_line_drive.py`.

**Sin probar en el robot:** botón USR (polaridad), teclado en la Pi por SSH, calibración de grises real, seguimiento de línea, ganancias y votación con la cámara real. Todo lo anterior está probado solo con robot simulado.

### Ensayos antes de usar la misión en suelo

Siempre con las ruedas elevadas primero y una mano en el interruptor de la HAT. En cada ensayo se registra persona, fecha, commit, tensión de batería, journal y vídeo con reloj visible. Ningún resultado se da por bueno sin registro en `docs/pruebas.md` del repositorio de clase.

1. **Servo de dirección:** qué canal (P0, P1, P2) mueve la dirección, el signo y la corrección de centrado; topes mecánicos a ±10° y ±25°.
2. **B1–B2** (`scripts/bench_stop_tests.sh`): ¿siguen girando los motores con Python muerto? ¿Los para el pulso de reset del MCU y siguen parados 60 s? Cinco repeticiones cada uno (B3, reset mantenido, suprimido). **Si B2 falla, el supervisor no vale y no se pasa al suelo.**
3. **Supervisor de extremo a extremo:** con la misión armada, `kill -STOP <pid>` y medir el tiempo hasta que paran las ruedas y se crea el latch.
4. **Pérdida del panel:** modo avión en el móvil y cerrar la pestaña, cinco veces: tiempo hasta parar (objetivo ≤2 s).
5. **PARADA, Ctrl+C y botón USR:** tiempos; polaridad de USR con `pinctrl get 25`.
6. **Sensor:** tapar el eco, mano a 1–3 cm y a 25 cm, superficie blanda o en ángulo, espacio abierto de más de 3 m: debe esperar parado.
7. **Reinicio de la Pi con motores girando:** qué hacen hasta que actúa `uax-mcu-hold`.
8. **Suelo, `--modo esperar` sin servo:** distancia real de parada frente a un bloque, diez veces (margen ≥10 cm sobre el umbral) y tiempo de reanudación al retirarlo.

`--modo sortear` y `--modo linea` solo después de todo lo anterior y del punto 1; `sortear` nunca en la demostración del reto. Siempre en suelo, nunca sobre una mesa: no hay detección de bordes. Para el modo línea, además: con la línea perdida (sensores tapados o fuera de la pista), comprobar en banco que se bloquea en ≤0,5 s y medir en suelo cuánto avanza.

### Modo rampa (`--rampa`, subida confirmada desde el panel)

Con un solo ultrasonido el robot **no puede distinguir una rampa de una caja**: el haz toca la superficie inclinada unos 15–20 cm más allá del pie, así que la distancia baja al acercarse y el robot se para delante. Además, al 30 % patina. `ramp.py` no intenta adivinarlo: **lo confirma una persona**.

1. Con `--rampa`, cuando el robot está parado ante «algo» (`OBSTACLE_STOP_DISTANCE`), el panel muestra **«ES UNA RAMPA: SUBIR»** (`POST /api/rampa`, con token). Si no se pulsa, el robot sigue parado como siempre.
2. Al confirmarlo, sube **recto** con `--rampa-potencia` (0,40/0,45/0,50) durante como mucho `--rampa-max-s` (0,5–5 s; 3 por defecto). El panel muestra la fase `RAMPA` y el historial anota `RAMP_ACCEPTED` y `RAMP`.
3. **Durante la subida siguen todas las paradas**: PARADA del panel, pérdida de enlace, supervisor, botón y teclado. Además se para si el ultrasonido ve algo a `--rampa-parada-cm` o menos (10 por defecto, mínimo 8) o si pierde la lectura más de 0,6 s.
4. Pasado el tiempo vuelve al 30 % **sin pararse en la pendiente** si delante hay más de 25 cm. Si no, se detiene y puede volver a ofrecer la subida.

Límites que impone el programa:
- solo en `--modo esperar`;
- con `--estacion-por-obstaculo`, como mínimo 10 s, para dar tiempo a confirmar antes de que tome la rampa por la bahía;
- en el robot real, exige `--rampa-probada-en-banco`.

**Prueba de banco antes de usarlo** (Lorenzo): `terminal_drive.sh --potencia-rampa 0.40|0.45|0.50` mueve las ruedas con esa potencia como mucho 3 s por fase, con la parada por Enter, Ctrl+C, obstáculo y tiempo de siempre. Pasos en `SESION_ROBOT_H3.md`, apartado 8b.

Sin robot: `sh scripts/simular_mision.sh --rondas 1 --sim-caja-cm 0 --sim-pared-cm 300 --sim-rampa-cm 60 --rampa`. En la rampa simulada, por debajo del 40 % las ruedas patinan al pie.

Pruebas: `test_ramp.py`, `test_mission_runner.py` (`RampModeTests`), `test_mission_cli.py` (`RampOptionTests`), `test_web_panel.py`, `test_simulation.py` (`SimRampTests`) y `test_e2e_mision.py` (`test_b3_rampa…`).

## Panel web local (H3)

El panel web es una página pequeña, pensada para el móvil, que sirve el propio robot en la red local (`web_panel.py`, `web_panel_page.py`). Muestra, con refresco de al menos una vez por segundo: estado de la misión y hora, distancia (con la hora de la medida y si está `FRESH`, `STALE` o `INVALID`), decisión local (`OK` o `INCIDENCIA`, con confianza y latencia), estado y resumen de la API externa, conexión y estado de la parada (enclavada, fuente y motivo). Tiene dos botones: **INICIO**, que pide confirmación («¿Zona despejada y persona junto al robot?»), y **PARADA**, grande, roja y sin confirmación.

La web nunca envía órdenes de motor: solo deposita intenciones (`INICIO`, `PARADA`) y latidos en el buzón de control; la misión decide.

**Cómo abrirlo:** con el móvil en la misma Wi-Fi que el robot, abrir `http://<IP-del-robot>:8080/?clave=<token>`. La página guarda el token solo en memoria y lo quita de la barra de direcciones.

**Token:** todas las rutas `/api/*` exigen la cabecera `X-Panel-Token`; sin ella responden 403. La excepción es la **PARADA**: si llega sin token válido (o con JSON roto), la parada se aplica igualmente y la respuesta indica que el token era inválido, porque parar nunca debe bloquearse. El token se pasa por la variable `UAX_PANEL_TOKEN` (mínimo 16 caracteres) y no se sube al repositorio. Viaja sin cifrar por la red local: es una barrera mínima, no seguridad fuerte.

**Enlace perdido, frecuencia del latido y API caída:** la página envía un latido cada 250 ms y pide el estado cada 500 ms. Junto a la barra inferior fija de **PARADA** muestra siempre una franja con la frecuencia real de latidos aceptados (`lat/s`), el hueco máximo de los últimos 10 s y `panel_heartbeat_age_s` del servidor (en verde si el hueco es menor que 0,5 s y en rojo si lo supera); `#frec` indica aparte la frecuencia de actualización de `/api/estado`. Si no logra contactar con el robot durante más de 1 s, muestra en grande «ENLACE PERDIDO — el robot se habrá detenido» con la hora del último dato. Es distinto de `API_NO_DISPONIBLE`, que aparece en su propio recuadro cuando falla la API externa y el enlace local sigue vivo.

**Última inspección, incidencias e histórico de misiones:** el panel muestra la foto de la última inspección (la más reciente de `--fotos-dir`; el móvil no elige archivo), las 10 últimas incidencias de `--incidencias` y una tarjeta **Misiones anteriores** alimentada por `--informes-dir`. Todas las rutas (`GET /api/foto`, `GET /api/incidencias`, `GET /api/misiones` y `GET /api/misiones/<id>/informe`) exigen el token; la foto se limita a `.jpg`/`.jpeg` de hasta 3 MB sin seguir enlaces simbólicos, y el histórico devuelve las 20 últimas `resumen.json` y sirve cada `informe.html` validando el identificador con lista blanca y sin rutas. Son consultas de solo lectura que no depositan intenciones en el buzón de control. Probado con pruebas automáticas, no en un móvil real.

**Límites:** la PARADA del panel es una parada **lógica**, dentro del proceso de control; la que no depende de ese proceso es el supervisor externo y la física, el interruptor de la HAT. Cuerpos de más de 1 KB se rechazan (413). Sin cifrado ni cuentas de usuario: solo en una red local de confianza.

## Comprobar el servo de dirección en banco

`scripts/check_steering.sh` guía la verificación del servo con las ruedas elevadas: mueve el canal elegido a 0°, ±10° y ±25°, pregunta en cada paso qué se movió (dirección o cámara) y hacia dónde, permite ajustar el centrado (`--ajustar-centro`) y termina con el comando sugerido para la misión (`--servo-direccion … --offset-direccion … --servo-verificado`) o con «NO usar --servo-verificado todavía». Siempre centra al salir. Guarda las respuestas en `datos/verificacion_servo.json`.

```sh
sh scripts/check_steering.sh --canal P1 --invertir --ruedas-elevadas --interruptor-hat-accesible --persona NOMBRE
```

## Centrar las ruedas delanteras

`scripts/centrar_ruedas.sh` es una utilidad **manual e independiente** (no forma parte del ciclo de la misión ni del panel): lleva el servo de dirección a **0° lógico** (aplicando el mismo `--offset-direccion` / inversión que la misión) y deja la **tracción a 0**. No mueve los servos de la cámara. Toda orden pasa por los backends de tracción/dirección y por `stop_arbiter`: si hay una parada enclavada no energiza el servo, intenta `stop` y sale con código `1`. En banco exige `--ruedas-elevadas` y `--interruptor-hat-accesible`; con `--simulado` ensaya la lógica sin `robot_hat`.

```sh
sh scripts/centrar_ruedas.sh --simulado
sh scripts/centrar_ruedas.sh --ruedas-elevadas --interruptor-hat-accesible \
    --servo-direccion P1 --offset-direccion 0
```

## Recoger las evidencias de una sesión

`scripts/recoger_evidencias.sh sistema` guarda en `evidencias/` (solo lectura) la versión del sistema, Python, robot-hat, temperatura, red, modelo y estado de los servicios. `scripts/recoger_evidencias.sh empaquetar --nombre sesion-26nov` junta en un `.tar.gz` las evidencias, `datos/`, las mediciones, la calibración, los registros de B1–B2 y las fotos de la misión (sin modelos ni `dataset/`, y excluyendo cualquier archivo con una clave) e imprime el `scp` para traerlo al portátil.

## Registrar mediciones de los ensayos

`scripts/mediciones.sh` (o `python3 tools/mediciones.py`) apunta a mano en un CSV las mediciones de los ensayos con el robot, sin tocar hardware: latencias de parada (tecla, móvil, botón USR, pérdida de enlace), B1–B2 (SI = los motores se paran), margen de frenado, reanudación, línea perdida y polaridad del botón USR. Cada fila guarda fecha, persona, commit, batería, vídeo y notas; nunca sobrescribe.

```sh
sh scripts/mediciones.sh nuevo --ensayo perdida_enlace --persona NOMBRE --bateria-v 7.9   # pide las repeticiones
sh scripts/mediciones.sh anotar --ensayo latencia_tecla --persona NOMBRE --valor 180 --video v03.mp4
sh scripts/mediciones.sh resumen      # n, media, mín, máx y objetivos no cumplidos
sh scripts/mediciones.sh markdown     # tabla para pegar en docs/pruebas.md del repo de clase
```

## Supervisor de parada independiente (H3)

Un proceso aparte, el supervisor (`deploy/supervisor/uax-supervisor.sh`, servicio systemd de root escrito en `sh`, no en Python), vigila al proceso de control y puede parar el robot aunque ese proceso Python se cuelgue o muera. **Parte de una hipótesis que no está verificada:** que un pulso de reset de 10 ms del microcontrolador de la HAT (GPIO5 en bajo y de nuevo en alto) detiene los motores. El reset **mantenido** se eliminó tras el incidente del 30-nov-2026 (con el supervisor activo dejó girar sola una rueda): `RESET_HOLD=1` se rechaza. Hasta superar los ensayos B1–B2 con el supervisor activo no es una parada válida.

**Capas:**

1. **Interruptor físico de la HAT:** la única parada que no depende de la Pi. Siempre al alcance de la persona que supervisa.
2. **Supervisor (root):** cada 50 ms escribe `supervisor.hb` y comprueba `control.hb` (edad máxima 0,5 s), `panel.hb` (0,5 s), el botón USR de la HAT (GPIO25) y `stop.latch`. Los dos latidos solo se exigen con el robot «armado» (existe `armed`, que la misión crea al empezar a moverse y borra al parar limpiamente).
3. **Al disparar:** da un pulso de reset de 10 ms en GPIO5 (no lo mantiene), deja GPIO23/24 (pines de dirección D4/D5) en entrada con pull-down (`ip pd`), crea `stop.latch` con motivo y hora, envía SIGTERM a `uax-mision.service` (para que Python ordene `speed(0)`), espera 0,15 s y después SIGKILL; también termina el proceso de control si se lanzó a mano (PID leído de `ctl/hat.lock` o `ctl/armed` y validado antes de señalarlo), enciende el LED (GPIO26) y lo registra en el journal. También dispara si la misión deja `ctl/stop.request` (lo hace en cualquier parada enclavada estando armada), aunque no esté armado.
4. **Watchdog de systemd del proceso de control** (plantilla `deploy/systemd/uax-mision.service`: `WatchdogSec=1s`, SIGKILL, sin reinicio) y `ExecStopPost`, que dispara el supervisor si el control sale de forma anómala o estando armado.
5. **Arranque:** `uax-mcu-hold.service` da un pulso de reset al MCU (no lo deja en reset) y crea `stop.latch` con motivo `BOOT` en cada arranque. Por eso **tras encender la Pi hay que rearmar** antes de la primera misión.

Los ficheros viven en `/run/uax-robot` (configurable con `UAX_RUN_DIR`), separados por privilegios: la raíz es `root:root 0755` y solo el supervisor escribe en ella (`supervisor.hb`, `stop.latch`); el subdirectorio `ctl/` es `root:<grupo> 1770` y en él escribe la misión (`control.hb`, `panel.hb`, `armed`, `stop.request`). El supervisor solo lee `ctl/`, con lecturas acotadas, y dispara ante enlaces simbólicos, FIFO o contenido ilegible estando armado. `mission.sh` no acepta `INICIO` si `check_supervisor()` no indica `ready`, y lo comprueba en cada ciclo; prescindir de él exige `--sin-supervisor-autorizado-por NOMBRE`.

**Instalación (nunca automática):**

```sh
sh scripts/install_services.sh --simular             # ver qué haría
sudo sh scripts/install_services.sh --confirmo --grupo admin   # solo instala: NO habilita ni arranca nada
sudo sh scripts/install_services.sh --confirmo --grupo admin --habilitar   # SOLO tras pasar el banco B1-B2
sudo sh scripts/install_services.sh --desinstalar --confirmo
```

Sin `--habilitar` solo copia los ficheros; `--habilitar` es explícito y solo debe usarse tras pasar el banco. Instala en `/usr/local/lib/uax-robot` y `/etc/systemd/system`. El grupo (`--grupo`, o el del usuario que usa `sudo`) es obligatorio: es el del usuario que ejecuta la misión y el único que puede escribir en `ctl/`; sin él la misión no puede moverse. Crea `/etc/default/uax-robot` con permisos `0600` de root, donde se guardan `UAX_RUN_GROUP` y, si se usa el servicio, `UAX_PANEL_TOKEN`. `uax-mision.service` es una plantilla: no se instala; se copia y edita a mano (usuario, rutas, token) solo después de superar los ensayos de banco.

**Rearme (siempre manual, nombrando a quien lo confirma):**

```sh
sudo /usr/local/lib/uax-robot/uax-supervisor.sh --rearmar --confirmado-por SU_NOMBRE
```

Se rechaza si el servicio de control está activo o `control.hb` es reciente. Borra `stop.latch` y `armed` y deja GPIO5 en alto (`pinctrl set 5 op dh`, como hace el SDK).

**Ensayos de banco B1–B2 (obligatorios antes de confiar en él).** B3 (reset mantenido) está suprimido: el script lo rechaza. Ruedas elevadas y una persona con la mano en el interruptor de la HAT:

```sh
sh scripts/bench_stop_tests.sh
```

En otra terminal se mueven los motores con `sh scripts/terminal_drive.sh --ultrasonido D2:D3 --umbral-obstaculo-cm 25 --recorrido-s 3 --cableado-verificado --zona-despejada-confirmada --interruptor-hat-accesible --avance-fisico-supervisado`.

- **B1:** `kill -9` del proceso con los motores girando. ¿Siguen girando?
- **B2:** pulso de reset de 10 ms en GPIO5, repetible (`--repeticiones N`, 5 por defecto). En cada repetición se anota hora, ¿paró? (S/N) y ¿se movió algo en 60 s? (S/N).
- ~~B3~~ (reset mantenido): **suprimido** tras el incidente del 30-nov; no se ejecuta.

El script guarda un registro con fecha. Comprobad también con `pinctrl get 25` la polaridad del botón USR (`USR_ACTIVE_LEVEL`). **Si B2 no para los motores, o algo se mueve después, el supervisor no es una parada válida.**

**Límites honestos:** no es independiente de la Pi (corre en la misma Raspberry): si se cuelga la Pi entera, solo queda el interruptor de la HAT. Si el supervisor muere, systemd lo reinicia y la misión deja de considerarlo listo al caducar `supervisor.hb`. El reset del MCU puede mover los servos o dejarlos en posición indeterminada. Hay una ventana de unos segundos al encender antes de que `uax-mcu-hold` actúe. Solo `ctl/` es escribible por el grupo del usuario de control: un proceso comprometido de ese usuario podría falsificar latidos (pero ese usuario ya puede mover el robot con el SDK).

## IA local MobileNetV2 (H3)

Clasificador de residuos que se ejecuta en la Pi, sin Internet, sobre una foto hecha con el robot **detenido** en la bahía (`vision_model.py`, `local_inference.py`, clases en `waste_classes.py`). Clases, en este orden: `sin_residuo`, `carton_papel`, `plastico`, `metal`, `vidrio`, `organico`, `textil`, `otros_residuos`. La decisión del reto se obtiene así:

| Resultado del modelo | Decisión | Motivo |
| --- | --- | --- |
| `sin_residuo` con confianza ≥ umbral (0,7 por defecto) | `OK` | `CLASSIFIED` |
| Un material con confianza ≥ umbral | `INCIDENCIA` (con `category`) | `WASTE_DETECTED` |
| Confianza baja, fallo, timeout, modelo ausente o etiquetas no válidas | `INCIDENCIA` | `LOW_CONFIDENCE`, `MODEL_ERROR`, `TIMEOUT`, `MODEL_MISSING`, `LABELS_INVALID`, `IMAGE_INVALID` |

Un modelo entrenado **sin** la clase `sin_residuo` (por ejemplo, solo con RealWaste) es válido pero **nunca puede dar `OK`** (`can_report_ok: false`). La IA nunca ordena movimiento; el robot permanece detenido. El panel muestra la clase, la confianza, la latencia y el motivo.

**Datos:** [RealWaste](https://doi.org/10.24432/C5SS4G) (UCI, CC BY 4.0, hay que citarlo) como base: 4.752 fotos de objetos sueltos sobre un suelo gris de hormigón, vistos desde arriba. Se excluye `Vegetation` (podría confundirse con plantas vivas). `sin_residuo` no existe en RealWaste: sale de fotos propias. **Riesgo de atajo:** si los residuos solo se ven sobre hormigón gris y la bahía limpia solo sobre el suelo del aula, el modelo aprenderá el suelo, no el objeto. Por eso hay que fotografiar también **residuos reales en vuestra bahía**, con la cámara del robot.

**1. Instalar en la Pi (una vez, con Internet):**

```sh
python3 -m venv --system-site-packages ~/uax-venv
~/uax-venv/bin/pip install ai-edge-litert numpy Pillow
export UAX_PYTHON=~/uax-venv/bin/python
```

Los lanzadores usan `python3 -I -B`; `-I` ignora los paquetes de usuario (`~/.local`) pero respeta un venv, y `--system-site-packages` mantiene visible `robot-hat`. `scripts/capture_dataset.sh` solo usa la biblioteca estándar.

**2. Capturar fotos propias (Pi, robot detenido):**

```sh
sh scripts/capture_dataset.sh --clase sin_residuo --grupo bahia-a --n 30 --pausa 4
sh scripts/capture_dataset.sh --clase plastico --grupo botella-01 --n 20 --pausa 4
```

`--grupo` es obligatorio: identifica el objeto o la escena (`[a-z0-9-]`). Las fotos se llaman `<clase>_<grupo>_<fecha>_<n>.jpg` y el entrenamiento separa entrenamiento, validación y test **por grupo**, nunca por foto, para que un mismo objeto no aparezca en dos conjuntos. Cambiad ángulo, distancia (20–40 cm) y luz entre fotos; usad varias bahías y los mismos fondos en todas las clases. **Sin personas ni caras en el encuadre.** Se guarda en `dataset/` (ignorado por Git); copiadlo al portátil con `scp -r`.

**3. Entrenar en el portátil:**

```sh
pip install -r tools/requirements-train.txt             # TensorFlow 2.20/2.21, probado con Python 3.13 en Windows
python tools/prepare_realwaste.py --origen <RealWaste descomprimido> --destino dataset   # copia y atribución
python tools/train_mobilenet.py --dataset dataset --salida models_out --epocas 12 --epocas-afinado 5 --int8
python tools/train_mobilenet.py --dataset dataset --salida models_prueba --rapido        # solo comprobar el flujo
```

MobileNetV2 preentrenada (224×224, base congelada y después afinado desde la capa 100 con lr=1e-5). Aumento de datos suave (volteo, rotación, zoom, traslación, brillo y contraste) **sin cambios de color**, porque el color distingue materiales. Pesos por clase para el desequilibrio. Genera `model.tflite` (float32), `model_int8.tflite` (con `--int8`), `labels.txt` y `metadata.json`: clases, fotos por clase y conjunto, semilla, versión de TensorFlow, SHA-256, atribución de RealWaste y métricas del test (exactitud, matriz de confusión, precisión/recall/F1 por clase, F1 macro y recall de residuo) **evaluadas también sobre los `.tflite` exportados**. El preprocesado (RGB, 224×224, `x/127.5 - 1`) es idéntico en la Pi. RealWaste no da identificador de objeto: con él, cada foto es su propio grupo y el test puede salir optimista.

**3b. Dataset con fondos variados (contra el atajo del fondo):** los objetos de RealWaste (hormigón gris) y de [TrashNet](https://github.com/garythung/trashnet) (MIT, cartulina blanca) se recortan con `rembg` (U²-Net, MIT/Apache-2.0) y se pegan sobre 106 suelos de interior de [Poly Haven](https://polyhaven.com/license) (CC0) deformados a la perspectiva rasante del robot; los mismos suelos sin objeto forman `sin_residuo`. Se entrena **solo con composiciones** (sin las fotos originales), para que el fondo no distinga clases:

```sh
python tools/download_floor_textures.py fondos/raw                 # Poly Haven, CC0
python tools/warp_floor_textures.py fondos/raw fondos/rasante        # perspectiva rasante
python tools/prepare_trashnet.py --zip dataset-resized.zip --destino dataset_trashnet
pip install "rembg[cpu]"
python tools/paste_augment.py --dataset dataset --fondos fondos/rasante --salida paste_rw --segmentador auto --por-imagen 2 --procesos 8 --hilos-rembg 2 --cache-mascaras mascaras_rw --mosaico mosaico_rw.jpg
python tools/paste_augment.py --dataset dataset_trashnet --fondos fondos/rasante --salida paste_tn --segmentador auto --por-imagen 2 --sin-residuo 0 --procesos 8 --hilos-rembg 2 --cache-mascaras mascaras_tn
# juntar paste_rw y paste_tn en dataset_v1/<clase>/ y entrenar con train_mobilenet.py
```

Revisad siempre el mosaico (`--mosaico`) antes de entrenar. Resultados medidos en el portátil el 18-11-2026 (modelos fuera de Git), siempre con objetos que el modelo no vio al entrenar:

| Prueba | v0 (solo RealWaste) | v1 (composiciones) |
| --- | --- | --- |
| Su propio test | 84,3 % | 66,1 % |
| Mismos objetos sobre suelos nuevos | **53,6 %** (−31 puntos: había aprendido el hormigón) | 66,1 % |
| Fotos originales de RealWaste / TrashNet | 84,3 % / — | 70,1 % / 73,2 % (fondos nunca vistos) |
| ¿Puede dar `OK`? | No (sin `sin_residuo`) | Sí: `sin_residuo` 98 %; residuo frente a limpio 99,7 % |

El int8 da la misma exactitud que el float32 (≈2,7 MB). Lo flojo del v1 es el material: plástico frente a vidrio o metal, y `otros_residuos` (34–47 %). **Nada de esto está medido todavía con la cámara del robot ni con el suelo real**: el `sin_residuo` del 98 % es sobre suelos sintéticos.

**4. Copiar el modelo a la Pi:**

```sh
scp models_out/model.tflite models_out/labels.txt models_out/metadata.json <usuario>@<ip>:UAX-efecto-invernadero/models/
sha256sum models/model.tflite    # debe coincidir con metadata.json
```

Más detalle en `models/README.md`. Los modelos y datasets no se suben a Git.

**5. Medir la latencia sin Internet:** cortad solo la salida a Internet manteniendo la red local (SSH sigue funcionando), por ejemplo quitando la ruta por defecto, y reconectad después:

```sh
sudo ip route del default      # la LAN sigue; ping -c1 -W2 8.8.8.8 debe fallar
sh scripts/infer_image.sh --capturar --repeticiones 20 --calentamiento 3
sh scripts/infer_image.sh --json foto_ok.jpg foto_incidencia.jpg
```

Informa decisión, clase, confianza, mediana y p95 de latencia (preprocesado + inferencia), SHA-256 del modelo y temperatura del SoC. Para P04: un caso `sin_residuo`, un residuo y un caso incierto o de fallo; guardad la salida `--json` como evidencia. `sudo ip route del default` se deshace reiniciando la red o la Pi.

**Límites:** solo es fiable en condiciones parecidas a las del dataset; las métricas sobre RealWaste no dicen cómo funcionará con la cámara del robot. Validad con fotos propias de objetos no vistos en el entrenamiento. Si vence el timeout, el hilo de inferencia puede seguir en segundo plano hasta terminar. Una confianza alta no demuestra seguridad ni autoriza movimiento.

## Validar una foto guardada

`validate_camera_image` (en `src/robotica/camera_validation.py`) revisa un archivo ya guardado, por ejemplo el que deja `check_capture.sh`, antes de clasificarlo o de guardarlo como evidencia de una incidencia. Solo lee los bytes del archivo, con la biblioteca estándar, así que se prueba en cualquier ordenador, sin la Pi ni la cámara. Comprueba, en este orden:

1. Que el archivo existe y es un archivo normal (no una carpeta).
2. Que su tamaño está entre un mínimo y un máximo (por defecto, de 1 KB a 20 MB).
3. Que es un JPEG válido: empieza por `FF D8 FF`, termina en `FF D9`, sus segmentos están bien formados y tiene cabecera de fotograma (SOF) con ancho y alto y datos de imagen (SOS).
4. Opcionalmente, que la foto mide al menos el ancho y el alto pedidos.

Una foto inválida devuelve `ok=False` con el motivo, sin lanzar excepción; un umbral mal configurado (cero, negativo o que no sea un entero) lanza `ValueError`. No decodifica la imagen completa: un JPEG con estructura correcta pero con los datos comprimidos dañados no se detecta, y una foto válida no dice nada de su calidad.

```python
from robotica.camera_validation import validate_camera_image

resultado = validate_camera_image("capturas/prueba.jpg", min_width=640, min_height=480)
if not resultado.ok:
    print("Foto descartada:", resultado.reason)
else:
    print(f"Foto válida: {resultado.width}x{resultado.height}, {resultado.size_bytes} bytes")
```

Sus pruebas (`tests/test_camera_validation.py`) se ejecutan con el resto mediante `sh scripts/test.sh`, o solas con `PYTHONPATH=src python3 -m unittest tests.test_camera_validation -v` (en PowerShell, `$env:PYTHONPATH = "src"` y después `python -B -m unittest tests.test_camera_validation -v`). Generan JPEG sintéticos en archivos temporales y cubren: archivo válido (normal y progresivo), inexistente o carpeta, tamaño fuera de límites, contenido que no es JPEG, foto truncada, segmentos dañados, falta de SOF o SOS, dimensiones nulas o menores que el mínimo y umbrales inválidos. La prueba de archivo sin permiso de lectura se salta en Windows y como administrador.

## Preparar el informe externo

`src/robotica/external_report.py` prepara para H3 la consulta multimodal que exige el reto y comprueba la respuesta. No abre conexiones: el envío lo hace `external_client.py` (ver [enviar el informe a la API externa](#enviar-el-informe-a-la-api-externa)).

Antes de usar ese constructor desde un flujo de misión, `inspection_evidence.py` exige un `MissionStatus` en `SAFE_STOPPED`; con `ACTIVE` o `IDLE` devuelve `MISSION_NOT_LOGICALLY_STOPPED` sin preparar informe. Esta puerta es lógica: no demuestra inmovilidad, corte físico ni seguridad de la zona, y tampoco activa la red.

**`build_report_request(foto, distance=..., mission_state=..., local_decision=..., local_confidence=..., station_id=..., now=..., max_distance_age=...)`** devuelve la solicitud o el motivo por el que no debe enviarse. Exige:

1. Una foto que pase `validate_camera_image`, de 5 MB como máximo (configurable con `max_image_bytes`).
2. Una distancia `SensorObservation` del ultrasonido frontal (`ultrasonic_front`), en `cm`, válida, mayor que 0 y no más antigua que `max_distance_age`.
3. Decisión local `OK` o `INCIDENCIA`, confianza entre 0 y 1, estado de la misión e identificador de estación (por ejemplo `PL-003`).

Solo incluye esos datos y la hora: nada de credenciales, logs completos, ubicación ni datos personales. El texto pide responder solo con un JSON con `observacion`, `riesgo` y `recomendacion`, y prohíbe dar órdenes de movimiento. `log_record()` devuelve los datos para registrar la solicitud **sin la imagen**, solo con su huella SHA-256.

**`parse_report(texto)`** acepta la respuesta solo si es un objeto JSON (también dentro de un bloque ```` ```json ````) con exactamente esos tres campos de texto no vacío y un riesgo `bajo`, `medio`, `alto` o `desconocido`. Esos cuatro niveles son una **propuesta**: el reto exige el campo pero no fija sus valores. Cualquier otra respuesta devuelve `ok=False` y no se muestra como informe. El informe nunca autoriza ni ordena movimiento.

Una foto, distancia o estado local inválidos devuelven `ok=False` con el motivo; una configuración inválida (hora sin zona horaria, antigüedad o tamaño máximos no positivos) lanza `ValueError`.

```python
from datetime import timedelta
from robotica.external_report import build_report_request, parse_report

resultado = build_report_request(
    "capturas/PL-003.jpg", distance=lectura_ultrasonido, mission_state="INSPECCION",
    local_decision="INCIDENCIA", local_confidence=0.82, station_id="PL-003",
    now=ahora, max_distance_age=timedelta(seconds=2),
)
if not resultado.ok:
    print("No se envía:", resultado.reason)
```

Pruebas: `tests/test_external_report.py`, con el resto mediante `sh scripts/test.sh` o solas con `PYTHONPATH=src python3 -m unittest tests.test_external_report -v`. Usan JPEG sintéticos y horas fijas, sin red.

## Enviar el informe a la API externa

`external_client.py` envía la foto de la cámara y el texto con la distancia medida a un modelo multimodal externo y valida la respuesta con `parse_report`. Es genérico porque aún no sabemos qué API dará la universidad: `openai` (formato *chat completions*, que también aceptan muchos proveedores compatibles) o `anthropic`. Solo biblioteca estándar, HTTPS (HTTP solo para `localhost`), **timeout de 10 s**, respuesta de 1 MB como máximo y sin seguir redirecciones (la clave no se reenvía a otro servidor).

La configuración va en variables de entorno, **nunca en el repositorio**:

```sh
export UAX_API_PROVIDER=openai        # u anthropic
export UAX_API_MODEL=<modelo>         # el que indique la universidad
export UAX_API_KEY=<clave>            # no se imprime ni se registra
export UAX_API_URL=<url-base>         # opcional; por defecto la del proveedor
```

**Prueba suelta** (evidencia de H3: imagen real + distancia real, respuesta y latencia):

```sh
sh scripts/external_report.sh --foto fotos/ultima.jpg --distancia-cm 32.5 --decision INCIDENCIA --confianza 0.84
sh scripts/external_report.sh --foto fotos/ultima.jpg --distancia-cm 32.5 --timeout-s 0.01   # fuerza TIMEOUT
```

Imprime `state` (`AVAILABLE`/`UNAVAILABLE`), `reason` (`OK`, `TIMEOUT`, `HTTP_<código>`, `NETWORK_ERROR`, `INVALID_RESPONSE`), `latency_ms` y el informe. Cada llamada se añade a `datos/informes_api.jsonl` con la huella SHA-256 de la imagen, sin la imagen ni la clave. Códigos de salida: 0 informe recibido, 1 API no disponible, 2 sin configuración, 3 foto o distancia no válidas.

**En la misión:** con `--api-externa` (requiere `--modelo-dir` y la configuración anterior; si falta, la misión no arranca: `API_NOT_CONFIGURED` / `API_CONFIG_INVALID`), tras la inspección se envía **en segundo plano y en serie una solicitud por cada foto válida** del turno con el robot ya parado. El panel muestra `PENDING`, después el resultado por foto (`api_reports`) y el estado agregado (`AVAILABLE`, `PARTIAL` o `UNAVAILABLE`) con el riesgo, la observación, la recomendación y la latencia. El envío no toca motores, dirección ni paradas, y la decisión local OK/INCIDENCIA no depende de él. Registro: `--registro-api` (por defecto `datos/informes_api.jsonl`), donde cada intento guarda `mission_id`, `round`, `photo_index`, `photo_name`, `attempt`, `sent_at`, modelo, latencia y `response_text` saneado (con la clave enmascarada y acotado a 4000 caracteres), nunca la imagen ni la clave.

Se envía la foto completa del suelo de la bahía: la cámara debe apuntar al suelo y no debe haber personas en el encuadre. El registro se crea solo legible por el usuario del robot y no usa proxies del sistema.

Probado con pruebas automáticas y un servidor falso local; **sin probar aún contra la API real** (faltan credenciales).

## Validar la IA con fotos reales y registrar incidencias (H3, Amaia)

Esta sección explica, paso a paso, cómo comprobar que la IA local funciona **con la cámara del robot** y qué se hace con cada residuo detectado. El entrenamiento (sección anterior) mide el modelo con fotos de datasets. Lo que importa en la demostración es la bahía real: su suelo, su luz y la cámara a ras de suelo. Siempre con el robot **detenido** y **sin personas** en el encuadre. Nada de esto mueve el robot.

**1. Inventariar el dataset antes de entrenar (portátil).**

```bash
python tools/dataset_manifest.py --dataset dataset --salida datos/manifiesto
```

Por el nombre de cada foto, el script sabe de dónde sale:

| Prefijo del archivo | Origen | Licencia |
| --- | --- | --- |
| `realwaste_*` | RealWaste | CC BY 4.0 |
| `trashnet_*` | TrashNet | MIT |
| `*_paste<k>` | Composición: objeto recortado sobre un suelo de Poly Haven | La del objeto; el suelo es CC0 |
| `<clase>_<grupo>_<fecha>_<n>` | Foto propia del equipo | Propia |

Calcula el SHA-256 de cada foto y una **huella del dataset**: si cambia una sola foto, cambia la huella. Anota esa huella en `docs/ia.md`, junto al SHA-256 del modelo que da `metadata.json`. Si alguna foto tiene origen desconocido, el script termina con error: no se entrena con ella hasta documentar su licencia.

**2. Capturar fotos de validación en la bahía (Pi).** Van en una carpeta **distinta** de la de entrenamiento, `validacion_real/`, que Git ignora, y con objetos o escenas **que no se usaron para entrenar**. Hacen falta al menos 2 grupos por clase (un grupo es un objeto o una escena).

```bash
python -m robotica.dataset_capture --dataset validacion_real --clase sin_residuo --grupo suelo-bahia-1 --n 5
python -m robotica.dataset_capture --dataset validacion_real --clase plastico --grupo botella-3 --n 5
```

**3. Evaluar el modelo con esas fotos (Pi, sin Internet).**

```bash
sh scripts/evaluate_real_photos.sh --fotos validacion_real --modelo models
```

Clasifica cada foto una vez, más una de calentamiento que no cuenta, y escribe en `datos/evaluacion_real/`:
- `resumen.md`: tablas listas para pegar en `docs/ia.md`;
- `fotos.csv`: una fila por foto;
- `evaluacion.json`: todo lo anterior junto.

Cómo leer el resumen:
- **Falsos OK:** había un residuo y el robot diría `OK`. Es **el error que hay que llevar a cero**, porque el residuo se quedaría en el suelo sin que nadie lo sepa.
- **Falsas incidencias:** la bahía estaba limpia y el robot avisa. Molesta, pero es seguro: alguien va a mirar y no encuentra nada.
- **Barrido de umbral:** recalcula la decisión con umbrales de 0,5 a 0,9 sobre las mismas puntuaciones, sin volver a ejecutar el modelo. Se elige el umbral más bajo que deje los falsos OK en cero.
- **Evidencia insuficiente:** si una clase tiene menos de 2 grupos, su resultado no es fiable. Hay que capturar más objetos distintos.

**4. Registrar las incidencias para que alguien las retire.** `src/robotica/incident_log.py` guarda cada `INCIDENCIA` en `datos/incidencias.jsonl`, con estos datos:
- fecha;
- bahía;
- clase y confianza;
- motivo;
- ruta de la foto y su SHA-256.

Una decisión `OK` no se registra. Si falta la foto, la incidencia se registra igual y se indica el motivo.

El archivo solo crece: cada cambio es una línea nueva y nunca se reescribe. Un corte de corriente como mucho estropea la última línea, que se ignora al leer. La persona que revisa la zona usa:

```bash
python -m robotica.incident_log listar             # pendientes
python -m robotica.incident_log listar --todas
python -m robotica.incident_log retirar INC-20261126T180000Z-a1b2c3 --nota "botella al contenedor"
python -m robotica.incident_log descartar INC-...  # falso aviso
```

La nota es texto corto y **sin datos personales**. **Pendiente:** conectar el registro a `mission_runner.py`, después de `_apply_inference`, con `IncidentLog().record_inference(resultado, station_id=..., now=..., photo=foto)`. Se acordará con Lorenzo, porque la misión es suya.

**5. Informe externo con la clase de residuo.** `build_report_request(..., local_category=resultado.category)` envía a la API la clase del modelo local y le pide que diga si la foto la confirma o la contradice. Una decisión `OK` solo admite `sin_residuo` o ninguna clase. El texto sigue prohibiendo órdenes de movimiento o de recogida y pide no identificar personas.

Pruebas: `tests/test_real_photo_eval.py`, `tests/test_dataset_manifest.py`, `tests/test_incident_log.py` y `tests/test_external_report.py`. Usan JPEG sintéticos y un clasificador falso, sin TFLite, sin cámara y sin red.

## Normas para los cambios

1. Solo código del robot, scripts de operación, pruebas y ejemplos de configuración. Nada de fotos, vídeos, imágenes de la microSD ni datos voluminosos.
2. No subir contraseñas, claves SSH, tokens, archivos `.env`, números de serie, usuarios, nombres de equipo ni datos de red, ni entornos virtuales (`venv/`).
3. Una rama por tarea y pull request hacia `main`, revisado por otro integrante, con las pruebas en verde. Prefijos de commit: `feat:`, `fix:`, `docs:`, `test:`, `chore:`. No actualizar la Raspberry con cambios sin revisar.
4. Registrar los resultados reales y sus límites en el repositorio de clase. Las pruebas sin hardware no acreditan frenado ni inmovilidad.
