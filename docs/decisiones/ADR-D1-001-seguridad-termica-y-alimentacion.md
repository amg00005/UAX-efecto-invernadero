# ADR-D1-001 — Base de seguridad térmica y de alimentación

**Estado:** adoptada para D0–D1; no autoriza alimentación conjunta ni movimiento.
**Fecha:** 22 de octubre de 2026

## Decisión

La Raspberry Pi 5, la Robot HAT, la batería, los motores y los servos se consideran
componentes con riesgos separados. La protección térmica del SoC no demuestra que
la HAT, el regulador, la batería o los motores estén dentro de sus límites.

Hasta completar D1 se aplican estas reglas:

1. No se conecta batería, fuente ni cargador sin etiqueta, polaridad, conector,
   revisión y esquema identificados. Se distingue (a) alimentar la Pi por su USB-C
   mientras otra ruta alimenta HAT/header, de (b) usar/cargar la HAT por su propio
   USB-C. No hacer (a) sin esquema explícito de la revisión real; (b) solo según el
   manual exacto del SKU. La documentación general de PiCar-X y las revisiones de
   Robot HAT no se mezclan para elegir tensión ni pack.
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

- La cifra 0–70 °C de la ficha de Pi 5 es temperatura ambiente de operación; no es
  el umbral térmico del SoC ni un límite para HAT/batería/motores. Raspberry Pi
  documenta limitación progresiva del SoC en torno a 80–85 °C y protección a
  85 °C. No usar esos umbrales como objetivo normal ni extrapolarlos a otros
  componentes. El diseño debe mantener margen sin throttling durante la carga real.
- La recomendación genérica de alimentación de Pi 5 no verifica la fuente que
  tenemos ni resuelve la topología de la HAT. El presupuesto USB disponible depende
  del suministro/configuración; se comprobará para el conjunto y modo real.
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
- Raspberry Pi, [hardware: refrigeración, monitorización y alimentación](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html): ventilador, presupuesto USB y gestión térmica.
- Raspberry Pi, [configuración: límite térmico](https://www.raspberrypi.com/documentation/computers/config_txt.html): configuración/monitorización; contrastar comportamiento SoC con ficha de Pi 5.
- SunFounder, [Robot HAT del PiCar-X](https://docs.sunfounder.com/projects/picar-x-v20/en/latest/hardware/cpn_robot_hat.html), [Robot HAT V4](https://docs.sunfounder.com/projects/robot-hat-v4/en/stable/hardware_introduction.html) y [Robot HAT V5](https://docs.sunfounder.com/projects/robot-hat-v4/en/latest/robot_hat_v5/features.html): la información de tensión varía por producto/revisión. Ninguno se asigna al equipo hasta identificar la placa física y confirmar su SKU/manual.
