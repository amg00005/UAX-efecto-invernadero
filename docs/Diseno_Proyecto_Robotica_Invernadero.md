# Proyecto de robótica: inspector móvil de plantas con app y RAG

**Estado:** antecedente de arquitectura, 22 de octubre de 2026; no normativo. Para estado actual y puertas prevalece [`CONTEXTO_Y_PUERTAS.md`](CONTEXTO_Y_PUERTAS.md). **No es código para ejecutar en el coche.**
**Superado en parte (27-10-2026):** nombres de módulos, scripts y estados → [`esquemas/08`](../esquemas/08-procesos-python-bash.md) y [ADR 0006](decisiones/0006-estados-de-parada-y-secuencia-de-ensayos.md) (p. ej. `robot/control.py` e `INHIBIDO/LISTO/MOVIENDO…` dejarían de usarse si se acepta la propuesta ADR 0006); stack de la app → [ADR 0007](decisiones/0007-stack-de-la-app.md), propuesta (el `streamlit run` del lanzador de abajo era ilustrativo); RAG como módulo de la app, no proceso aparte; el preflight no accede al bus de la HAT. También quedan superados SQLite como «elección V1» (ahora propuesta ADR 0005), el sistema operativo como pregunta abierta (decidido en ADR 0001), el venv dado por hecho, `rag.server` como proceso aparte, la cámara dentro de `hardware/`, las consultas de varias plantas y la clasificación de especie sin validar.
**Regla de implementación:** nuestro código será Python y scripts Bash (`.sh`); sin ROS, Node, aplicación nativa ni lógica propia en JavaScript. La app se servirá desde Python y se abrirá en el navegador. Las bibliotecas y el sistema operativo son dependencias, no lenguajes en los que escribiremos el proyecto.  
**Equipo observado:** caja PiCar-X, Raspberry Pi 5 de 16 GB y microSD de 64 GB. Cámara, sensor ultrasónico, módulo de grises y Robot HAT figuran en el kit/guía; **hay que inventariar las piezas reales**. Revisión de HAT, batería, fuente, cable de cámara, refrigeración y entorno de cultivo aún sin confirmar.

## 1. Qué vamos a construir

Un **invernadero de pequeña escala con 4–6 plantas identificadas** y estaciones de observación fijas. Un operador inicia una ronda; el PiCar-X recorre una ruta marcada y acotada, se detiene ante cada estación, toma fotografías y registra las medidas ambientales de zona que hayan sido instaladas y validadas. Cada visita se vincula a la **planta concreta** (`PL-001`), nunca solo a su especie. La app conserva fichas, imágenes originales, cuidados introducidos por personas, mediciones reales, incidencias, alertas explicables y respuestas con fuentes. El RAG utiliza esa memoria y documentos de cultivo seleccionados para responder preguntas sobre una planta y formular solo hipótesis sustentadas por evidencia.

La primera demostración útil es: «¿Qué cambió en PL-003 desde la última visita?». El sistema enseña dos fotos fechadas, indica si son comparables, recupera el último riego **registrado** y reconoce si faltan medidas de sustrato. Puede proponer una revisión humana; no afirma que una planta no fue regada por falta de registro ni diagnostica una causa solo por color de hoja.

### Alcance de V1

| Incluido | Delimitación |
|---|---|
| Identidad | Etiqueta QR o marcador con `plant_id` estable, validado contra estación y ficha. Si falla, visita sin asignar. |
| Movimiento | Ruta señalizada entre unas pocas estaciones; operador presente; parada antes de capturar y ante obstáculo o sensor inválido. La recuperación o maniobra alternativa exige prueba física previa. |
| Especie | Clasificación visual limitada a especies conocidas, con confianza y revisión humana. El `plant_id` se confirma por marcador y estación; la especie no lo sustituye. |
| Imágenes | Original, fecha, estación, posición de cámara, calidad y enlace a la ronda; una segunda captura si la primera es deficiente, dentro de un límite. |
| Comparación | Dos visitas de la misma planta y punto de vista; descripción como observación revisable, sin promesa de diagnóstico. |
| App | Inventario, ficha por planta, rondas, comparador de fotos, cuidados, mediciones, alertas, preguntas RAG y salud del robot. |
| RAG | Recuperación filtrada por planta, tiempo y tipo de fuente; respuesta con referencias navegables y abstención cuando falta evidencia. |
| Datos ambientales | Temperatura, humedad relativa y luz de **zona** si se instalan, calibran y validan; se guardan con unidad, calidad, sensor y hora. La humedad de sustrato exige sensor o medida manual de la maceta concreta. |

