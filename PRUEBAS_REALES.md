# Pruebas en la Raspberry y el PiCar-X

Este documento prepara los próximos ensayos y no registra resultados que no se hayan observado. Las sesiones de lectura, cámara y actuación limitada ya observadas se resumen aquí y se registran con su evidencia evaluable en el repositorio de clase (`docs/pruebas.md` y la bitácora), sin credenciales ni datos privados.

**Las actuaciones limitadas del 17 de noviembre no constituyen un procedimiento de seguridad aprobado para una misión.** Hubo giro en banco elevado y un pulso breve en suelo, documentados en `docs/pruebas.md`; no se validaron corte bajo carga, rearme, watchdog, inmovilidad ni frenado. D5 queda cerrado para el alcance de H2 por el inventario y P01; ninguna sesión previa autoriza por sí sola una actuación posterior de H3/D6.

## Estado de partida conocido

- La Pi comunicó Raspberry Pi 5 Rev 1.1, revisión `d04171`, `total_mem=8192`; en la foto de la placa se lee «Robot Hat V4». El SKU, la alimentación y las conexiones están sin contrastar.
- El 17 de noviembre se observaron los dos motores traseros por separado y juntos en banco elevado; en suelo, `m1=-30`, `m2=30` produjo avance durante un pulso de 0,3 s. La evidencia audiovisual y las condiciones conocidas están en `docs/pruebas.md`; no se midió distancia de frenado, deriva ni tiempo de inmovilidad.
- Tras `sudo shutdown -h now` la HAT siguió con una luz verde con la batería conectada. Apagar la Pi no corta la batería: lo más probable es que la HAT siga con energía. No se deduce daño. Estado actual del interruptor y de la batería: desconocido.
- No se han validado corte físico independiente de Python, caducidad, rearme, inmovilidad ni frenado.

## Decisiones previas a cualquier futura sesión con la HAT conectada

Todas están **PENDIENTES** para cualquier futura sesión con la HAT conectada y con posibilidad de energizar la actuación, incluso si su finalidad es solo leer sensores. Cada una se registra por escrito (responsable, fecha y decisión) antes de esa sesión; no reinterpreta ni invalida las observaciones de solo lectura ya registradas.

1. **Estado de partida fotografiado, sin manipular:** interruptor, LED, batería y cualquier cable USB-C. Si hay calor, olor o deformación, no tocar y avisar al docente.
2. **Batería:** decidir con el docente y el manual de la revisión real de la HAT si se apaga el interruptor o se desconecta la batería, y cómo.
3. **Una sola vía de alimentación, decidida por escrito.** Opciones:
   - (a) USB-C oficial a la Pi con la HAT desmontada y la batería desconectada de ella. Es la coherente con D2 y la propuesta para el diagnóstico. Desconectar solo la batería no demuestra que la HAT esté sin energía: puede recibir alimentación por otras conexiones.
   - (b) USB-C a la Pi con la HAT puesta: solo con la batería desconectada y según el manual de la revisión real; nunca dos fuentes a la vez.
   - (c) Batería a través de la HAT: energiza la parte que mueve el robot. No para el diagnóstico.
4. **Arranques automáticos:** no se puede demostrar con unas pocas consultas que la Pi no ejecute ningún programa al arrancar; pueden existir servicios, tareas o configuraciones de otros usuarios y ámbitos. Por eso la protección real es que, mientras no se sepa, la Pi arranque con la parte que mueve el robot **sin energía** (vía a). Con la Pi encendida así, hacer una **inspección inicial** y registrar su salida, sin tomarla como garantía:
   - servicios del sistema y del usuario: `systemctl list-unit-files --state=enabled` y `systemctl --user list-unit-files --state=enabled`;
   - tareas programadas: `crontab -l`, `sudo -n crontab -l` (sin pedir contraseña) y `ls /etc/cron.d /etc/cron.*`;
   - inicio del escritorio y de la sesión: `ls /etc/xdg/autostart ~/.config/autostart`, `cat /etc/rc.local` si existe;
   - software del fabricante instalado: `pip list 2>/dev/null | grep -i -E "robot|picar|vilib"` y `ls /opt ~`.

   Como alternativa reproducible, `sh scripts/audit_startup.sh` reúne una **parte** cerrada de estas consultas de solo lectura y nunca solicita una contraseña: cualquier consulta sin permiso queda como `UNAVAILABLE`. No sustituye los elementos manuales que no cubre, como `rc.local`, el inventario de paquetes y las rutas locales. Su salida puede contener nombres locales, así que se conserva fuera del repositorio; tampoco demuestra que no exista otra vía de arranque ni autoriza la sesión.

   Leer la microSD en otro ordenador sin arrancarla permite revisar lo mismo sin encender nada. Antes de alimentar la HAT, el equipo decide si la inspección es suficiente o si hace falta una imagen limpia de la microSD.
