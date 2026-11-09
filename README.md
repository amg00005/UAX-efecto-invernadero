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
- `src/robotica/diagnostics.py` y `scripts/preflight.sh`: consulta de solo lectura del sistema de la Pi (modelo, memoria, hora, temperatura del SoC e indicadores `throttled`). No usa SDK, red, GPIO ni actuadores. **Aún no se ha ejecutado en la placa.**
- `src/robotica/camera_check.py` y `scripts/check_camera.sh`: enumeración de cámaras sin guardar imágenes. Es una consulta real a la pila de cámara, pendiente de probar en la Pi y sujeta a las condiciones de D4. No comprueba la captura ni la seguridad del robot.
- `src/robotica/camera_capture.py` y `scripts/check_capture.sh`: captura manual de un JPEG en una ruta nueva. Pendiente de probar en la Pi con las condiciones de D4; no verifica la calidad de imagen ni la seguridad.
- `src/robotica/thermal_watch.py` y `scripts/watch_temperature.sh`: supervisión temporal del SoC y avisos del firmware; no corta alimentación ni detiene otros programas. Pendiente de probar en la Pi.
- `tests/`: pruebas automáticas con entradas controladas. Comprueban el software, no el robot.
- `scripts/test.sh`: ejecuta solo las pruebas automáticas en Linux o en la Pi. El diagnóstico `preflight.sh` se ejecuta por separado.
- `PRUEBAS_REALES.md`: decisiones pendientes antes de encender y objetivos de las pruebas en la Raspberry. Los resultados se registran en el repositorio de clase.
- `app.py`: muestra información del entorno Python; no controla el robot.
- `pyproject.toml` y `.github/workflows/tests.yml`: Python 3.11 o superior, solo biblioteca estándar; la CI prueba 3.11 y 3.13 sin hardware.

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

Solo se ejecuta en la Pi después de registrar las [decisiones previas al encendido](PRUEBAS_REALES.md#decisiones-previas-al-próximo-encendido): que el programa solo lea no hace segura la alimentación. Cada dato que no se puede leer aparece como `DESCONOCIDO` con su motivo. La salida no comprueba batería, HAT, parada física ni inmovilidad y no autoriza movimiento.

La comprobación de cámara se ejecuta con `sh scripts/check_camera.sh` una vez aprobadas las condiciones descritas en el [plan de sensores](PRUEBAS_REALES.md#plan-de-sensores). Las lecturas de ultrasonido y escala de grises aún no están implementadas; las pruebas ambientales requieren sensores adicionales.

Tras enumerar la cámara, crear localmente la carpeta ignorada `capturas/` con `mkdir -p capturas` y ejecutar `sh scripts/check_capture.sh capturas/prueba.jpg`. Así la foto de prueba no se añade al repositorio por accidente; hay que revisarla a mano. Para vigilar el procesador durante una prueba supervisada, `sh scripts/watch_temperature.sh --limite NUMERO` exige el límite en grados previamente acordado. Son herramientas independientes: el monitor no interrumpe la captura ni otros procesos. Sus condiciones y límites están en [pruebas reales](PRUEBAS_REALES.md).

## Normas para los cambios

1. Solo código del robot, scripts de operación, pruebas y ejemplos de configuración. Nada de fotos, vídeos, imágenes de la microSD ni datos voluminosos.
2. No subir contraseñas, claves SSH, tokens, archivos `.env`, números de serie, usuarios, nombres de equipo ni datos de red, ni entornos virtuales (`venv/`).
3. Una rama por tarea y pull request hacia `main`, revisado por otro integrante, con las pruebas en verde. Prefijos de commit: `feat:`, `fix:`, `docs:`, `test:`, `chore:`. No actualizar la Raspberry con cambios sin revisar.
4. Registrar los resultados reales y sus límites en el repositorio de clase. Las pruebas sin hardware no acreditan frenado ni inmovilidad.
