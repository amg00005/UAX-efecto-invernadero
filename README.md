# Software del robot de invernadero

Repositorio de código del PiCar-X: [UAX-efecto-invernadero](https://github.com/amg00005/UAX-efecto-invernadero). Contiene solo el software que se ejecutará en la Raspberry Pi, sus pruebas y los scripts de operación.

La documentación, la arquitectura, el inventario y las evidencias evaluables están en el [repositorio de clase](https://github.com/EuropeanValley/robotic-and-automation-proyecto-final-group-3). Allí se incorpora el código una vez revisado y probado. Este repositorio no publica nada en el de clase automáticamente.

## Alcance y límites

El objetivo a largo plazo es un robot de inspección de invernadero: recorre una ruta conocida, se detiene en cada planta, toma fotografías y lecturas, y una aplicación local explica sus conclusiones citando la evidencia y absteniéndose cuando falta. El reto académico y sus requisitos están en el repositorio de clase.

Fuera de alcance, salvo decisión registrada del equipo:

- ningún movimiento sin supervisión humana ni navegación libre;
- la aplicación, la web y la IA (local o externa) **nunca** envían órdenes a los motores;
- sin garantía de detección de obstáculos o plagas, y sin riego ni contacto con las plantas;
- una medida de zona no se presenta como medida de una maceta.

## Seguridad

El avance físico sigue las puertas D0–D6 documentadas en la [arquitectura del repositorio de clase](https://github.com/EuropeanValley/robotic-and-automation-proyecto-final-group-3/blob/main/docs/arquitectura.md#puertas-de-seguridad-y-calendario-de-hitos). No se abre una puerta sin la evidencia de la anterior. En resumen: D0–D1 misión, inventario, alimentación y corte; D2 arranque de la Pi sin HAT; D3 software sin hardware; D4 cámara con tracción inhibida; D5 banco con ruedas elevadas; D6 rondas lentas y supervisadas.

- Una orden de software no garantiza una parada física. El corte independiente de Python todavía no existe ni está validado.
- No energizar ni mover actuadores hasta cumplir las condiciones de la puerta correspondiente con un procedimiento aprobado.
- No ejecutar `Picarx()`, scripts del fabricante ni el centrado de servos (`ZERO`).
- Apagar la Raspberry (`shutdown`) no corta la batería de la HAT.

## Qué hay actualmente

- `src/robotica/safety.py`: regla lógica sin hardware. Un resultado `True` solo significa que **esta regla no bloquea** la orden; no acredita autorización humana ni condiciones físicas, no lee sensores, no detiene una orden en curso ni corta alimentación. Cualquier excepción debe tratarse como bloqueo.
- `src/robotica/contracts.py`: contrato puro para las simulaciones de H2: observaciones con calidad, unidad y hora, y solicitudes lógicas de ronda. No importa SDK/GPIO ni implementa una parada física, actuadores o comunicación con la HAT.
- `src/robotica/simulated_sensors.py`, `src/robotica/simulated_controller.py` y `src/robotica/simulation_flow.py`: base determinista de H2 para ensayar lecturas de ultrasonido y tres canales de grises, caducidad, inhibición y STOP lógico. Solo modelan datos y estados: no leen sensores ni actúan motores. `tests/test_h2_simulation.py` prueba que la cadena no llama al controlador ante lecturas inválidas, antiguas o con secuencia repetida.
- `src/robotica/diagnostics.py` y `scripts/preflight.sh`: consulta de solo lectura del sistema de la Pi (modelo, memoria, hora, temperatura del SoC e indicadores `throttled`). No usa SDK, red, GPIO ni actuadores. Se ejecutó en la sesión del 10 de noviembre: Pi 5 Rev 1.1, 8 GB, 42,2 °C y `throttled=0x0`; el reloj de la Pi no estaba sincronizado.
- `src/robotica/camera_check.py` y `scripts/check_camera.sh`: enumeración de cámaras sin guardar imágenes. Se identificó una `ov5647`; no acredita por sí sola la captura ni la seguridad del robot.
- `src/robotica/camera_capture.py` y `scripts/check_capture.sh`: captura manual de un JPEG en una ruta nueva y conserva el archivo solo si supera la validación estructural local. Se capturó una imagen `2592×1944` el 10 de noviembre, pero no consta si esa sesión ya usaba la validación, añadida ese día en `2001e56`; la captura acredita la cadena técnica, no enfoque, iluminación, contenido ni seguridad.
- `src/robotica/camera_validation.py`: comprueba una foto **ya guardada**: que el archivo existe, que su tamaño está entre un mínimo y un máximo y que es un JPEG válido. No abre la cámara, no usa el SDK y no evalúa enfoque, iluminación ni contenido. Detalle en [validar una foto guardada](#validar-una-foto-guardada). Responsable: Amaia.
- `src/robotica/external_report.py`: prepara la consulta del informe externo (foto validada + texto con la distancia del ultrasonido y el estado local) y valida la respuesta (`observacion`, `riesgo`, `recomendacion`). **No envía nada**, no abre conexiones ni lee claves: el cliente HTTPS sigue pendiente de la decisión de privacidad. Detalle en [preparar el informe externo](#preparar-el-informe-externo). Responsable: Amaia.
- `src/robotica/mission_state.py`: base pura de H3 para el estado lógico de una misión supervisada. Acepta intenciones caducables `INICIO`/`PARADA`; consume identificadores de inicio para evitar reenvíos, prioriza una `PARADA` y pasa a `SAFE_STOPPED` al perder el enlace local, sin reanudar al reconectar. No abre red, no lee sensores ni ordena motores: ese estado no acredita inmovilidad, corte físico, autenticación ni autorización humana.
- `src/robotica/telemetry.py`: contrato puro para la futura vista del panel local. Conserva estado, enlace, decisión local, estado de API y hora de la distancia; distingue distancia `FRESH`, `STALE`, `INVALID` y `UNKNOWN`, sin mostrar como actual un valor no positivo, futuro o antiguo. La API externa nunca sustituye la decisión local y el módulo no publica datos ni emite órdenes.
- `src/robotica/hardware_sensors.py`: puente de **solo lectura** que recibe un backend inyectado explícitamente. No importa SDK/GPIO ni crea `Picarx()`, PWM, servos o motores. Un canal debe declararse y verificarse físicamente antes de leerse; si falta esa evidencia, el SDK o la lectura fallan, responde `UNKNOWN` o `INVALID`, nunca una medición permisiva.
- `src/robotica/robot_hat_backend.py`: integración opt-in de Robot HAT V4 para ADC y ultrasonido, usando las APIs oficiales directas y nunca `Picarx()`. El SDK se importa y los objetos físicos se crean solo al pedir una lectura de un `SensorBinding` verificado; hasta entonces no carga `robot_hat`. No asigna A0/A1/A2 a izquierda/centro/derecha, no configura PWM y no habilita movimiento. Además de las pruebas con SDK falso, el backend se usó para lecturas reales de ADC y ultrasonido con `robot-hat 2.5.8`, registradas en el [repositorio de clase](https://github.com/EuropeanValley/robotic-and-automation-proyecto-final-group-3/blob/main/docs/pruebas.md#seguimiento-de-sensores--2026-11-12). No acredita por sí solo cableado, calibración ni actuación.
- `src/robotica/sensor_probe.py` y `scripts/read_sensors.sh`: sonda de **solo lectura** del ultrasonido y los canales ADC de grises, construida sobre los dos módulos anteriores. Cada canal se declara a mano y no se accede a la HAT sin `--cableado-verificado`. Cada lectura sale `VALID`, `INVALID` o `UNKNOWN` con su motivo, en texto o JSON. Nunca crea `Picarx()`, PWM, servos ni motores. Probada con un SDK falso; pendiente de probar en la Pi. Detalle en [leer los sensores](#leer-los-sensores).
- `src/robotica/thermal_watch.py` y `scripts/watch_temperature.sh`: supervisión temporal del SoC y avisos del firmware; no corta alimentación ni detiene otros programas. Ejecutada durante 30 s en la Pi el 17 nov, con SoC entre 41,1 y 42,2 °C y `throttled=0x0`.
- `src/robotica/terminal_drive.py`, `src/robotica/terminal_drive_cli.py` y `scripts/terminal_drive.sh`: demostración del vídeo de H2 en una sola terminal (lectura del ultrasonido, avance de hasta 15 s parado con Ctrl+C y recorrido temporizado). Siempre ordena velocidad cero al terminar cada fase; es una parada lógica, no un corte físico. Se ejecutó en el robot el 17 de noviembre: las lecturas, `OPERATOR_STOP` por Ctrl+C y parada por obstáculo quedaron registradas como P02c en el repositorio de clase. Detalle en [vídeo H2](#vídeo-h2-lectura-avance-parado-con-ctrlc-y-recorrido-una-sola-terminal).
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

## Validar una foto guardada

`validate_camera_image` (en `src/robotica/camera_validation.py`) revisa un archivo ya guardado, por ejemplo el que deja `check_capture.sh`, antes de usarlo en el expediente de una planta. Solo lee los bytes del archivo, con la biblioteca estándar, así que se prueba en cualquier ordenador, sin la Pi ni la cámara. Comprueba, en este orden:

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

`src/robotica/external_report.py` prepara para H3 la consulta multimodal que exige el reto y comprueba la respuesta. **No envía nada:** no abre conexiones, no elige proveedor y no lee credenciales. Según la arquitectura, el cliente que haga la llamada HTTPS sigue desactivado hasta que el equipo apruebe la salida de datos y haya credenciales del docente.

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

## Normas para los cambios

1. Solo código del robot, scripts de operación, pruebas y ejemplos de configuración. Nada de fotos, vídeos, imágenes de la microSD ni datos voluminosos.
2. No subir contraseñas, claves SSH, tokens, archivos `.env`, números de serie, usuarios, nombres de equipo ni datos de red, ni entornos virtuales (`venv/`).
3. Una rama por tarea y pull request hacia `main`, revisado por otro integrante, con las pruebas en verde. Prefijos de commit: `feat:`, `fix:`, `docs:`, `test:`, `chore:`. No actualizar la Raspberry con cambios sin revisar.
4. Registrar los resultados reales y sus límites en el repositorio de clase. Las pruebas sin hardware no acreditan frenado ni inmovilidad.
