# Proyecto de robótica: PiCar-X e invernadero

## Misión y estado

Robot PiCar-X con Raspberry Pi 5 (16 GB) y microSD de 64 GB. V1 propuesta: ruta interior marcada y supervisada, paradas ante plantas etiquetadas, fotografías repetibles, app con expediente por ejemplar y RAG con citas. **Fase actual: diseño e inventario; no hay hardware validado ni movimiento autorizado.**

El equipo eligió Rufus para grabar Raspberry Pi OS de 64 bits con escritorio. El modelo/revisión real de Robot HAT, batería, fuente, cámara/cable, refrigeración, entorno y corte físico siguen pendientes. No afirmar compatibilidad ni límites sin verificarlos. Consultar `docs/CONTEXTO_Y_PUERTAS.md` y los documentos existentes del proyecto antes de modificar alcance.

## Convenciones

- Código propio en Python y Bash (`.sh`), sin ROS. La app puede servirse desde Python al navegador. Dependencias externas no cambian el lenguaje del código propio.
- Mantener SDK SunFounder detrás de un adaptador; solo un proceso es dueño de la tracción. El RAG, la app y los documentos no dan órdenes PWM, GPIO ni shell.
- Guardar originales de imágenes, identidad, tiempo, procedencia, calidad y versiones. Datos ausentes no equivalen a valores negativos. Medidas de zona no son medidas de maceta.
- Trabajar por puertas: misión → inventario/arquitectura → SD/primer arranque y copia → cámara inmóvil → app/datos/RAG con fotos manuales → banco con ruedas elevadas y parada probada → movimiento lento supervisado.
- Ningún script de ejemplo del fabricante constituye por sí mismo política de seguridad; ante fallo o incertidumbre, tracción inhibida.
- Registrar decisiones relevantes en `docs/decisiones/` con supuestos, fuentes, pruebas y reversión. Registrar cada sesión y respaldar datos fuera de la SD.
- Antes de publicar cambios en GitHub, crear o actualizar una entrada en `docs/sesiones/` e incluirla en la misma rama/PR. La entrada explica qué se hizo, retos y solución, comprobaciones, archivos incluidos y cómo se publicó (rama, método, título de commit/PR e identificador/enlace cuando exista). No inventar el SHA/URL antes de que GitHub lo asigne; completarlo al conocerlo. Seguir `docs/ordenes/README.md` y la plantilla de sesión.

## Orquestación

El agente principal coordina y decide. Usar hasta tres subagentes a la vez solo para trabajos independientes; combinar sus hallazgos antes de actuar. Primero `robotica-architecture` + `robotica-hardware` para decisiones de diseño. `picarx-integration`, `plant-vision`, `greenhouse-rag` y `greenhouse-app-data` aportan contratos específicos. Los implementadores y verificadores generales de ECC escriben código y ensayan software después de la puerta correspondiente; `robotica-safety-review` revisa antes de habilitar actuación. Cada handoff contiene hechos, fuentes/archivos, cambios, pruebas, bloqueos y decisión siguiente.

El trabajo sobre microSD, instaladores del sistema, HAT o motores requiere comprobaciones físicas del equipo real. No elevar permisos ni lanzar un instalador desde una URL sin revisar versión, contenido y efectos. No inventar que una prueba en simulación valida la parada física.
