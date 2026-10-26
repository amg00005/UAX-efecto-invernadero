# Esquemas del robot de invernadero

Esta carpeta define la arquitectura antes del código. Las láminas SVG son diagramas visuales
editables y los documentos Markdown conservan el detalle y las fuentes de cada decisión. Se imita
el lenguaje de las láminas de referencia (sensores, procesos, decisiones y rutas), con estados
visuales explícitos para evidencia, propuestas y bloqueos.

## Láminas visuales

| Lámina | Tema |
|---|---|
| [01 · Arquitectura](lamina-01-arquitectura.svg) | Componentes, servicios y separación de control. |
| [02 · Sensores y alertas](lamina-02-sensores-alertas.svg) | Kit anunciado, sensores ambientales a adquirir y flujo de aviso. |
| [03 · Inspección](lamina-03-flujo-inspeccion.svg) | Foto, identidad, evidencia y respuesta con abstención. |
| [04 · Ruta y seguridad](lamina-04-ruta-y-seguridad.svg) | Ruta marcada, cobertura limitada y parada ante obstáculo. |
| [05 · App y datos](lamina-05-app-y-datos.svg) | Expediente por planta, histórico y conclusiones trazables. |
| [06 · Estados seguros](lamina-06-estados-seguros.svg) | Arranque, permisivos, parada enclavada y rearme humano. |
| [07 · Capacidad de la Pi](lamina-07-capacidad-pi.svg) | Cargas viables, condicionales y fuera de la línea base. |
| [08 · Potencia y térmica](lamina-08-potencia-y-termica.svg) | Alimentación y refrigeración pendientes de identificar. |
| [09 · Componentes Python](lamina-09-componentes-python.svg) | Procesos, módulos propuestos y frontera única del futuro dueño HAT. |
| [10 · Ciclos Python](lamina-10-ciclos-python.svg) | Bucles de sensores/cámara y bucle de control futuro con respuesta a fallos. |
| [11 · Bash y puertas](lamina-11-ciclo-bash-y-puertas.svg) | Scripts futuros, tareas operativas y fases en las que pueden habilitarse. |
| [12 · Secuencia de visita](lamina-12-secuencia-visita.svg) | Petición de ronda, parada, fotografía, datos y consulta con límites. |
| [13 · Parada y evidencia](lamina-13-parada-y-evidencia.svg) | Separa la orden software, la inhibición física, la evidencia de inmovilidad y el rearme humano. |

Los SVG son esquemas vectoriales dibujados con formas y texto —no imágenes generadas— para que
flechas, decisiones y rótulos sean precisos y se puedan corregir al inspeccionar el hardware.

El nivel de módulos y ciclos está detallado en [08-procesos-python-bash.md](08-procesos-python-bash.md).
Los nombres de módulos `.py` y guiones `.sh` son propuestas de diseño: no son archivos creados ni
comandos disponibles. El único `.sh` actual pertenece al instalador de ECC, no al robot.

## Índice

| Archivo | Contenido |
|---|---|
| [00-mision-y-alcance.md](00-mision-y-alcance.md) | Misión, dimensiones conocidas/desconocidas y límites de la primera versión. |
| [01-arquitectura-y-capacidad-pi.md](01-arquitectura-y-capacidad-pi.md) | Componentes, ubicación de cargas y viabilidad en Raspberry Pi 5. |
| [02-sensores-alertas-y-compras.md](02-sensores-alertas-y-compras.md) | Sensores incluidos/anunciados, faltantes y compras prioritarias. |
| [03-flujo-de-visita-vision-y-rag.md](03-flujo-de-visita-vision-y-rag.md) | Identidad, fotos, especies, evidencia, hipótesis y abstención. |
| [04-estados-y-navegacion-acotada.md](04-estados-y-navegacion-acotada.md) | Flujo de ronda, obstáculo, bloqueo, fallo y recuperación. |
| [05-datos-app-y-servicios.md](05-datos-app-y-servicios.md) | Modelo lógico, pantallas, contratos y funciones Python/Bash. |
| [06-presupuesto-electrico-termico-y-espacio.md](06-presupuesto-electrico-termico-y-espacio.md) | Mapa de potencia/calor sin valores no verificados y medidas físicas pendientes. |
| [07-puertas-y-pruebas-de-aceptacion.md](07-puertas-y-pruebas-de-aceptacion.md) | Secuencia pre-código, viabilidad y criterios para aceptar decisiones. |
| [08-procesos-python-bash.md](08-procesos-python-bash.md) | Contratos de módulos Python, ciclos, operaciones Bash y pruebas de aceptación. |

## Leyenda

- **Foto disponible:** se observan las cajas de Pi 5 16 GB, microSD Kingston 64 GB y kit PiCar-X. Esto no confirma que la placa esté montada, que la SD esté grabada ni que el kit esté completo.
- **Anunciado por fabricante/hoja:** piezas y sensores descritos por el producto; no se consideran inventario físico hasta abrir y revisar el kit.
- **Propuesto:** decisión de diseño para revisión.
- **Pendiente:** requiere especie/espacio/componentes reales, ficha técnica o ensayo.
- **Bloqueado:** no debe implementarse o habilitarse hasta satisfacer la puerta indicada.

## Revisión ECC de esta actualización

Se consultaron `robotica-architecture`, `robotica-hardware` y `robotica-safety-review` en modo de
auditoría. Sus hallazgos se integraron en las láminas 04, 06, 08, 12 y 13 y en los documentos 02,
04, 06, 07 y 08. No validan físicamente hardware, no eligen una revisión de HAT y no autorizan
conexiones ni movimiento.

## Estado de los agentes ECC anteriores

Para ampliar el diseño de software se consultaron los perfiles ECC `robotica-architecture`,
`robotica-ops`, `robotica-safety-review`, `robotica-hardware`, `greenhouse-app-data`, `greenhouse-rag`,
`plant-vision` y `picarx-integration`. Las revisiones fueron de solo lectura y se integraron en las
láminas 09–12 y el documento 08. No validan el hardware ni autorizan movimiento.

## Estado de implementación

Estos archivos son diseño; no hay código de control, app o adquisición de sensores aprobado por
ellos. La documentación del proyecto indica que la microSD no se ha leído/escrito aquí y Raspberry
Pi OS está planificado, no verificado como instalado. No inferir pinout, voltaje, rango, precisión,
potencia disponible, dimensiones del recinto o distancia de frenado. Consultar
`docs/CONTEXTO_Y_PUERTAS.md` y `INVENTARIO_FOTOS_2026-10-22.md`.
