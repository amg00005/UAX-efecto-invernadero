# Lectura de la guía didáctica PiCar-X entregada el 22-10-2026

Fuente del usuario: `GuiaProyecto_Curso2627.pdf`, 50 páginas, título «Tu robot PiCar-X con Raspberry Pi 5». Es un manual **independiente de SunFounder** sobre montaje, sensores, Robot HAT V4 y ejemplos. No contiene criterios administrativos, rúbrica ni plazos del TFG. Conservar el PDF original para consultar páginas y figuras; esta ficha es una lectura crítica, no una instrucción de encendido. *Nota 27-10-2026: el sistema operativo ya está decidido en `docs/decisiones/0001` (Rufus + Raspberry Pi OS); las opciones que se comentan aquí son históricas.*

## Qué nos aporta para decidir el proyecto

| Parte | Datos aprovechables | Condición de uso |
|---|---|---|
| pp. 4-6 | Chasis con dirección delantera, dos motores traseros, cámara orientable, ultrasonidos y sensores de suelo; opciones de sensores adicionales | Confirmar contenido físico de nuestra caja. El coche no gira sobre su eje como uno diferencial. |
| pp. 10-14 | Preparación en mesa, puesta a cero de servos antes de montar brazos, calibración con ruedas elevadas, conexión de cámara y cable 22 a 15 pines | Depende de la revisión de placa y cámara; primero definir misión, inventariar y validar alimentación. |
| pp. 15-24 | Pines, HAT, buses y presupuesto de energía con 2 celdas 18650 | Mapas y valores son de V4; no extrapolarlos a V5 ni al componente real sin identificarlos. |
| pp. 25-36 | Sensores de fábrica y catálogo de posibles ampliaciones | No comprar sensores todavía: derivar la selección de una tarea medible. |
| pp. 37-44 | Tracción, servos y ejemplo de estados | Útil para modelar casos de uso; no copiar el programa de movimiento al robot. |
| pp. 45-47 | Lista de diagnósticos, batería, cámara, I2C, temperatura | Convertirla en lista de comprobaciones no destructivas después de aprobar la arquitectura. |

## Puntos que requieren una decisión o corrección antes de actuar

1. **Sistema operativo:** la guía instala Raspberry Pi OS de 64 bits (p. 10) y usa `raspi-config`, `rpicam-*` y scripts de SunFounder. El requisito inicial del equipo era Ubuntu. Elegir distribución y versión exactas y comprobar compatibilidad real de Robot HAT, cámara, audio y librerías. No ejecutar los comandos de la guía en Ubuntu por analogía.
2. **Revisión de Robot HAT:** el propio documento acota su pinout y librerías a V4 (p. 48). La V4 publica 5 V / 3 A de salida, mientras que la V5 publica 5 V / 5 A. No está confirmada la revisión de nuestra HAT. La frase de p. 22 según la cual 3 A «sobran» para Pi 5, cámara y sensores carece de margen demostrado para visión, RAG, ventilador y periféricos. La Pi 5 recomienda 5 V / 5 A; con alimentación inferior limita los USB a 600 mA en total. Verificar placa, regulador, carga real y caída de tensión antes de combinarla con cargas intensas.
3. **Cargador y batería:** la foto del cargador no muestra valores de salida legibles; no suponer 5 V / 5 A ni que sirve para cargar la HAT. No improvisar portaceldas, LiPo o conector con la guía como único fundamento (p. 23); comprobar etiqueta, polaridad, protección, revisión y documentación oficial. No alimentar a la vez por USB-C y por HAT sin esquema específico que lo avale.
4. **Refrigeración y geometría:** la guía recomienda Active Cooler (pp. 9-10), pero no tenemos confirmado que esté incluido ni que la altura, fijaciones y flujo de aire sean compatibles con la HAT concreta. Medir temperaturas en las cargas objetivo, incluida la inferencia/RAG, sin adoptar 70 °C de p. 14 como límite universal del sistema. La CPU no indica temperatura de batería, regulador o motores.
5. **GPIO y expansiones:** la regla de «16 mA por pin» (p. 16) simplifica un presupuesto que depende de la placa y de la corriente conjunta; usar fichas y medición. Confirmar nivel lógico y corriente de cada módulo nuevo, sus direcciones I2C y la asignación de pines de la revisión real antes de cablear.
6. **Ejemplo de movimiento:** en pp. 42-44, el estado `PARA` manda marcha atrás durante 0,3 s cuando detecta borde, batería baja o botón, y luego se detiene. En un borde, la maniobra puede agravar el riesgo; el botón no es un paro inmediato. El ejemplo de esquiva también contiene movimientos por temporizador de 0,8 s sin comprobación continua. No ejecutarlo en suelo ni usarlo como supervisor de seguridad. Arranque automático con `@reboot` (p. 44) queda descartado para pruebas hasta diseñar inhibición de actuadores y rearme.
7. **Software y copias:** la guía propone instaladores con `sudo`, `pip --break-system-packages` y un script de audio (p. 11). Son operaciones sobre el sistema; primero imagen/copia verificada, versiones fijadas, revisión de scripts y plan de restauración. No confundir el cálculo de ~1,1 h de autonomía (p. 24) ni el umbral de ejemplo de 6,6 V (p. 43) con datos medidos de nuestro conjunto.

Documentación oficial para contrastar: [Robot HAT V4: hardware](https://docs.sunfounder.com/projects/robot-hat-v4/en/stable/hardware_introduction.html), [V4: características](https://docs.sunfounder.com/projects/robot-hat/en/v2.0/features.html), [V5: características](https://docs.sunfounder.com/projects/robot-hat-v4/en/latest/robot_hat_v5/features.html), [Raspberry Pi: alimentación y GPIO](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html), [Raspberry Pi 5: USB y alimentación](https://pip-assets.raspberrypi.com/categories/685-app-notes-guides-whitepapers/documents/RP-009856-WP-1-USB%20Power%20delivery%20on%20Raspberry%20Pi%205.pdf).

## Relación con el RAG obligatorio

Esta guía puede entrar en el corpus con metadatos `origen=usuario`, `tipo=didáctico`, `versión=22-10-2026`, número de página y alcance `Robot HAT V4 / Raspberry Pi OS`. Las respuestas sobre electricidad, pines, instalación y seguridad deben recuperar además ficha oficial de la **revisión real**, y deben abstenerse si hay conflicto o falta esa revisión. Las respuestas del RAG son explicaciones con evidencia; el RAG no emite órdenes de tracción, configuración eléctrica ni shell sin un proceso separado de revisión/autorización.

## Decisiones pendientes inmediatas

- Elegir misión y usuarios del robot, definir qué preguntas resolverá el RAG y qué no hará.
- Fotografiar serigrafía de la HAT y etiquetas de alimentación, batería y cámara; identificar refrigeración y cable de cámara.
- Resolver Ubuntu frente a Raspberry Pi OS con una matriz de compatibilidad y riesgo antes de crear una imagen de arranque.
- Especificar estados seguros, paro físico, caducidad de órdenes, copias/recuperación y pruebas graduadas antes de permitir movimiento.
