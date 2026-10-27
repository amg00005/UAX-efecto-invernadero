# Fase 0 — definición del coche antes del código

**Estado: borrador para decidir (antecedente; el diseño vigente está en `esquemas/` y `docs/decisiones/`).** Este documento no aprueba compras, cableado, comandos sobre el robot ni desarrollo funcional. Primero se completa y revisa la misión. Las opciones técnicas del informe son hipótesis hasta conocer el objetivo y el hardware.

## 1. Ficha de misión

| Decisión | Alternativas | Resultado y evidencia |
|---|---|---|
| Función principal | Teleoperación con vídeo; asistencia; seguimiento de carril/objeto; navegación autónoma en recinto | PENDIENTE: elegir y formular una tarea observable |
| Entorno | Interior; exterior privado; mixto | PENDIENTE: superficie, pendiente, iluminación, polvo/agua, temperatura ambiente |
| Personas próximas | Ninguna; operador; terceros | PENDIENTE: área de exclusión y supervisión |
| Autonomía en V1 | Ninguna; asistida; acotada con operador | PENDIENTE: autorización y recuperación de control |
| Chasis/carga/duración | Tamaño, masa, tracción, accesorios, tiempo | PENDIENTE: medidas, masa y batería |
| Entradas | Cámara, IMU, encoders, proximidad, batería, paro | PENDIENTE: qué dato necesita cada función |
| Salidas | Tracción, dirección, avisos, registro | PENDIENTE: actuadores y estado tras reset |
| Éxito | Prueba observable y repetible | PENDIENTE: recorrido, latencia, intervención y criterios con unidades |

Formular la misión así: “En [recinto y condiciones], el coche [tarea], a [límite validado], supervisado por [persona], deteniéndose ante [eventos], y registra [evidencias]”. No suponer conducción autónoma si la tarea elegida no la requiere.

## 2. Funciones y exclusiones de V1

**RAG es un requisito funcional:** definir corpus, evidencia visual/textual, procedencia, versión, ubicación y tiempo; preguntas que debe responder, situaciones en que debe abstenerse y métricas frente a una línea base sin recuperación. Ver `IDEAS_RAG.md`. El generador no controla directamente motores ni paro.

**Capacidades candidatas:** arranque con actuadores deshabilitados, autodiagnóstico, cámara con marcas temporales, telemetría de alimentación y temperatura, teleoperación local limitada, grabación y reproducción offline, supervisor de fallos, paro físico y recuperación. Cada función necesita prueba y responsable antes de aceptarse.

**Fuera de V1, salvo nueva decisión justificada:** circular en vías públicas o tráfico; movimiento autónomo sin operador en el área de ensayo; confiar en una única cámara para detectar cualquier obstáculo; actualizar firmware o parámetros de energía mientras se mueve; control por Internet; mantener movimiento con sensores o enlace inválidos. El coche no promete detección perfecta ni funcionamiento seguro ante cualquier fallo. El paro físico conserva prioridad sobre el software.

## 3. Escenarios y comportamiento requerido

Para cada escenario completar estímulo, estado inicial, reacción, tiempo admisible calculado con velocidad y distancia de parada medidas, evidencia y prueba; ningún timeout se elige por intuición.

| Escenario | Respuesta a diseñar | Prueba posterior |
|---|---|---|
| Encendido o reinicio | Salidas deshabilitadas hasta comprobación y habilitación deliberada | Reiniciar SBC y controlador con ruedas libres |
| Teleoperación y paso a automático | Cambio visible, reversible y autorizado por operador | Cambio de modo en recinto protegido |
| Cámara ausente, congelada o imagen vieja | Denegar función que depende de visión y detener según freno validado | Desconexión/congelación simulada |
| Sensor inválido o fuera de orden | Degradar o detener según dependencia de misión | Datos ausentes/imposibles |
| Enlace perdido o Python bloqueado | Orden caduca en controlador y salidas van a estado seguro | Cortar enlace y proceso; medir salida |
| Bajo voltaje, exceso térmico o ventilador fallido | Alerta, reducción o parada según límite de cada componente | Inyección de telemetría; no provocar daños térmicos |
| Paro físico activado | Cortar potencia de actuación según esquema; rearme explícito | Medición del corte físico |
| Disco lleno o datos corruptos | Mantener condición segura y recuperar datos | Ensayo offline y restauración |

