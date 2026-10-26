# 04 — Estados y navegación acotada

**La propuesta de estados no constituye autorización para actuar.** El kit anuncia ruedas motrices,
servo de dirección, sensores de suelo y ultrasonido frontal. La cobertura y distancia de parada no
están medidas.

```mermaid
stateDiagram-v2
  [*] --> INHIBIDO
  INHIBIDO --> PRECHECK: operador inicia inspección
  PRECHECK --> LISTO: hardware, ruta, sensores y operador verificados
  PRECHECK --> FALLO_ENCLAVADO: cualquier precondición falla
  LISTO --> TRAMO: rearme explícito + segmento conocido
  TRAMO --> PARADA_ESTACION: estación confirmada
  PARADA_ESTACION --> ESPERA_OPERADOR: captura finalizada o fallida
  ESPERA_OPERADOR --> TRAMO: nueva autorización humana + request_id + ruta/segmento vigente + TTL monotónico
  ESPERA_OPERADOR --> INHIBIDO: cancelar ronda
  TRAMO --> FALLO_ENCLAVADO: obstáculo, línea perdida, dato crítico inválido
  TRAMO --> FALLO_ENCLAVADO: timeout, proceso, energía o térmica anómalos
  PARADA_ESTACION --> FALLO_ENCLAVADO: cámara necesaria no disponible
  FALLO_ENCLAVADO --> PRECHECK: causa inspeccionada + rearme manual explícito
  FALLO_ENCLAVADO --> PARO_FISICO: corte físico accionado
  PARO_FISICO --> INHIBIDO: causa corregida + rearme físico/manual + nuevo precheck
```

La captura nunca rearma ni libera el siguiente tramo. `STOP_REQUESTED` solo significa que el
software pidió parar; `ACTUATION_INHIBITED` requiere evidencia del mecanismo de inhibición; la
inmovilidad física se informa como `IMMOBILITY_VERIFIED` únicamente si existe realimentación
independiente validada. Sin ese medio, el estado es `UNKNOWN`, no “parada confirmada”. El umbral/TTL
y el método de realimentación quedan pendientes de identificación y ensayo D5.

## Respuesta inicial ante obstáculo

1. Activar el mecanismo de parada/corte validado y enclavar motivo y hora; no esperar a red, cámara o logs.
2. Registrar evento localmente; si hay red, avisar a la app. La red no participa en la parada.
3. No retroceder, girar alrededor ni reanudar con una orden antigua de forma automática.
4. El operador inspecciona; puede cancelar la ronda o rearmar una ruta revisada.

Una estrategia futura de «retroceso corto y reintento» solo se consideraría después de ensayar
cobertura, espacio libre trasero, borde, personas/plantas y distancia de parada. En este chasis,
ultrasonido frontal y línea gris no demuestran por sí solos percepción omnidireccional ni borde seguro.

## Requisitos que bloquean movimiento

- Robot HAT y firmware identificados; presupuesto de energía medido.
- Estado seguro tras arranque/reset; caducidad de orden independiente de Python demostrada.
- Paro físico corta actuación y exige rearme; método compatible con la topología real.
- Rango de ultrasonido, línea y puntos ciegos estudiados; velocidad/distancia derivadas de ensayo.
- Ruedas elevadas para D5; recinto protegido y operador/E-stop para D6.
- Control no bloqueable por visión, app, generación RAG o escritura a disco.