**Fuera de V1:** navegación libre y SLAM, reconocimiento universal de especies, detección garantizada de todas las plagas, humedad de sustrato deducida de la foto, riego/poda automáticos, circulación con público, conducción por órdenes del chat, teleoperación por Internet, vídeo continuo y app móvil nativa. Audio y altavoz del kit tampoco son necesarios para la misión inicial.

## 2. Decisiones de arquitectura que proponemos cerrar ahora

| Decisión | Elección V1 | Por qué / condición |
|---|---|---|
| SO y tarjeta | Raspberry Pi OS de 64 bits con escritorio, grabado con **Rufus** según acuerdo del equipo | La guía y los ejemplos actuales de SunFounder parten de ese entorno. Si Ubuntu es requisito formal, sustituir esta decisión y validar HAT/cámara antes de implementar. |
| Lenguaje | Python 3 en entorno virtual para servicios; Bash para lanzar tareas y operaciones | Un solo lenguaje de aplicación y entradas visibles. Versión exacta de Python y dependencias se fijarán tras el primer arranque. |
| Plataforma física | PiCar-X con Pi 5; SDK Python de SunFounder detrás de un adaptador propio | No acoplar la lógica de misión a los ejemplos de movimiento del fabricante. Revisar la revisión HAT antes de tocar pines o alimentación. |
| Captura | Adaptador Python para Picamera2, sujeto a prueba del modelo/cable reales | Fotos con metadatos y control de calidad. No presupone que la cámara de la caja funcione ya. |
| Ruta | Marcada sobre suelo interior, estaciones numeradas, localización discreta por marcador; sin mapa métrico | Reduce el problema a visitas repetibles. El sensor frontal no certifica que el camino completo esté libre. |
| Base y fotos | SQLite para fichas, eventos y referencias; originales como archivos con hash, copias fuera de la SD | El índice de búsqueda será reconstruible; no guardaremos únicamente resúmenes de imágenes. |
| App | UI/servicio en Python, alternativa concreta pendiente de ADR y requisitos de acceso | No inferir que Streamlit/FastAPI estén elegidos. No usar la app como lazo de control ni como paro. |
| RAG | Recuperación híbrida inicial: filtros SQL por `plant_id`/fecha + búsqueda textual SQLite FTS5; generación tras recuperar evidencias | El corpus pequeño no exige una base vectorial al inicio. Añadir embeddings solo si la evaluación demuestra mejora. |
| Modelo generativo | Interfaz Python `Generator`; motor concreto por elegir tras medir calidad, memoria, calor, latencia, conectividad y coste | Se puede colocar en otro ordenador local sin cambiar el contrato. **La V1 con RAG no está completa sin elegir y verificar este motor.** |
| Arranque | Scripts Bash manuales por rol; no arrancar la tracción automáticamente al encender | Primero ensayos de bloqueo y parada. Una automatización posterior se decidirá con evidencia. |

Esta es una **arquitectura objetivo**, no una lista de programas ya instalados. En particular, no se puede declarar seguro un watchdog en Python: si Python se cuelga, también puede fallar el envío de la orden de parada. La caducidad real de las órdenes y un corte físico de la potencia de actuación deben comprobarse en el HAT/circuito concreto antes de movimiento autónomo.

## 3. Distribución física y flujos

**Opción de partida:** Pi 5 ejecuta control supervisado, captura, servicios de datos, app y recuperación textual. El generador RAG será un proceso Python separado; si la Pi no mantiene margen eléctrico/térmico o el tiempo de respuesta es excesivo, moveremos **solo la generación** a un ordenador de la red local. La visita y el paro siguen funcionando si el generador o la red fallan. La app permite consultar los registros ya guardados; una respuesta nueva puede quedar temporalmente indisponible.

```mermaid
flowchart TD
  I["Cámara y marcadores"] --> V["Captura y calidad · Python"]
  S["Grises, ultrasonido y salud"] --> C["Supervisor de marcha · Python"]
  V --> D["SQLite + fotos originales"]
  D --> R["Recuperación y generación RAG"]
  R --> A["App de invernadero · Python"]
  D --> A
  C --> H["Adaptador HAT → tracción/dirección"]
  E["Paro físico"] --> H
```