## 4. Arquitectura lógica provisional

```mermaid
flowchart TD
  I["Cámaras y sensores"] --> P["Percepción Python"]
  I --> H["Salud y telemetría"]
  P --> D["Decisión de misión"]
  D --> S["Supervisor de seguridad"]
  H --> S
  S --> C["Controlador de actuación"]
  C --> A["Motores y dirección"]
  E["Paro físico"] --> A
```

Cada interfaz define campos, unidades, tiempo monotónico, vigencia, calidad, errores y versión. La misión propone una acción; el supervisor la acepta o deniega según modo, salud y límites. El controlador caduca órdenes y alcanza salida segura si falla la SBC. La ubicación física, circuito de paro y método de frenado se deciden con esquemas y componentes exactos. Se registra observación → decisión → veto → resultado para explicar cada maniobra.

**Fronteras por decidir:** SBC y Ubuntu/BSP exactos; cámara USB/CSI/OAK; sensores imprescindibles; motor/ESC/servo, railes y protecciones; MCU MicroPython o controlador dedicado; paro físico; almacenamiento y copia externa. La elección de Pi/Jetson depende de percepción, compatibilidad, energía, calor y coste medidos, no de popularidad de GitHub.

## 5. Presupuestos verificables

| Magnitud | Fuente y condiciones | Límite del componente | Presupuesto del sistema | Medición |
|---|---|---|---|---|
| Tensión/corriente continuas y de pico en cada rail | Fichas de SBC, regulador, motor y ESC | PENDIENTE | PENDIENTE | PENDIENTE |
| Temperatura de cada componente y ambiente | Manual, ubicación de sensor y refrigeración | PENDIENTE | PENDIENTE | PENDIENTE |
| Potencia/capacidad/autonomía por modo | Batería/BMS y consumos | PENDIENTE | PENDIENTE | PENDIENTE |
| FPS y latencia de captura e inferencia | Cámara/resolución y carga real | PENDIENTE | PENDIENTE | PENDIENTE |
| Frenado y caducidad de comandos | Masa, velocidad, superficie, controlador | PENDIENTE | PENDIENTE | PENDIENTE |
| Disco y retención de registros/vídeo | Medio y volumen real | PENDIENTE | PENDIENTE | PENDIENTE |

La temperatura del SoC no representa la del ESC, regulador o batería. Si falta un sensor imprescindible, se añade instrumentación o se reduce la misión. La velocidad y reacción admisibles se derivan de la distancia de parada del vehículo real, ensayada en entorno protegido.

## 6. Decisiones documentadas y salida de fase

Crear `decisiones/NNN-titulo.md` por elección: contexto, misión, alternativas, fichas oficiales, supuestos, motivo, consecuencias, pruebas, responsable y fecha. Decisiones mínimas: misión y modos; SBC/Ubuntu/BSP; cámara/sensores; controlador motor y caducidad de órdenes; potencia/protecciones/paro; presupuesto térmico; datos/copias; acceso y actualizaciones. Revisarlas al cambiar placa, revisión, batería, chasis o función.

La **Fase 0 termina** cuando están revisados: misión y exclusiones, escenarios de fallo, diagrama lógico y eléctrico preliminar, flujos de datos, inventario con manuales, presupuestos, pruebas de banco, plan de paro, copias y restauración, y decisiones pendientes con responsable. Solo entonces se desglosan tareas de código y se considera conectar actuadores. Cada `PENDIENTE` bloquea las acciones que dependen de ese dato.
