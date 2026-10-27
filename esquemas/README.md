# Esquemas del robot de invernadero

Esta carpeta define la arquitectura antes del código. Las láminas SVG son diagramas visuales
editables y los documentos Markdown conservan el detalle y las fuentes de cada decisión. Se imita
el lenguaje de las láminas de referencia (sensores, procesos, decisiones y rutas), con estados
visuales explícitos para evidencia, propuestas y bloqueos.

## Láminas visuales

| Lámina | Tema | Documento canónico |
|---|---|---|
| [01 · Arquitectura](lamina-01-arquitectura.svg) | App de datos D3 y proceso `robotd` futuro y aislado; corte físico fuera de Python. | 01 |
| [02 · Sensores y alertas](lamina-02-sensores-alertas.svg) | Validar, guardar con calidad, vigencia, regla y cuatro resultados distintos. | 02 |
| [03 · Inspección](lamina-03-flujo-inspeccion.svg) | Captura, calidad, identidad con dos fuentes, evidencia filtrada y respuesta o abstención. | 03 |
| [04 · Ruta y seguridad](lamina-04-ruta-y-seguridad.svg) | Ruta ilustrativa sin escala y bucle de tramo que para ante cualquier duda. | 04 |
| [05 · App y datos](lamina-05-app-y-datos.svg) | Repositorio único, modelo lógico y pantallas. | 05 |
| [06 · Estados seguros](lamina-06-estados-seguros.svg) | Máquina de estados canónica, `LATCHED_STOP`, `PHYSICAL_STOP` y los cuatro hechos de parada. | 04 |
| [07 · Capacidad de la Pi](lamina-07-capacidad-pi.svg) | Cargas viables, condicionales y fuera de V1; benchmarks B1–B8. | 01 |
| [08 · Potencia y térmica](lamina-08-potencia-y-termica.svg) | Una ruta de alimentación por modo de prueba y seis dominios térmicos. | 06 |
| [09 · Componentes Python](lamina-09-componentes-python.svg) | Dos procesos y usuarios, IPC de intenciones y frontera de seguridad. | 08 |
| [10 · Ciclos Python](lamina-10-ciclos-python.svg) | Los seis ciclos de 08 con retornos y fallos. | 08 |
| [11 · Bash y puertas](lamina-11-ciclo-bash-y-puertas.svg) | Scripts propuestos agrupados por la puerta que los habilita. | 08 |
| [12 · Secuencia de visita](lamina-12-secuencia-visita.svg) | Captura D4, consulta RAG y ronda D5/D6 como flujos separados. | 03 |
| [13 · Parada y evidencia](lamina-13-parada-y-evidencia.svg) | Orden de software, corte físico, inmovilidad verificada o `UNKNOWN` y rearme humano. | 04 |

Si una lámina y su documento discrepan, prevalece el documento (y, por encima, `docs/CONTEXTO_Y_PUERTAS.md`).

### Sistema visual común (desde el 27-10-2026)

Todas las láminas comparten lienzo de 1600 × 1000, texto de 14 px como mínimo, la etiqueta «Fase actual» y
una leyenda al pie con solo los elementos que usan. Colores fijos: verde = anunciado o visto en foto;
ámbar = propuesta de diseño; azul = software propuesto; morado discontinuo = pendiente de inspección,
fuente o ensayo; rojo = parada, fallo o bloqueado; blanco = persona o nota. Flechas: continua oscura =
flujo; roja = fallo hacia parada; morada discontinua = futuro D5+ bloqueado; punteada = acción humana;
naranja = ruta de alimentación conceptual. Cada flecha es un trazo independiente con su punta. Se
regeneraron con un script de documentación que comprueba que no haya texto desbordado ni superpuesto ni
flechas que crucen nodos o textos, y se revisaron renderizadas en Chrome.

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

## Corrección tras la auditoría del 27-10-2026

Se corrigieron estados (paro físico desde cualquier estado, vocabulario canónico), la regla de captura
(solo con la actuación inhibida y evidenciada; la foto registra si la inmovilidad está verificada o es `UNKNOWN`), el contrato del adaptador del HAT, datos, alertas, identidad y RAG, y
las 13 láminas. Decisiones nuevas en estado **propuesta**: ADR 0004–0007. Registro:
`docs/sesiones/2026-10-27-correccion-esquemas.md`. Nada de esto valida hardware: D1, D5, D6 y el
movimiento siguen bloqueados.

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