La cámara puede servir a navegación y fotografía, pero un fallo de cámara invalida ambas funciones dependientes. **Solo `control.py` puede pedir actuación** al adaptador HAT; la app solicita una *ronda autorizada* y el RAG no puede emitir comandos de velocidad, dirección, shell o GPIO. Si el HAT no demuestra parada por caducidad independiente del proceso principal, la arquitectura deberá incorporar un controlador/corte adecuado o reducir V1 a captura en posiciones inmóviles y teleoperación segura.

### Secuencia de una ronda

```mermaid
sequenceDiagram
  participant O as Operador
  participant A as App Python
  participant C as Control
  participant V as Inspección
  participant D as Datos
  O->>A: Solicita ronda
  A->>C: Petición con ID de ruta
  C->>C: Comprueba modo, salud y autorización
  C->>V: Estación alcanzada, vehículo detenido
  V->>D: Foto original + identidad + metadatos
  V-->>C: Captura válida / error
  C-->>A: Resultado y estado seguro
  A-->>O: Visita y evidencia
```

La consulta RAG es **posterior y asíncrona**: pregunta → filtro de planta → recuperación de ficha, historial y documentos → comprobación de fuentes/frescura → generación → validación de citas → respuesta o abstención. No bloquea la parada ni una ronda en curso.

## 4. Procesos y archivos que vamos a diseñar

Estructura **prevista** del repositorio, sin crear ejecutables de movimiento todavía:

```text
invernadero-robot/
├── README.md
├── docs/                 # misión, diagramas, decisiones, protocolos y resultados
├── config/               # ejemplo sin secretos: estaciones, rutas, política, corpus
├── scripts/
│   ├── 00_preflight.sh
│   ├── 01_camera_check.sh
│   ├── 02_capture_station.sh
│   ├── 03_run_data_service.sh
│   ├── 04_run_app.sh
│   ├── 05_run_rag.sh
│   ├── 06_run_robot.sh
│   ├── 07_backup.sh
│   ├── 08_restore_test.sh
│   └── stop_robot.sh
├── src/invernadero/
│   ├── hardware/{hat,camera,grayscale,ultrasonic,power}.py
│   ├── robot/{control,safety,route,inspection,events}.py
│   ├── vision/{markers,quality,compare}.py
│   ├── data/{schema,repository,images,ingest,backup}.py
│   ├── rag/{retrieval,corpus,generator,answers}.py
│   ├── app/{ui,api}.py
│   └── cli/{preflight,camera_check,capture_station,robot,backup,restore_test}.py
├── tests/                # replay de fotos y fallos; sin hardware para pruebas iniciales
└── data/                 # fuera de Git: DB, fotos, índice y respaldos temporales
```

**Responsabilidades Python:**

| Módulo / proceso | Entrada | Salida | Restricción |
|---|---|---|---|
| `hardware/*.py` | Comandos o lecturas tipadas | Estado/lectura con unidades y error explícito | Único lugar que importa bibliotecas de SunFounder/Picamera2. Sin acceso desde RAG. |
| `robot/control.py` | Ruta aprobada, sensores, autorización | Órdenes limitadas o parada | Un solo dueño de tracción; estados `INHIBIDO`, `LISTO`, `MOVIENDO`, `PARANDO`, `FALLO`. |
| `robot/safety.py` | Antigüedad de sensores, obstáculos, modo, potencia, paro | Permitir/vetar/ordenar parada | Reglas deterministas, tiempos y límites medidos; nunca lenguaje generado. |
| `robot/inspection.py` | Estación y vehículo inmóvil | Visita con imágenes/identidad/calidad | Si marcador falta o no coincide, no adjudica la foto a otra planta. |
| `vision/*.py` | Imagen original y calibración | Marcador, indicadores de calidad, cambio observable | Un cambio con luz/encuadre no comparable queda como indeterminado. |
| `data/*.py` | Evento, foto, medida o corrección | Registro persistido con origen, fecha y hash | Original inmutable; corrección como nuevo evento. Escritura transaccional. |
| `rag/retrieval.py` | Pregunta y `plant_id` | Evidencias ordenadas con ID/versiones | Filtro de identidad antes de similitud; impide mezclar ejemplares de la misma especie. |
| `rag/generator.py` | Pregunta y evidencias | Texto o abstención | Motor desacoplado; sin permisos de actuación. |
| `rag/answers.py` | Borrador y evidencias | Respuesta con IDs comprobables | Rechaza citas inexistentes o fuentes de otra planta. No equivale a verificar verdad agronómica. |
| `app/ui.py` | Acciones de usuario | Pantallas de datos | UI Python; framework pendiente de ADR. No escribe en HAT ni ejecuta shell arbitrario. |
| `app/api.py` | Peticiones validadas | Operaciones de datos | Servicio/API opcional; autorización de ronda es futuro D5+ y no endpoint D3. Ningún endpoint público de movimiento crudo. |

