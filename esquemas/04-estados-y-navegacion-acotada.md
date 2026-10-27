# 04 — Estados y navegación acotada

**La propuesta de estados no autoriza a actuar.** El kit anuncia ruedas motrices, servo de dirección,
sensores de suelo y ultrasonido frontal. No se han medido la cobertura ni la distancia de parada. El
vocabulario es el **propuesto** en [ADR 0006](../docs/decisiones/0006-estados-de-parada-y-secuencia-de-ensayos.md)
(pendiente de aceptar; láminas 04, 06 y 13). Si se acepta, sustituye a los nombres anteriores en español: `INHIBIDO`, `FALLO_ENCLAVADO`, `PARO_FISICO`…

```mermaid
stateDiagram-v2
  [*] --> INHIBITED: arranque o reinicio
  INHIBITED --> PRECHECK: operador inicia inspección
  PRECHECK --> READY: hardware, ruta, sensores y operador verificados
  READY --> SEGMENT: autorización explícita de tramo (request_id, ruta vN, TTL)
  SEGMENT --> STATION_HOLD: marca de estación
  STATION_HOLD --> AWAIT_OPERATOR: captura terminada o fallida
  AWAIT_OPERATOR --> PRECHECK: ACTUATION_INHIBITED evidenciado + nueva autorización humana
  AWAIT_OPERATOR --> INHIBITED: cancelar ronda
  PRECHECK --> LATCHED_STOP: precondición falla
  READY --> LATCHED_STOP: dato crítico inválido o timeout
  SEGMENT --> LATCHED_STOP: obstáculo, línea perdida, borde dudoso, tope del tramo, dato crítico inválido, timeout, energía o temperatura anómalas
  STATION_HOLD --> LATCHED_STOP: fallo o cámara necesaria no disponible
  AWAIT_OPERATOR --> LATCHED_STOP: fallo
  LATCHED_STOP --> INHIBITED: causa inspeccionada + rearme manual
  PHYSICAL_STOP --> INHIBITED: causa corregida + rearme físico (después, PRECHECK)
  note right of PHYSICAL_STOP
    Se alcanza desde CUALQUIER estado, sin pasar por Python.
    Causa registrada: ESTOP_PRESSED (corte físico) o
    EXTERNAL_TIMEOUT (caducidad externa). Ambas inhiben la
    actuación, ninguna prueba inmovilidad (Q10). Q8/Q9.
  end note
```

`PHYSICAL_STOP` no tiene flechas de entrada en el diagrama porque **no** es una transición del software: lo
provoca el hardware desde cualquier estado. El software solo lo observa y registra su causa (`ESTOP_PRESSED` o
`EXTERNAL_TIMEOUT`). Que la actuación esté inhibida (`ACTUATION_INHIBITED`) exige evidencia del mecanismo; que el
coche esté quieto (`IMMOBILITY_VERIFIED`) exige realimentación independiente: sin ella sigue siendo `UNKNOWN`.

## Hechos de parada y guardas

- `STOP_REQUESTED`: el software pidió parar. No prueba nada.
- `ACTUATION_INHIBITED`: la salida está inhibida y hay evidencia del mecanismo (Q8).
- `IMMOBILITY_VERIFIED`: solo con realimentación independiente validada (Q10).
- `UNKNOWN`: es el valor por defecto mientras no exista ese medio. Nunca se presenta como «parada confirmada».

Guardas:
- `STATION_HOLD` solo permite capturar con `ACTUATION_INHIBITED` respaldado por evidencia del mecanismo (Q8). En D6 exige además `IMMOBILITY_VERIFIED`: con inmovilidad `UNKNOWN` no hay D6 (`CONTEXTO_Y_PUERTAS`). Solo en el banco D5 una foto de prueba puede registrar inmovilidad `UNKNOWN`. La observación humana no prueba inmovilidad.
- `AWAIT_OPERATOR → PRECHECK` exige la misma evidencia de `ACTUATION_INHIBITED`.
- La captura nunca rearma ni libera el siguiente tramo.
- `AWAIT_OPERATOR` vuelve a moverse solo a través de `PRECHECK`.
- Cada tramo tiene un **tope** de tiempo o distancia. Si no se detecta la estación, `LATCHED_STOP`. El valor queda PENDIENTE del ensayo D5/D6. Es una función de software: **no** sustituye a la caducidad externa.
- Umbrales, TTL, velocidad y método de realimentación quedan pendientes de identificar el hardware y del ensayo D5.

