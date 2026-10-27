# Inventario provisional a partir de seis fotografías

**Fecha: 22 de octubre de 2026. Estado: solo observación y contraste documental; sin encender ni montar.** Los envases acreditan modelos anunciados, no verifican el contenido ni la revisión de cada PCB. Los números de serie no se registran aquí.

| Elemento | Observado en fotografía | Confirmación pendiente |
|---|---|---|
| Coche | Caja SunFounder **PiCar-X** y hoja de montaje con ruedas, chasis, Robot HAT, dos motores, servos, ultrasonidos, módulo de línea/grises, cámara, cables y tornillos dibujados | Abrir e inventariar cada pieza; fotografiar serigrafía de versión del **Robot HAT** y conectores; distinguir V4 de V5 |
| SBC | Caja de **Raspberry Pi 5, 16 GB RAM**; reverso anuncia USB-C, dos conectores de cámara/pantalla, GPIO | Comprobar placa/revisión real, RAM y estado físico |
| Arranque | microSD **Kingston Canvas Select Plus, 64 GB**, envase A1/U1/100 MB/s anunciado | Saber si ya contiene datos/OS; evaluar capacidad para vídeo, desgaste y segunda tarjeta de recuperación |
| Cargador | Adaptador de pared con cable USB-C | Etiqueta de salida eléctrica (voltaje/corriente/perfiles) y si es fuente para la Pi o entrada de carga del HAT; no se lee en imagen |
| Batería del vehículo | Se dibuja una batería en la hoja; no se ve claramente una batería física en estas fotos | Identificar pack, química, conector, capacidad, estado y versión del circuito de carga antes de conectarla |
| Cámara/cable | Cámara y cables aparecen dibujados; la foto de caja muestra una cámara orientable de dos ejes | Confirmar modelo real y cable compatible con el conector mini de 22 pines del Pi 5 |
| Refrigeración y protección | No se identifica disipador, ventilador ni paro de emergencia físico en las fotos | Inventariar si existen fuera de plano, holguras de montaje y cómo interrumpir potencia del motor |

## Puntos técnicos que afectan a la arquitectura

1. **Potencia, prioridad alta.** El manual actual del PiCar-X remite al Robot HAT V4. La ficha de V4 indica salida 5 V/3 A, mientras que la de V5 indica 5 V/5 A. Raspberry Pi recomienda una fuente de 5 A para Pi 5; una fuente de 3 A limita el presupuesto USB a 600 mA. Esto **no prueba incompatibilidad absoluta** ni que la placa del kit sea V4, pero sí impide presupuestar cámara, CPU, motores y periféricos sobre una supuesta salida de 5 A. Identificar la serigrafía y medir después en condiciones controladas. No asumir que alimentar el HAT por USB-C equivale a alimentar directamente la Pi por su USB-C. Fuentes: https://docs.sunfounder.com/projects/robot-hat-v4/en/latest/robot_hat_v4/features.html ; https://docs.sunfounder.com/projects/robot-hat-v4/en/latest/robot_hat_v5/features.html ; https://www.raspberrypi.com/documentation/computers/raspberry-pi.html
2. **Software y Ubuntu.** Ubuntu para Pi 5 existe, pero el recorrido de instalación y las bibliotecas Python de SunFounder se explican sobre Raspberry Pi OS de 64 bits. La elección de Ubuntu requiere una prueba de compatibilidad por separado para Robot HAT, SPI/I²C, cámara, audio y permisos. Mantener la SD actual intacta si contiene datos y utilizar un medio aparte para pruebas de OS. Fuentes: https://ubuntu.com/download/raspberry-pi ; https://docs.sunfounder.com/projects/picar-x-v20/en/latest/_shared/pi_start/install_os_trixie.html
3. **Cámara y alcance visual.** El Pi 5 usa conector CSI mini de 22 pines; verificar que el cable del kit termina en ese formato. Cámara simple, ultrasonido frontal y línea/grises permiten ruta marcada, puntos de inspección y detección básica de obstáculo. No asumir cobertura de obstáculos laterales ni localización métrica precisa. Fuentes: https://www.raspberrypi.com/products/camera-cable/ ; https://docs.sunfounder.com/projects/picar-x-v20/en/latest/
4. **Temperatura.** La Pi 5 ofrece conector de ventilador y opciones de refrigeración oficial. Deben comprobarse espacio físico entre Pi y HAT, flujo de aire y sensores del HAT/regulador y motores; leer solo el SoC no caracteriza todo el sistema. Fuente: https://www.raspberrypi.com/documentation/computers/raspberry-pi.html
5. **Estado seguro.** Que el HAT incorpore un MCU para PWM/ADC no demuestra que implemente un timeout de comandos, parada en reset o paro independiente de Python. Hay que investigar firmware y ensayar comportamiento antes de darlo por barrera de seguridad. Fuente: https://docs.sunfounder.com/projects/picar-x-v20/en/latest/hardware/cpn_robot_hat.html