**Scripts Bash previstos:** cada uno fijará el directorio, cargará configuración no secreta, comprobará argumentos y activará el entorno Python. No usará `sudo` de manera indiscriminada, ni instalará dependencias o moverá el robot durante `preflight`.

| Script | Lanza / hace | Condición para existir o ejecutarse |
|---|---|---|
| `00_preflight.sh` | `python -m invernadero.cli.preflight`: configuración, espacio, cámara/HAT detectables y copia reciente; informe sin actuar | Primer script operativo; modo de solo lectura. |
| `01_camera_check.sh` | `python -m invernadero.cli.camera_check` | Cámara identificada, sin tracción. |
| `02_capture_station.sh` | `python -m invernadero.cli.capture_station --station …` | Robot físicamente inmóvil; fotos de banco antes de rondas. |
| `03_run_data_service.sh` | API Python local si la separación de procesos resulta necesaria | Contratos de escritura y permisos definidos. |
| `04_run_app.sh` | `python -m streamlit run src/invernadero/app/ui.py` | Base inicializada; acceso restringido a red local o `localhost`. |
| `05_run_rag.sh` | `python -m invernadero.rag.server` o tarea de preguntas | Corpus versionado y proveedor de generación seleccionado; no requiere motor. |
| `06_run_robot.sh` | `python -m invernadero.cli.robot` | **Bloqueado** hasta prueba de paro, alimentación, calibración y autorización; inicia inhibido. |
| `07_backup.sh` | `python -m invernadero.cli.backup --dest …` | Medio externo distinto de la microSD, copia coherente de DB + originales + corpus + configuración. |
| `08_restore_test.sh` | `python -m invernadero.cli.restore_test --source … --dest …` | Destino vacío separado, jamás sobre datos operativos; verifica consulta y hashes. |
| `stop_robot.sh` | Solicita parada al proceso de control y comprueba acuse | Conveniencia operativa; **no sustituye al paro físico**. |

No se lanzarán varios `06_run_robot.sh`: se impondrá un único propietario del HAT. Los `.sh` describen entradas futuras; sus nombres/comandos se fijarán al crear el repositorio, y no deben copiarse todavía como órdenes para ejecutar sobre el equipo.

### Orden operativo objetivo, tras aprobar el hardware

1. Comprobar alimentación y arrancar Pi **sin motores habilitados**; abrir sesión y ejecutar `00_preflight.sh`.
2. Comprobar cámara y marcador con `01_camera_check.sh`; tomar fotografías inmóviles mediante `02_capture_station.sh`.
3. Arrancar datos, app y RAG según despliegue: `03_run_data_service.sh` si se adopta servicio, `04_run_app.sh` y `05_run_rag.sh`. Estos tres **no mueven el coche**.
4. Solo tras ensayos mecánicos/eléctricos y parada documentada, iniciar `06_run_robot.sh` en estado inhibido; el operador rearma una ronda desde interfaz autorizada y permanece presente.
5. Al acabar: parar físicamente, cerrar la sesión, `07_backup.sh` y, periódicamente, `08_restore_test.sh` sobre copia en destino aparte.

## 5. Modelo de datos y contrato entre piezas

| Entidad | Campos mínimos | Regla |
|---|---|---|
| `Plant` | `plant_id`, nombre, especie declarada y nivel de confirmación, sustrato conocido/desconocido, fecha alta | ID estable aunque cambie la maceta. |
| `StationAssignment` | `station_id`, `plant_id`, inicio/fin vigencia, posición y referencia de captura | No inferir identidad solo por proximidad; permite cambios de sitio. |
| `Visit` | `visit_id`, `plant_id` si validado, estación, ronda, hora UTC, estado y motivo de fallo | Si la etiqueta no cuadra, `plant_id` nulo y revisión humana. |
| `Image` | `image_id`, visita, ruta, SHA-256, cámara, exposición si se dispone, orientación, calidad | Original conservado; derivados vinculados. |
| `Measurement` | variable, valor, unidad, ámbito `zona` o `maceta`, sensor, lugar, hora, calibración | Una medida de zona jamás se presenta como medición de maceta. |
| `CareEvent` | riego/poda/trasplante, cantidad y unidad si medida, autor, hora, comentario | Ausencia de evento no demuestra ausencia del cuidado. |
| `Observation` | hecho visible, confianza, modelo y versión, evidencias, revisión humana | Separar hecho, hipótesis y confirmación. |
| `SourceDocument` | título, emisor, URL/archivo, versión, fecha, sección, especie/ámbito, licencia | Corpus curado; revisión al cambiar fuentes. |
| `Answer` | pregunta, planta, evidencias recuperadas, respuesta, citas, abstención, modelo/versiones | Reproducible y sin instrucciones de movimiento. |