## Detección de estación (propuesta, pendiente de ensayo, Q11)

Una marca física transversal en la línea indica la estación. La librería del kit clasifica cualquier lectura
distinta de centro, izquierda o derecha como «parada» o posible borde. Aquí **cualquier** estado de línea
distinto de centro/izquierda/derecha produce la misma parada enclavada, de modo que una marca no detectada o
mal leída falla hacia la parada.

Ya detenido, la identidad se confirma con el marcador de la planta y la asignación vigente
([03](03-flujo-de-visita-vision-y-rag.md)). Sin confirmación: identidad `REVIEW` (tabla de 03) y `AWAIT_OPERATOR`.

El kit no tiene encoders: no hay odometría, solo tiempo × PWM, que no es fiable.

## Respuesta inicial ante obstáculo

1. Activar el mecanismo de parada o corte validado y enclavar el motivo y la hora. No esperar a la red, la cámara ni los logs.
2. Registrar el evento localmente. Si hay red, avisar a la app. La red no participa en la parada.
3. No retroceder, girar alrededor ni reanudar automáticamente con una orden antigua.
   - Los ejemplos oficiales de borde y de seguimiento de línea retroceden: **no** se reutilizan.
   - El adaptador rechaza velocidades negativas con un error explícito y fija el sentido de los motores; una prueba estática prohibirá `backward(` y velocidades negativas (ADR 0004).
4. El operador inspecciona. Puede cancelar la ronda o, tras un precheck, rearmar una ruta revisada.

Una estrategia de «retroceso corto y reintento» solo se consideraría tras ensayar la cobertura, el espacio
libre trasero, los bordes, la presencia de personas y plantas y la distancia de parada.

Límites de los sensores del kit:
- El ultrasonido frontal (según SunFounder, necesita objetos planos y de cierta superficie) no garantiza la detección de hojas, tallos, piernas, mangueras ni obstáculos bajos o laterales.
- Los grises no son un detector de bordes validado: el sustrato, la humedad, el sol o la cinta pueden dar falsos positivos.
- Los bordes, el agua y las mangueras se tratan con **exclusión física** del recorrido.

## Requisitos que bloquean el movimiento

- Robot HAT identificada y firmware identificado (Q1, Q2; el firmware, por documentación o en una sesión de banco definida por ADR); presupuesto de energía medido.
- Estado seguro tras arranque o reinicio, **sin crear el objeto del SDK al arrancar** ([ADR 0004](../docs/decisiones/0004-procesos-permisos-y-adaptador-hat.md)).
- Caducidad de la orden independiente de Python, demostrada (Q9).
- El paro físico corta la actuación desde cualquier estado y exige rearme (Q8). Diseño en D1; prueba física en D5 (`CONTEXTO_Y_PUERTAS`). ADR-D1-001 también la pide para cerrar D1; ADR 0006 (pendiente) propone quitar ese requisito.
- Rango del ultrasonido, comportamiento de la línea y puntos ciegos estudiados; velocidad y distancia derivadas del ensayo en suelo seco; el suelo mojado queda bloqueado hasta evaluar la protección frente al agua del montaje real.
- Ruedas elevadas en D5, con el pulsador de corte (Q8) ya probado; en D6, recinto protegido y ubicación del pulsador y del operador en el recinto (Q13).
- El control no puede quedar bloqueado por la visión, la app, el RAG ni las escrituras a disco.
