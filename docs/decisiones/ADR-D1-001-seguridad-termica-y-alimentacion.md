# ADR-D1-001 — Base de seguridad térmica y de alimentación

**Estado:** adoptada para D0–D1; no autoriza alimentación conjunta ni movimiento.
**Fecha:** 22 de octubre de 2026

## Decisión

La Raspberry Pi 5, la Robot HAT, la batería, los motores y los servos se consideran
componentes con riesgos separados. La protección térmica del SoC no demuestra que
la HAT, el regulador, la batería o los motores estén dentro de sus límites.

Hasta completar D1 se aplican estas reglas:

1. No se conecta una batería, fuente ni cargador cuya etiqueta, polaridad,
   conector, revisión y esquema de alimentación no estén identificados. Nunca se
   alimenta simultáneamente por USB-C y por la HAT sin un esquema de la revisión
   concreta que lo autorice.
2. La Pi 5 se ensaya inicialmente sin motores ni servos habilitados, sobre una
   superficie no inflamable, seca, ventilada y visible para el operador. No se
   cubren las rejillas, el disipador ni el ventilador; tampoco se coloca junto a
   agua, sustrato o hojas.
3. Antes de cargas sostenidas (cámara, compilación, visión o RAG local), se instala
   y verifica refrigeración activa compatible con el montaje real. El ventilador
   debe poder girar sin rozar la HAT, cables o chasis y el flujo de aire no puede
   quedar bloqueado al cerrar el conjunto.
4. El límite de protección interno de la Pi no se usa como modo normal de
   funcionamiento. Si aparece limitación térmica, aviso de alimentación o un
   reinicio, se detiene la prueba, se corta la actuación con el corte físico y se
   investiga antes de reanudar.
5. El paro físico ha de desenergizar la actuación (motores/servos) de forma
   independiente de Python, de la red y de la app. Su topología, ubicación,
   responsable de accionarlo y rearme manual se documentan y prueban con las
   ruedas elevadas antes de cualquier ensayo en suelo.

## Hechos de partida

- Raspberry Pi especifica la Pi 5 para 0–70 °C de temperatura de operación y
  alimentación de 5 V/5 A por USB-C con Power Delivery. Una fuente de 3 A limita
  el presupuesto USB; no debe tratarse como equivalente a una fuente de 5 A.
- El firmware reduce rendimiento al acercarse a la zona de limitación térmica;
  llegar a ese mecanismo confirma que el diseño térmico debe corregirse, no que
  la prueba sea aceptable.
- La revisión de Robot HAT, la fuente, el pack de batería y la solución de
  refrigeración del equipo todavía no están identificadas. Por ello no se fijan
  valores propios de tensión, corriente, temperatura, velocidad o tiempo de
  espera hasta medir el conjunto real.

## Lista de aceptación D1

| Evidencia | Criterio para cerrar D1 |
|---|---|
| Inventario | Fotos legibles de serigrafía de HAT, etiqueta de fuente/cargador, batería, conectores, cámara y refrigeración. |
| Esquema eléctrico | Una única ruta de alimentación por modo de prueba, polaridades y puntos de corte marcados; sin fuentes en paralelo no autorizadas. |
| Refrigeración | Foto del disipador/ventilador instalado, holgura comprobada con HAT y cables, y comprobación visual de arranque del ventilador. |
| Ensayo térmico | Registro de temperatura del SoC, avisos de alimentación y estado de limitación durante una carga representativa, con la duración prevista o superior. Sin limitación, reinicios ni avisos. |
| Otros puntos calientes | Inspección y, si procede, medición de HAT/reguladores, batería y motores: sin olor, decoloración, hinchazón, cable dañado ni temperatura anómala. |
| Paro físico | Prueba reproducible con ruedas elevadas: al accionarlo, los actuadores quedan sin energía y requieren rearme manual. El resultado se registra. |

## Monitorización y respuesta

- Durante ensayos de banco, registrar cada pocos segundos la temperatura del SoC,
  estado de limitación, avisos de subtensión y la carga activa. La lectura del SoC
  no sustituye la inspección de batería, HAT y motores.
- Ante olor a aislante caliente, humo, chispa, hinchazón, cables calientes,
  ventilador bloqueado, aviso de subtensión, reinicio o limitación térmica:
  detener la carga, accionar el corte físico si hay actuación, desconectar la
  fuente cuando sea seguro hacerlo y no reintentar hasta encontrar la causa.
- La batería se carga sólo con el cargador, química y procedimiento confirmados
  para el pack real, sobre superficie no combustible y bajo supervisión. No se
  deja cargando dentro del chasis ni sin supervisión.

## Reversión y alcance

Si cualquiera de las evidencias falla, el proyecto vuelve a modo **INHIBIDO**:
solo datos, cámara inmóvil o análisis fuera del robot. No se sustituye el corte
físico por un botón de la interfaz, un script ni una orden de un modelo.

## Fuentes

- Raspberry Pi, [especificación de Raspberry Pi 5](https://pip-assets.raspberrypi.com/categories/892-raspberry-pi-5/documents/RP-008348-DS-4-raspberry-pi-5-product-brief.pdf): temperatura de operación y alimentación.
- Raspberry Pi, [hardware: refrigeración, monitorización y alimentación](https://www.raspberrypi.com/documentation/hardware/displays/raspberry-pi-5.html): ventilador, presupuesto USB y lectura de temperatura.
- Raspberry Pi, [configuración: límite térmico](https://www.raspberrypi.com/documentation/computers/config_txt.html): comportamiento de limitación térmica.
- SunFounder, [Robot HAT del PiCar-X](https://docs.sunfounder.com/projects/picar-x-v20/en/latest/hardware/cpn_robot_hat.html): contraste pendiente con la revisión física instalada.