5. **Si la HAT queda conectada:** ruedas elevadas, dirección y soporte de cámara libres, manos fuera, superficie no combustible y una persona junto a la desconexión accesible. Elevar las ruedas no impide que se muevan los servos.
6. **Registro:** responsable, fecha, versión del código (`git rev-parse --short HEAD`), `git status --short` y el diff si hay cambios locales. Cualquier movimiento durante el arranque detiene la prueba.

Estas decisiones son el mínimo para una **futura** sesión con posibilidad de actuación. No reescriben ni convierten en seguras las observaciones limitadas ya registradas.

## Diagnóstico de solo lectura

Cuando las decisiones anteriores estén registradas, desde la raíz del repositorio:

```sh
sh scripts/test.sh
sh scripts/preflight.sh; echo "código de salida: $?"
```

Contrastar a mano, también en solo lectura: `vcgencmd measure_temp`, `vcgencmd get_throttled`, `grep MemTotal /proc/meminfo` y `tr -d '\0' < /proc/device-tree/model`. Con la placa comunicada se esperan unos 8 GB (`MemTotal` cercano a 8 000 000 kB). Indicar si el usuario pertenece al grupo `video`, sin publicar su nombre.

Cómo leer la salida:

- `DESCONOCIDO (motivo)`: el dato no se pudo leer; el motivo indica si falta el programa, el permiso o hubo un error. Requiere investigar.
- Temperatura: lectura puntual del procesador en ese instante. No es la máxima, ni la de batería, HAT o motores, ni valida la refrigeración bajo carga.
- `throttled`: `0x0` indica que el firmware de la Pi no detectó, desde el último arranque, falta de tensión en su alimentación ni limitación de frecuencia o por temperatura del procesador. No mide la batería, la HAT ni la alimentación de motores y servos, y puede no captar caídas muy breves.
- Fecha: el reloj de la Pi puede no estar sincronizado (en la última sesión, NTP indicaba `no`).

### SDK observado en la Pi

La sesión del 17 de noviembre verificó `robot-hat 2.5.8` y firmware de HAT `2.1.1` con `robot_hat info` y `robot_hat doctor`. La instalación que produjo ese entorno se ejecutó con el instalador oficial de SunFounder sobre la rama `2.5.x` de `https://github.com/sunfounder/robot-hat.git` y reinicio de la Pi; se debe repetir únicamente siguiendo el manual del fabricante y registrando versión, fecha y salida. No se añade el paquete a las dependencias del proyecto porque es específico de la Pi y de la HAT.

En esa versión, `from robot_hat import Motors; Motors()` falló antes de actuar con `NameError: User`. La API directa `Motor(PWM(...), Pin(...))` sí se usó en los pulsos limitados de P01 y terminó con `speed(0)`. Esta observación no prueba compatibilidad general del SDK ni sustituye el corte físico D5.

## Plan de sensores

