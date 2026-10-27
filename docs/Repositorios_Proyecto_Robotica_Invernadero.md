# Repositorios recomendados para el PiCar-X del invernadero

**Consulta:** 22 de octubre de 2026. **Proyecto:** PiCar-X + Raspberry Pi 5 (16 GB), Raspberry Pi OS de 64 bits a grabar con Rufus (ADR 0001; no verificado instalado), código propio en Python y Bash, sin ROS. El coche visita estaciones marcadas, fotografía plantas identificadas y alimenta una app con historial y RAG. **Estado:** selección de fuentes y dependencias, sin instalaciones sobre la Pi.

## Criterio de selección

Prioridad a **compatibilidad con las piezas reales y mantenimiento del fabricante**, después documentación y adopción. Las estrellas de GitHub son una señal aproximada de popularidad, **no** una prueba de seguridad, velocidad en ARM ni compatibilidad con nuestra revisión del HAT. Cifras visibles en GitHub al consultar; cambiarán.

| Repositorio | Popularidad aprox. | Papel en el proyecto | Decisión |
|---|---:|---|---|
| [sunfounder/picar-x](https://github.com/sunfounder/picar-x) | 80 ★ | Librería Python y ejemplos del chasis, dirección, ultrasonidos y módulo de línea; rama `2.1.x` indicada por SunFounder. | **Base del hardware**, mediante un adaptador nuestro. No copiar la lógica de marcha atrás de los ejemplos como parada. |
| [sunfounder/robot-hat](https://github.com/sunfounder/robot-hat) | 39 ★ | Biblioteca de HAT/MCU, ADC/PWM y diagnóstico; rama `2.5.x`. Tiene arreglo reciente para el GPIO de Pi 5 y comandos `robot_hat doctor`/`info`. | **Base de la placa** solo tras identificar físicamente V4/V5 y validar alimentación. |
| [raspberrypi/picamera2](https://github.com/raspberrypi/picamera2) | 1,2 mil ★ | Captura Python sobre la pila de cámara de Raspberry Pi OS. | **Primera opción para fotos**, si el módulo y el cable reales funcionan. En OS con escritorio suele venir instalado; preferir paquete `apt` antes que mezclar versiones de `pip`/libcamera. |
| [opencv/opencv](https://github.com/opencv/opencv) | 91,3 mil ★ | Detección de QR/ArUco, control de nitidez/encuadre y comparación de imágenes mediante API Python `cv2`. | **Visión básica**; probar rendimiento y marcadores con la cámara real. |
| [danforthcenter/plantcv](https://github.com/danforthcenter/plantcv) | 835 ★ | Análisis de imágenes de plantas, segmentación y medidas visuales. | **Probar más tarde** con fotos propias; útil para medidas, no para atribuir causas de enfermedad por sí solo. |
| [streamlit/streamlit](https://github.com/streamlit/streamlit) | 46,1 mil ★ | App web escrita en Python para fichas, rondas, fotos comparadas, tareas y preguntas. | Candidata descartada para V1 en la propuesta [ADR 0007](decisiones/0007-stack-de-la-app.md); el navegador no requiere que escribamos JS. |
| [fastapi/fastapi](https://github.com/fastapi/fastapi) | 103,5 mil ★ | API Python entre app, base y proceso del robot, si conviene separarlos. | Base de la app en la propuesta [ADR 0007](decisiones/0007-stack-de-la-app.md) (FastAPI + Jinja2, pendiente de aceptar); no hace falta para grabar la SD ni comprobar cámara. No exponer control PWM crudo. |
| [langchain-ai/rag-from-scratch](https://github.com/langchain-ai/rag-from-scratch) | 9,5 mil ★ | Notebooks de referencia para indexación, recuperación y generación. | **Estudiar**, no instalar como servicio. Nuestro RAG empieza filtrando `plant_id` y fecha en SQLite/FTS5. |

Datos de popularidad y descripción: páginas de los propios repositorios enlazadas arriba. [SQLite FTS5](https://www.sqlite.org/fts5.html) es una función de SQLite para búsquedas textuales; no necesitamos un servidor de vectores en la primera versión.

## Candidatos populares que dejamos en reserva

| Repositorio | Popularidad aprox. | Por qué aún no entra |
|---|---:|---|
| [sunfounder/vilib](https://github.com/sunfounder/vilib) | 24 ★ | La receta completa de SunFounder lo instala como dependencia; sus funciones de cara, manos y objetos genéricos no resuelven el seguimiento de plantas. No forma parte del diseño: la cámara se usa con Picamera2 (`esquemas/08`, propuesta ADR 0004). |
| [autorope/donkeycar](https://github.com/autorope/donkeycar) | 3,5 mil ★ | Buen ejemplo de tubería de sensores, control y registro, pero está pensado para su propia plataforma/autopilotos; reemplazar el control específico PiCar-X añade integración innecesaria. **Referencia arquitectónica**, no base. |
| [run-llama/llama_index](https://github.com/run-llama/llama_index) | 52,6 mil ★ | Muchos conectores útiles si crece el corpus; su propia documentación distingue paquete grande y núcleo con integraciones. Esperar hasta saber si SQL/FTS5 y un adaptador de generación quedan cortos. |
| [deepset-ai/haystack](https://github.com/deepset-ai/haystack) | 26,8 mil ★ | Buenas tuberías RAG complejas; no necesitamos orquestación de agentes para 4–6 plantas y un corpus pequeño. |
| [chroma-core/chroma](https://github.com/chroma-core/chroma) | 29,5 mil ★ | Base vectorial posible si la recuperación textual fracasa en preguntas reales; añadirla obliga a elegir embeddings y mantener otro índice. |
| [ollama/ollama](https://github.com/ollama/ollama) | 184,3 mil ★ | Motor local opcional para **otro ordenador** o ensayo posterior. Es un runtime escrito principalmente en Go, por lo que no lo incorporaría a la condición de código propio Python/Bash ni presupuestaría inferencia fluida en la Pi 5 sin medición. El generador del RAG queda detrás de una interfaz Python. |

**RAG obligatorio no significa framework grande obligatorio.** La V1 debe recuperar documentos, fotos anotadas y eventos de la **misma planta**, pasar esa evidencia a un generador y mostrar citas verificables. El proveedor/modelo de generación sigue abierto; se elegirá tras ensayos de calidad, latencia, consumo y privacidad. No confundiremos búsqueda SQL sola con RAG completo.

## Orden de configuración

1. **MicroSD:** grabar con Rufus la imagen oficial *Raspberry Pi OS (64-bit)* normal, con escritorio, para Pi 5; no `Raspberry Pi Desktop` para PC/Mac. Conservar URL, versión y hash. Rufus es decisión del equipo aunque la guía SunFounder ilustre Imager.
2. **Primer arranque separado (D2, tras identificar fuente y refrigeración en el inventario D1 del punto 3):** alimentación USB-C adecuada, teclado/monitor, usuario, red, SSH y copia base externa. No se necesita ningún repositorio de robótica en la imagen inicial.
3. **Inventario físico:** versión de HAT, batería, salida del cargador, refrigeración, cámara y cable 22/15 pines. Esto condiciona montaje e instalación. No conectar simultáneamente dos vías de alimentación sin esquema verificado.
4. **Cámara inmóvil:** usar el paquete de Picamera2 suministrado por Raspberry Pi OS y comprobar captura. Después OpenCV con un marcador y unas fotos de plantas, todavía sin tracción.
5. **HAT y chasis (≥ D5, con la propuesta ADR 0004 aceptada; nunca antes):** revisar y fijar la revisión/tag/commit de `robot-hat` y `picar-x`; instalar conforme a documentación SunFounder revisando previamente `install.py`/`install.sh` y haciendo copia. Su guía actual propone `robot-hat` → `vilib` → `picar-x` y, al final, audio I2S. El audio no es necesario para la misión inicial. El instalador de HAT puede modificar I²C/SPI, overlays y audio y pedir reinicio; no se ejecuta durante la preparación de la tarjeta.
6. **Proyecto propio:** repositorio separado con `src/`, `scripts/`, `config/`, `docs/` y `tests/`; librerías del fabricante como dependencias fijadas, no modificar sus clones como código del proyecto. Guardar fotos/SQLite fuera de Git y hacer copia aparte de la SD.
7. **App y RAG:** (stack pendiente: la propuesta vigente es [ADR 0007](decisiones/0007-stack-de-la-app.md), FastAPI + Jinja2; Streamlit no se elige por este texto) primero fichas/fotos manuales; después SQLite/FTS5, documentos versionados, generador y comprobación de citas. Solo cuando lo anterior funcione se integran rondas y API FastAPI si hacen falta.
8. **Movimiento:** tras comprobar potencia, servo, freno, paro y comportamiento ante pérdida del proceso. Los ejemplos del fabricante son muestras de uso, no la política de seguridad del proyecto.

### Repositorios que sí conviene tener localizados al comenzar

`sunfounder/picar-x`, `sunfounder/robot-hat` y `raspberrypi/picamera2`. Para la primera sesión con Rufus **solo se descarga el sistema operativo**, no se clonan todavía los ocho proyectos de la tabla. Después se incorporan por fase y se anotan versiones exactas. Las dependencias Python del sistema (en especial Picamera2/libcamera) se mantienen coherentes con Raspberry Pi OS; el código propio y las librerías puramente Python irán en un entorno aislado cuando se compruebe cómo exponer los paquetes del sistema que realmente necesitemos.

## Comprobaciones antes de elegir más repositorios

- Si el encuadre desde el suelo no ve la planta, cambiar altura/estación antes de entrenar visión.
- Si OpenCV y fotos repetibles resuelven los cambios visibles, PlantCV no es obligatorio.
- Si el RAG pierde preguntas semánticas pese a tener corpus curado y filtros de identidad, comparar embeddings/Chroma o LlamaIndex con las mismas preguntas.
- Si la generación en Pi consume demasiado o calienta, ejecutar solo esa parte en un portátil local; la captura y la parada del robot permanecen en la Pi.

**Fuentes principales:** [instalación de módulos SunFounder](https://docs.sunfounder.com/projects/picar-x-v20/en/latest/python/install_all_modules.html), [Raspberry Pi OS](https://www.raspberrypi.com/software/operating-systems/), [repositorio Picamera2](https://github.com/raspberrypi/picamera2), [documentación PlantCV](https://docs.plantcv.org/en/stable/), más los repositorios enlazados en las tablas.