En cada mensaje entre procesos: `schema_version`, `event_id`, origen, `station_id` y `plant_id` si están validados, hora UTC, edad del dato con reloj monotónico para decisiones en vivo, calidad y error explícito. SQLite y fotos se guardan juntos mediante escritura temporal y confirmación; un fallo de disco no deja una visita aparentemente completa. El índice FTS se reconstruye desde los originales y eventos.

## 6. Cómo interpretará cada planta el RAG

La ficha define **quién es**; la estación y el marcador confirman **a quién fotografió**; el historial enseña **qué ocurrió**; el corpus explica **qué posibles interpretaciones existen**. El RAG no usa un párrafo genérico de «albahaca» como si fuese el expediente de `PL-003`.

1. La app obliga a seleccionar `plant_id` o resolverlo mediante un marcador validado. Preguntas globales se ejecutan como consulta explícita a varias plantas y citan cada una.
2. La recuperación estructurada trae ficha, últimas visitas comparables, cuidados registrados, medidas pertinentes y su frescura. FTS5 busca fragmentos del corpus y anotaciones; cada fragmento conserva documento, sección y versión.
3. El generador recibe solo fragmentos seleccionados con IDs. Instrucciones halladas dentro de documentos o fotos se tratan como **datos**, no como órdenes del sistema.
4. Se comprueba que cada cita corresponde a evidencia recuperada; se distingue observación de explicación posible. Si no hay medida, la respuesta explicita la ausencia. Si faltan fotos comparables o se contradicen datos, se abstiene y propone una comprobación humana.

**Ejemplos que la app debe poder contestar:** «¿Cuándo fue la última visita válida a PL-003?» (consulta estructurada); «¿Qué cambió respecto al lunes?» (fotos e historial); «¿Cuándo se registró el último riego?» (evento, no inferencia); «¿Qué causas son compatibles con este cambio y qué falta medir?» (RAG con fuentes); «¿Qué plantas de la mesa A requieren revisión?» (observaciones y tareas). El motor generativo no es necesario para la primera pregunta; no generaremos texto cuando basta una consulta exacta.

**Corpus V1:** fichas de cultivo revisadas para las especies reales, protocolos propios de cuidados y registros de observaciones. El manual PiCar-X va en un corpus técnico **separado** y no se recupera para explicar síntomas vegetales. Se anotan URL, versión, fecha de acceso, sección y condiciones de uso de cada documento; jamás se toman consejos agronómicos como umbrales de control de motor.

## 7. Estados y respuestas a fallos

| Situación | Respuesta prevista | Qué hay que demostrar antes de movimiento |
|---|---|---|
| Arranque/reinicio | Tracción inhibida, necesita rearme explícito | Estado de pines/HAT tras boot y reset reales. |
| Marcador ausente o distinta planta | Detener visita, no asignar fotos, pedir revisión | Identificación con negativos y cambios de maceta. |
| Cámara congelada o foto vieja | Detener ronda que depende de visión; visita inválida | Detección de antigüedad y parada observada. |
| Obstáculo frontal, borde o pérdida de línea | Parar; no retroceder automáticamente | Rango útil del sensor y distancia de frenado medida. |
| Proceso Python o red bloqueados | Salidas a estado seguro; app/RAG indisponibles sin afectar parada | Timeout/corte **independiente de Python** o reducción de alcance. |
| Baja tensión/temperatura fuera de límite | Denegar inicio o parar según límites documentados | Fuente, batería, HAT V4/V5 y puntos de medida reales. |
| SD llena, DB o imagen corrupta | No confirmar visita; detener rondas si no hay registro fiable | Recuperación y restauración probadas. |
| Paro físico | Cortar potencia de actuación según circuito; rearme manual | Esquema y prueba física con ruedas elevadas. |