Ya se observaron enumeración/captura de cámara, lecturas manuales de sensores y actuación limitada de banco y suelo; sus resultados y límites están en el [repositorio de clase](https://github.com/EuropeanValley/robotic-and-automation-proyecto-final-group-3/blob/main/docs/pruebas.md#plan-y-resultados-de-pruebas). Quedan pendientes los ensayos repetibles de banco, frenado y seguridad física. El preflight comprueba la Raspberry, no el funcionamiento de sensores ni actuadores. Ninguna lectura por sí sola autoriza movimiento.

| Elemento | Prueba real prevista | Pendiente |
| --- | --- | --- |
| Cámara | Enumerar con `sh scripts/check_camera.sh` en la Pi, tras aprobar las condiciones de D4, con la HAT desmontada y la cámara fijada. La consulta usa el subsistema de cámara, pero no guarda imágenes. Después, crear localmente la carpeta ignorada con `mkdir -p capturas` y ejecutar `sh scripts/check_capture.sh capturas/prueba.jpg`; la foto no se sobrescribe ni se añade al repositorio por accidente. | Ambos scripts se observaron en la Pi el 10 de noviembre: cámara `ov5647` enumerada y JPEG 2592×1944 revisado manualmente. No constan las condiciones de D4 ni la versión del código de esa sesión, así que no cierran D4. Eso no comprueba calidad, enfoque, iluminación ni seguridad; la evidencia y límites están en el [repositorio de clase](https://github.com/EuropeanValley/robotic-and-automation-proyecto-final-group-3/blob/main/docs/pruebas.md#plan-y-resultados-de-pruebas). |
| Ultrasonidos | Identificar modelo, conexiones y software; comparar lecturas con distancias medidas, distintas superficies y ángulos, y registrar pérdidas y puntos ciegos. | Ya hubo lecturas manuales reales mediante el backend, incluido un eco no positivo y una serie a ~40 cm; falta procedimiento de banco. La sonda `read_sensors.sh` sigue sin probar en la Pi. La lectura emite pulsos; valores no positivos o ausentes son inválidos, pero un valor positivo solo es numérico hasta contrastarlo con el rango y la referencia física. No fijar distancias de parada sin medir frenado y cobertura. |
| Escala de grises | Identificar canales y registrar lecturas de línea y fondo en las condiciones reales de altura e iluminación. | Ya hubo lecturas manuales de A0–A2 mediante el backend; falta procedimiento de banco. La sonda `read_sensors.sh` sigue sin probar en la Pi. Determinar umbrales a partir de los datos; si los valores se solapan, no dar por válido el seguimiento. |
| Temperatura, humedad y luz ambiental | Seleccionar, adquirir e identificar sensores adecuados antes de programar sus lecturas. | No consta que el kit fotografiado los incluya. La temperatura del procesador no es ambiental y el sensor de línea no es un luxómetro. |

Antes de leer sensores por la HAT hay que verificar la alimentación y el aislamiento físico de motores **y** servos, las conexiones y los efectos de la versión instalada del SDK. No instanciar `Picarx()` ni ejecutar ejemplos de calibración que puedan mover el coche. Consultar la [documentación de cámara de Raspberry Pi](https://www.raspberrypi.com/documentation/accessories/camera-software.html) y la [calibración de SunFounder](https://docs.sunfounder.com/projects/picar-x-v20/en/latest/python/python_calibrate.html), y registrar montaje, fecha, responsable, versión, mediciones y anomalías en el repositorio de clase.

### Borrador para sensores de la HAT: todavía no autorizado

1. Con el equipo y docente, identificar cableado, revisión y versión instalada del SDK. Antes de alimentar, definir y verificar cómo aislar motores **y** servos. Desenchufar sus conectores es una opción a estudiar sin alimentación, no una comprobación suficiente por sí sola.
2. Ultrasonido: usar una cinta métrica y un blanco firme; acordar y registrar distancias dentro del rango del sensor, incluir varias posiciones, superficies y ángulos. Repetir al menos diez lecturas por punto y anotar todas, media, mínimo, máximo y número de inválidas o sin respuesta. Comparar con la referencia, sin deducir distancia segura de frenado.
3. Escala de grises: mantener el sensor a la altura de trabajo y registrar iluminación y superficie. Repetir al menos diez lecturas por canal sobre línea, fondo y una transición. Anotar valores, mínimos, máximos e inválidos; si los valores se solapan, no decidir un umbral sin investigar.
4. Registrar fecha, responsable, condiciones, versiones y evidencias. Cualquier movimiento imprevisto, fallo de alimentación o lectura desconocida obliga a interrumpir la prueba y aplicar el procedimiento físico acordado. Las lecturas repetidas se obtienen con `sh scripts/read_sensors.sh ... --cableado-verificado --muestras 10 --json` ([leer los sensores](README.md#leer-los-sensores)); la sonda está sin probar en la Pi.

La foto del kit muestra cables diferentes para Pi 4 y Pi 5: hay que identificar cuál está instalado y su orientación con todo sin alimentación, sin suponer que el cable esté mal. El sensor se enumeró por software como `ov5647`; el módulo físico, su revisión y el cable siguen sin identificar.

Si la cámara no se detecta, antes de cambiar configuración revisar cable, conector y orientación con la alimentación desconectada. La enumeración y captura devuelven código 1 ante error o resultado desconocido; el preflight informativo tiene otro criterio de salida. No publicar fotos sensibles ni imágenes de prueba en el repositorio del robot.

### Vigilancia de temperatura del procesador

`sh scripts/watch_temperature.sh --limite NUMERO` consulta repetidamente la temperatura del SoC y los avisos del firmware. Antes de ejecutar se acuerda y registra un límite provisional menor de 80 °C; no existe un valor validado para todo el coche. `--intervalo` y `--duracion` permiten acotar la vigilancia. Sale con error si falta una lectura, se alcanza el límite o aparece un indicador activo, y muestra también avisos históricos. Código 0 significa únicamente que terminó la vigilancia sin detectar esas alarmas.

La vigilancia solo funciona mientras se ejecuta: **no para otros procesos ni corta la alimentación**, y no mide batería, HAT ni motores. El intervalo es orientativo: las consultas consecutivas también consumen tiempo. La persona responsable debe observarla e interrumpir el ensayo y aplicar el procedimiento físico aprobado si aparece una alarma o desaparece la vigilancia. El SoC incorpora sus propios mecanismos de reducción de frecuencia; eso no valida la refrigeración del conjunto. Fuente: [Raspberry Pi: control térmico](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#frequency-management-and-thermal-control).

## Ensayos físicos posteriores (H3/D6)

Son objetivos para definir con el docente y el equipo, no instrucciones para ejecutar una prueba energizada.

| Objetivo | Procedimiento aprobado | Mecanismo físico | Resultado |
| --- | --- | --- | --- |
| Inventario: cámara y cable, batería, cargador, fuente de la Pi, refrigeración, SKU de la HAT | Inventario y fotografías reales registrados en el repositorio de clase | No aplica | H2: registrado; el mapa eléctrico detallado se amplía en H3/D6 |
| Alimentación y conexiones comprobadas antes de energizar | En P01 se usó batería/HAT como única vía y supervisión presencial; la fuente USB-C de 27 W está identificada | Compatibilidad de carga y mapa eléctrico completo no se infieren | H2: registrado; caracterización avanzada en H3/D6 |
| Comportamiento de la HAT al recibir energía, al reiniciarse y si Python muere; creación de `Picarx()` | Ninguno | Ninguno | PENDIENTE |
| Batería y cargador: identificación y procedimiento de carga | Etiqueta de batería Li-ion 7,4 V 2000 mAh y fuente Pi 27 W fotografiadas | Procedimiento de carga compatible no se deduce de las fotos | H2: identificación registrada; carga compatible se definirá para H3/D6 |
| Leer un sensor con referencias conocidas y controlar un actuador limitado en banco (H2) | Lecturas reales A0–A2 y ultrasonido; giro limitado de cada motor trasero y de ambos con ruedas elevadas el 2026-11-17 | Parada lógica `speed(0)` en `finally`; no es un corte físico | H2: registrado en `docs/pruebas.md`; repetición controlada y frenado pasan a H3/D6 |
| Parada local física independiente de Python, red y web, con su rearme | Interruptor físico accesible de la HAT durante P01, con supervisión presencial | No se midieron corte bajo carga ni rearme | H2: mecanismo local documentado; validación ampliada pasa a H3/D6 |
| Caducidad independiente: proceso detenido o congelado, renovación bloqueada y renovación mantenida con el control congelado | Ninguno | No existe | PENDIENTE |
| Tres pruebas de arranque, lectura y acción registradas, incluidos fallos (H2) | Hay diagnóstico/lectura, banco y pulso en suelo registrados; el fallo conocido de `Motors()` y su alternativa directa también están anotados | El procedimiento H2 empleó supervisión presencial y el interruptor accesible de la HAT | H2: registrado; corte/rearme y trazas comparables pasan a H3/D6 |
| Lecturas ausentes, antiguas o inválidas; pérdida de enlace hasta estado seguro en ≤2 s; cámara caída, disco lleno o lento | Ninguno | Ninguno | PENDIENTE |
| Regla térmica y de alimentación durante una carga real | Ninguno | Ninguno | PENDIENTE |
| Zona y pista: frenado, cobertura, puntos ciegos y plano medido de distancias a personas, agua y bordes; acceso para retirar el bloque | Ninguno | Ninguno | PENDIENTE |
| Cámara, IA local sin Internet, web y API externa (H3) | Ninguno | No aplica | PENDIENTE |

Para cada prueba hay que definir antes el mecanismo, los instrumentos, los límites medidos, los responsables, las condiciones de seguridad y cómo se registran éxitos y fallos.