## Ideas de TFG que encajan especialmente bien con lo que se ve

- **Inspector de puntos señalizados:** cámara y marcadores visuales para visitar 3–5 estaciones; fotos antes/después, detección de cambios y reporte. Ultrasonido como ayuda limitada, nunca garantía de espacio libre.
- **Auditor de estantes bajos o de señalética:** identificar etiquetas/códigos en posiciones fijas, registrar errores y repetir captura desde distintos ángulos con el soporte de cámara.
- **Banco de percepción y seguridad:** comparar seguimiento de línea, marcadores y percepción visual en un circuito cerrado; medir latencia, temperatura, eventos de bajo voltaje y recuperación ante fallos.

**En espera para una V1 con estas piezas:** navegación libre de habitaciones desconocidas, mapa métrico de precisión, detección de todos los obstáculos y carga útil significativa. Estas funciones exigirían medir el vehículo y, posiblemente, añadir sensores/encoders/alimentación/corte físico.

## Datos mínimos para cerrar el inventario

Foto legible de la serigrafía del Robot HAT, etiqueta del cargador, batería/pack y conectores, cámara y ambos extremos de su cable, placa Pi y sistema de refrigeración; indicar si la microSD ya tiene datos. Después, contraste con la revisión de los manuales y presupuesto eléctrico. **No hace falta alimentar ni ensamblar el coche para obtener estos datos.**

## Anexo — lectura detallada de la hoja de montaje y envases (fotos del 22-10-2026)

Lo siguiente procede de lo **impreso** en la hoja y en las cajas. Acredita qué anuncia el fabricante para este kit, no que cada pieza esté presente ni su revisión de PCB.

| Dato | Fuente en foto | Implicación |
|---|---|---|
| Kit **PiCar-X «AI Self-Driving»**; lista incluye **micrófono USB mini** | Caja y lista de piezas | Versión con IA; audio opcional en V1. |
| Lista: placas A–H, ruedas, arandelas A/B, velcro, cinta aislante, tornillería, **batería** (un pack dibujado), **cable FPC y cable FFC**, cables de 4 y 5 pines, cable USB-C, llave, espiral, cámara, ultrasonidos, grises, Robot HAT, 2 motores TT, 3 servos, destornillador | Lista de piezas | Inventariar físicamente contra esta lista. **No aparece disipador/Active Cooler** en la lista. |
| Montaje Pi 4/Pi 5: separadores M2,5×18+6; para **Pi 5 se usa el cable FPC**, para Pi 4 el FFC | Pasos 1–4 (variante Pi 4/Pi 5) | El kit anuncia cable válido para el conector de 22 pines de la Pi 5; confirmar extremos al abrir. |
| Paso 17: encender, pulsar botón **ZERO** de la HAT; el servo conectado a **P11** se pone a cero (LED verde parpadea) | Hoja | Puesta a cero de servos posible sin la Pi; no requiere el script de la guía. **No es una instrucción:** energizar la HAT o los servos solo en D5, con ruedas elevadas. |
| Mapa de conexión (paso 29): ultrasonidos → **D2/D3/3V3/GND** (cable 4 pines); grises → **A0/A1/A2/3V3/GND** (cable 5 pines); **P0 pan, P1 tilt, P2 dirección**; **MOTOR1 izquierdo, MOTOR2 derecho** | Hoja | Coincide con la guía PDF (pp. 13, 41). Sigue pendiente confirmar revisión HAT V4/V5. |
| Batería fijada con velcro bajo el chasis y cable a la HAT (pasos 6–7) | Hoja | Pack aún no visto físicamente; leer etiqueta (química, tensión, capacidad, conector). |
| Raspberry Pi 5 **16 GB**; reverso: «5V/5A recomendado, **5V/3A mínimo**» | Caja Pi 5 | Con 3 A arranca, pero limita el presupuesto USB; refuerza la importancia de V4 (3 A) frente a V5 (5 A). **Nota 27-10-2026:** no indica cuál es la nuestra; el botón ZERO del paso 17 es un indicio a favor de V5 (según la ficha V5 consultada en la auditoría; supuesto, no prueba). La revisión sigue PENDIENTE de la serigrafía (Q1). |
| microSD Kingston **Canvas Select Plus 64 GB**, Clase 10, **U1, V10, A1**, 100 MB/s lectura | Blíster | A1 (no A2): suficiente para el SO; IOPS limitado para SQLite + fotos intensivas. Valorar segunda tarjeta de recuperación. |

**Sigue sin dato:** serigrafía/revisión de la Robot HAT, etiqueta del cargador, pack de batería real, refrigeración y esquema de corte de tracción.
