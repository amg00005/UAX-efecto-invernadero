# Misiones PiCar-X con RAG como función central

> **Documento histórico de ideas (22-10-2026), anterior a la misión del invernadero.** Sus ejemplos
> (caja azul, estaciones genéricas) no son requisitos. En particular, el RAG **no** propone visitas ni
> pasa nada al planificador: solo puede pedir una comprobación humana (ver `esquemas/03` y `08`).

**Decisión de alcance: RAG obligatorio.** Fecha: 22 de octubre de 2026. Fase de diseño; no implica elegir modelo, proveedor, sistema operativo ni programar el coche. El corpus se define como parte de la misión y toda respuesta relevante debe citar observación/documento, lugar y fecha. La conducción y el paro no dependen de una respuesta generativa.

## Ideas de producto y consulta

| Misión | Qué observa el coche | Qué recupera RAG | Pregunta demostrable |
|---|---|---|---|
| **Inspector con memoria** | Fotos de estaciones y objetos en varias rondas | Fotos/observaciones históricas, estado esperado, incidencias anteriores | «¿Qué cambió en la estación B desde el lunes y qué imagen lo prueba?» |
| **Inventario conversacional** | Etiquetas y huecos en estantes bajos | Catálogo, planograma, lecturas previas y manual de reposición | «¿Qué falta en el estante 2 y dónde debía estar?» |
| **Bibliotecario móvil** | Estantes de libros y códigos | Catálogo, ubicaciones, préstamos y última observación | «¿Dónde viste por última vez este libro y hay evidencia de que siga ahí?» |
| **Inspector de seguridad simulada** | Puertas, señalización, objetos y obstáculos en maqueta | Checklist aprobado, plano, observaciones e incidencias | «¿Qué puntos requieren revisión y qué criterio de la lista aplica?» |
| **Guía de exposición** | Identificador de obra o estación | Fichas curatoriales autorizadas, conexiones entre piezas | «¿Qué relación hay entre esta pieza y la anterior? Cita las fichas.» |
| **Botánico de laboratorio** | Imágenes repetidas de plantas etiquetadas | Historial, fichas de cuidado y notas de medición | «¿Cómo cambió la planta 4 y qué mediciones respaldan tu respuesta?» |
| **Coche de mantenimiento documental** | Foto de un equipo o etiqueta en banco de pruebas | Manuales versionados, incidencias y procedimientos autorizados | «¿Qué comprobaciones recomienda el manual para este equipo? Muéstrame la página.» |
| **Juego de investigación física** | Pistas/objetos señalizados en un circuito | Archivo narrativo y pistas ya descubiertas | «¿Qué pista conecta el objeto rojo con la estación 3?» |

## Recomendación: inspector con memoria visual y documental

**Misión V1 propuesta:** en un circuito interior privado y conocido con 3–5 estaciones señalizadas, el coche se desplaza bajo supervisión, se detiene en cada estación, toma una imagen y registra hechos simples (objeto presente/ausente, etiqueta y calidad de imagen). El sistema indexa esas evidencias con identificador de estación y tiempo, y permite preguntas en la app. Recupera primero observaciones relevantes y el estado esperado; luego genera una explicación breve con enlaces a las fotos/documentos usados. Si la evidencia no alcanza, dice «no puedo concluirlo» y ofrece una nueva captura en una estación autorizada. Una eventual visita propuesta por RAG necesita confirmación y pasa por el planificador de rutas y el supervisor de seguridad.

**Ejemplo de salida:** «En B falta la caja azul respecto a la ronda anterior [foto B-2026-10-21] y al plan de exposición v2 [sección B]. La imagen actual [foto B-2026-10-22] está parcialmente tapada; conviene revisar el punto con otra toma». La frase es un ejemplo inventado de interfaz, no un resultado del coche.

**Arquitectura lógica:** cámara y sensores → detección y hechos estructurados → almacén de imágenes/eventos con ubicación y tiempo → índice de recuperación textual/visual → generador de respuesta con fuentes → app. En paralelo, una ruta fija o autorizada y el supervisor de seguridad controlan movimiento; el motor no recibe instrucciones del generador.

**Dataset propio del TFG:** corpus pequeño, versionado y auditable: estados esperados, 2–3 rondas por estación con cambios preparados, fichas de objetos, manuales del kit solo para consultas técnicas y un conjunto de preguntas cuya respuesta correcta se anota antes de probar el sistema. No mezclar datos sintéticos y datos reales sin etiquetarlos. Guardar imagen original y procedencia; una descripción automática no reemplaza la imagen original.

**Comparación experimental:** (A) respuestas solo con la imagen actual; (B) recuperación de texto y registros previos; (C) recuperación de texto + imágenes/ubicación/tiempo. Medir recuperación de evidencia relevante, exactitud de hechos, citas correctas, abstención cuando faltan pruebas, tiempo de respuesta, energía/temperatura y coste de almacenamiento. Separar pruebas offline de RAG y pruebas de movimiento para saber qué componente falla.

**Exclusiones V1:** navegación libre por cualquier habitación, reconocimiento universal de objetos, garantías de detección de todo obstáculo, decisiones autónomas de mantenimiento o seguridad, actualización de firmware, órdenes motor derivadas directamente del LLM. RAG puede operar en la Pi o en un equipo local externo según latencia, potencia y temperatura medidas; esa decisión queda abierta.

## Pregunta de investigación posible

«¿Mejora la precisión y la trazabilidad de una inspección móvil al recuperar observaciones visuales anteriores, su lugar y su fecha, frente a responder únicamente con la imagen actual?» Esta pregunta permite medir una aportación de RAG propiamente dicha, además de construir el coche.

## Investigación relacionada

- STaR (2026): memoria multimodal y recuperación condicionada por tareas para robots, https://arxiv.org/abs/2602.09255
- RAVEN (2026): memoria visual con posición y tiempo para preguntas y navegación, https://arxiv.org/abs/2606.25206
- SeGuE (2025): exploración semántica y elección de puntos de vista, https://arxiv.org/abs/2504.03629

Estos trabajos inspiran los criterios de memoria y recuperación; sus sistemas no son requisitos ni implementaciones directas para PiCar-X sin ROS.
