# 07 — Puertas, viabilidad y aceptación

## Ruta antes de programar el robot

| Puerta | Diseño/documento | Aceptación |
|---|---|---|
| D0 misión | Misión, plantas, preguntas y recinto | Plano acotado, usuario/operador, 4–6 plantas, condiciones y métricas acordados |
| D1 inventario | Componentes, sensores, energía, térmica y espacio | Fotos/etiquetas de la HAT; firmware solo por documentación o etiqueta (leerlo en placa queda pendiente de una sesión de banco definida por ADR, con motores y servos desconectados); compatibilidad de cada sensor; **diseño** del corte sobre el esquema de la revisión real (la prueba física del corte es parte de D5; ADR 0006, pendiente, propone quitarla de los criterios de cierre de D1, que hoy la exige ADR-D1-001) |
| D2 base | Sistema y recuperación, sin HAT ni actuadores | SD verificada, primer boot aislado y copia restaurable |
| D3 datos/app/RAG | Datos manuales y reglas, Robot HAT desmontada | Identidad, unidades/ámbito, citas correctas, alertas justificables y abstenciones |
| D4 percepción | Cámara fija/inmóvil, Robot HAT desmontada y tracción desconectada | Dataset de cada especie real con negativos; imágenes comparables y desconocido explícito |
| D5 banco | Actuación aislada, solo después de aprobar D1 | Ruedas elevadas; corte independiente probado desde cualquier estado; **realimentación independiente validada**; si la inmovilidad queda `UNKNOWN`, D5 no se cierra para movimiento: **D6 y cualquier movimiento quedan bloqueados** hasta acordar, documentar (ADR) y validar en banco una alternativa observable; ensayos ante proceso muerto, reinicio, sensor inválido y creación del objeto del SDK |
| D6 ruta | Ronda acotada | Recinto protegido, operador presente, ubicación del pulsador de parada y operador definidos en el recinto (Q13; el pulsador en sí, Q8, ya probado en D5), segmentos cortos con tope, obstáculos representativos y recuperación registrada, primero en suelo **seco**. Suelo mojado: bloqueado hasta identificar y evaluar la protección frente al agua del montaje real (electrónica, batería, cableado y conectores) |

**Cierre de puerta:** cada puerta se cierra con una entrada en `docs/sesiones/` que nombra a quien la firma
(firmante: PENDIENTE, Q14), la fecha, la versión de los documentos y la evidencia adjunta. Un agente o una
lámina no firman una puerta.

## Pruebas de decisión

- **Carga Pi:** CPU/RAM/temperatura/latencia con adquisición, cámara, app, consultas e inferencia
  representativa simultáneas. Si no da margen, mover solo generación/modelos a un portátil o reducir frecuencia.
- **Sensores:** error, repetibilidad, desfase, desconexión, congelación y calibración; alertas no
  operan con valores viejos o inválidos.
- **Visión:** exactitud por clase, falsos positivos, clases desconocidas, QR ilegible, luz/sombra,
  oclusión y dos plantas de la misma especie.
- **RAG:** cinco preguntas de aceptación (**aún no redactadas**: se escriben en D0 con su respuesta y
  evidencia de referencia antes de implementar) más casos de citas falsas, historial mezclado, falta de
  humedad de maceta, fotos incomparables y cuidado no registrado; exigir abstención correcta. Casos
  mínimos en [03](03-flujo-de-visita-vision-y-rag.md).
- **Persistencia:** original/hash, disco lleno, base corrupta, cuota de imagen, backup y restore en destino distinto.
- **Seguridad:** obstacle frontal/lateral/bajo, línea perdida, timeout, proceso muerto, red perdida,
  reset, paro físico y distancia de parada; medir con equipo real.

## Viabilidad resumida

| Objetivo | Juicio ahora | Qué falta |
|---|---|---|
| App local, API Python, SQLite, reglas | Viable en principio (hipótesis) | Prototipo de datos y benchmarks B1/B2 de [01](01-arquitectura-y-capacidad-pi.md) |
| Leer temperatura/humedad de zona y luz | Viable al añadir sensores | Elegir módulos e interfaz, ubicar y calibrar |
| Medir humedad de cada maceta | Posible pero mayor número/operación de sensores | Comprar y calibrar por maceta/sustrato |
| Identificar ejemplar y fotografiar | Viable con marcador + cámara del kit si compatible | Confirmar CSI/cable, instalación, encuadre y negativos |
| Reconocer especie/estado | Alcance acotado, no diagnóstico | Datos de especies reales, medición de rendimiento y revisión humana |
| Alertar plantas en riesgo | Viable con reglas documentadas | Fichas fiables, sensores y reglas acordadas |
| RAG con historial/citas | Viable con retrieval local; generación por decidir | Corpus curado, evaluación y posible backend generativo externo/local |
| Ruta guiada y paradas | Posible en pista recta marcada tras medir | Ensayos de línea, dirección y detección de estación (Q11); sin encoders no hay odometría: tope por tramo y marca física |
| Evitar obstáculos y no atascarse | No garantizable con kit actual | Medir huecos; quizá ToF/laterales/bumpers; diseño de recuperación probado |
| Navegación libre y diagnóstico seguro | No baseline | Queda fuera de V1 |

**Decisión de seguridad actual: BLOQUEA movimiento** hasta completar D5 y ensayos D6. Los agentes
ECC usados en esta ronda fueron consultivos y de solo lectura; su trabajo no valida hardware.

## Requisitos de evidencia para D5/D6

- Distinguir `STOP_REQUESTED` (orden), `ACTUATION_INHIBITED` (salida inhibida con evidencia) y
  `IMMOBILITY_VERIFIED` (solo con realimentación independiente demostrada); si no existe método,
  reportar `UNKNOWN`. Ningún acuse de software prueba que las ruedas dejaron de moverse.
- Inyectar congelación/muerte de proceso, pérdida de latido, reinicio, sensor congelado y desconexión;
  medir el movimiento residual y el corte real. Determinar tiempos/umbrales a partir de esos ensayos,
  no fijarlos por intuición. El paro físico no debe esperar telemetría.
- Incluir pérdida de red/IPC, cámara, almacenamiento lleno/lento y base bloqueada. La app/RAG no
  participan en la parada; reconectar no reanuda una orden ni ronda antigua.
- Probar intrusión humana, objetos frontales/laterales/bajos, pérdida de línea y bordes/agua/mangueras
  representativos; dibujar exclusiones/puntos ciegos y no circular en zonas sin cobertura/protección.
- Registrar SoC, HAT/reguladores, batería y motores como dominios térmicos separados. Umbrales y
  tiempo de ensayo se fijan solo con manuales de la revisión real y aprobación D1.