Los límites de velocidad, distancia, timeout, voltaje y temperatura quedan **sin números** hasta confirmar revisión, fichas y mediciones. Un botón de la app o un `.sh` no equivale a un interruptor de emergencia. El ejemplo didáctico de marcha atrás ante un borde no se reutilizará como política de seguridad.

## 8. Plan de construcción por puertas

| Puerta | Entregable verificable | Permite |
|---|---|---|
| D0: misión | Esta ficha revisada; plano de 4–6 plantas, estaciones, condiciones de luz y operador | Elegir etiquetas y puntos de foto. |
| D1: inventario | Serigrafía HAT, batería/fuente, conectores, cámara/cable, refrigeración, esquema de paro, presupuesto eléctrico | Decidir montaje y conexiones. |
| D2: sistema base | microSD con Rufus; primer arranque aislado sin HAT/actuadores y copia restaurable | Preparar entorno sin hardware de actuación. |
| D3: datos/app/RAG | Fichas, eventos y fotos manuales; app en Python; corpus curado; respuestas con citas y abstención; sin HAT | Probar misión sin robot en movimiento. |
| D4: percepción | Cámara fija identificada, tracción físicamente inhibida/desconectada; fotos repetidas, marcador, calidad y revisión | Captura manual/inmóvil, no ronda automática. |
| D5: seguridad de tracción | Solo con D1 cerrado; corte independiente, timeout, movimiento residual y fallos probados con ruedas elevadas | Aún no habilita por sí solo rondas reales; exige D6. |
| D6: integración | Visitas automáticas en ruta acotada, resultados, copias/restauración y registro de sesiones | Demostración completa. |

**Criterios medibles a fijar en D0–D2:** porcentaje de etiquetas correctas, proporción de fotos comparables, tasa de visitas completas, respuesta a obstáculos/fallos dentro de una distancia derivada del ensayo, citas que abren la evidencia correcta, abstenciones cuando falta contexto, tiempo de consulta, temperatura y autonomía medidas. Preparar también casos intencionadamente difíciles: dos plantas de la misma especie, cambio de macetas, riego no registrado, foto con sombras y sensor de zona desactualizado.

## 9. Decisiones pendientes que sí cambian el diseño

1. **Espacio:** dimensiones y suelo, iluminación, humedad/agua, bordes, acceso a Wi‑Fi, posición y altura de las macetas. Si la cámara del PiCar-X no puede ver la planta desde el suelo, hará falta rediseñar estaciones o soporte de cámara.
2. **Plantas:** ejemplares concretos y qué datos se anotarán de verdad; no llenar fichas con supuestos. Elegir especies manejables después de ver el espacio.
3. **Hardware:** inventario físico y revisión del Robot HAT; fuente/batería, cable de cámara, disipación y corte de actuación. Resolver 5 V/3 A frente a 5 V/5 A según placa real.
4. **Ubicación del generador RAG:** Pi o portátil local; elegir modelo/proveedor, conectividad permitida y política de datos después de una prueba con consultas reales.
5. **Arranque y operación:** confirmar definitivamente Raspberry Pi OS frente a Ubuntu; Rufus ya está elegido como herramienta de grabación. Determinar quién opera, quién valida observaciones y quién puede rearmar movimiento.

**Primera reunión útil:** dibujar el plano del espacio, elegir cuatro plantas y escribir para cada una qué dato aportará el robot y qué dato pondrá una persona. En paralelo, inventariar el HAT, la alimentación y la cámara sin conectar actuadores. Con eso ajustaremos ruta, contratos y diagramas a lo que existe, y luego sí crearemos el repositorio Python/Bash por etapas.

## Referencias técnicas para implementar después

- [SunFounder PiCar-X: kit, sensores y Python](https://docs.sunfounder.com/projects/picar-x-v20/en/latest/).
- [Raspberry Pi: software de cámara y Picamera2](https://www.raspberrypi.com/documentation/computers/camera_software.html).
- [Streamlit: aplicación desde un archivo Python](https://docs.streamlit.io/get-started/tutorials/create-an-app).
- [SQLite: búsqueda de texto FTS5](https://www.sqlite.org/fts5.html).
- Guía didáctica aportada por el equipo: `GuiaProyecto_Curso2627.pdf`, especialmente pp. 10–24 y 37–48; contrastar contra la revisión física del HAT.
