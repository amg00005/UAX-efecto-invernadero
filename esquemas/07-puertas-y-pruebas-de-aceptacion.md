# 07 — Puertas, viabilidad y aceptación

## Ruta antes de programar el robot

| Puerta | Diseño/documento | Aceptación |
|---|---|---|
| D0 misión | Misión, plantas, preguntas y recinto | Plano acotado, usuario/operador, 4–6 plantas, condiciones y métricas acordados |
| D1 inventario | Componentes, sensores, energía, térmica y espacio | Fotos/etiquetas, HAT/fw y compatibilidad de cada sensor; circuito/paro entendidos |
| D2 base | Sistema y recuperación | SD verificada, primer boot sin HAT/motores y copia restaurable |
| D3 datos/app/RAG | Datos manuales y reglas | Identidad, unidades/ámbito, citas correctas, alertas justificables y abstenciones |
| D4 percepción | Cámara/QR/especies | Dataset de cada especie real con negativos; imágenes comparables y desconocido explícito |
| D5 banco | Actuación aislada | Ruedas elevadas, corte físico y timeout probados ante proceso muerto/reset/sensor inválido |
| D6 ruta | Ronda acotada | Recinto protegido, operador presente, segmentos cortos, obstáculos representativos y recuperación registrada |

## Pruebas de decisión

- **Carga Pi:** CPU/RAM/temperatura/latencia con adquisición, cámara, app, consultas e inferencia
  representativa simultáneas. Si no da margen, mover solo generación/modelos a un portátil o reducir frecuencia.
- **Sensores:** error, repetibilidad, desfase, desconexión, congelación y calibración; alertas no
  operan con valores viejos o inválidos.
- **Visión:** exactitud por clase, falsos positivos, clases desconocidas, QR ilegible, luz/sombra,
  oclusión y dos plantas de la misma especie.
- **RAG:** cinco preguntas de aceptación más casos de citas falsas, historial mezclado, falta de
  humedad de maceta, fotos incomparables y cuidado no registrado; exigir abstención correcta.
- **Persistencia:** original/hash, disco lleno, base corrupta, cuota de imagen, backup y restore en destino distinto.
- **Seguridad:** obstacle frontal/lateral/bajo, línea perdida, timeout, proceso muerto, red perdida,
  reset, paro físico y distancia de parada; medir con equipo real.

## Viabilidad resumida

| Objetivo | Juicio ahora | Qué falta |
|---|---|---|
| App local, API Python, SQLite, reglas | Viable para Pi 5 | Prototipo de datos y carga/almacenamiento |
| Leer temperatura/humedad de zona y luz | Viable al añadir sensores | Elegir módulos e interfaz, ubicar y calibrar |
| Medir humedad de cada maceta | Posible pero mayor número/operación de sensores | Comprar y calibrar por maceta/sustrato |
| Identificar ejemplar y fotografiar | Viable con marcador + cámara del kit si compatible | Confirmar CSI/cable, instalación, encuadre y negativos |
| Reconocer especie/estado | Alcance acotado, no diagnóstico | Datos de especies reales, medición de rendimiento y revisión humana |
| Alertar plantas en riesgo | Viable con reglas documentadas | Fichas fiables, sensores y reglas acordadas |
| RAG con historial/citas | Viable con retrieval local; generación por decidir | Corpus curado, evaluación y posible backend generativo externo/local |
| Ruta guiada y paradas | Posible en pista marcada tras medir | Ensayos de línea, dirección, estaciones y odometría/ubicación |
| Evitar obstáculos y no atascarse | No garantizable con kit actual | Medir huecos; quizá ToF/laterales/bumpers; diseño de recuperación probado |
| Navegación libre y diagnóstico seguro | No baseline | Queda fuera de V1 |

**Decisión de seguridad actual: BLOQUEA movimiento** hasta completar D5 y ensayos D6. Los agentes
ECC usados en esta ronda fueron consultivos y de solo lectura; su trabajo no valida hardware.
