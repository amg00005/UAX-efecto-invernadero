> **Evidencia de la sesión 2026-10-27.** Informe de auditoría de solo lectura generado por agentes consultivos e integrado por el agente principal. Es una revisión, no una fuente de verdad: prevalecen `docs/CONTEXTO_Y_PUERTAS.md`, los esquemas corregidos y los ADR. Las fuentes web citadas las consultaron los agentes y no todas se reverificaron.

# Auditoría técnica de esquemas, diagramas y flujos — Robot de invernadero (PiCar-X + Pi 5)

- **Fecha:** 27-10-2026
- **Repositorio:** `amg00005/UAX-efecto-invernadero`, rama `docs/revision-esquemas-ecc` (2 commits por delante de `main`)
- **Modo:** solo lectura. No se ha modificado, instalado ni ejecutado nada en el repo, en la SD ni en el hardware.
- **No autoriza** ninguna compra, conexión, montaje ni movimiento.

**Método.** Los 13 SVG se analizaron con un parser y se renderizaron con Chrome headless a 1600×1000. Luego se revisaron como imagen. Revisores consultivos (máximo 3 a la vez, todos en solo lectura):

| Revisor | Perspectiva |
|---|---|
| `robotica-architecture` | Arquitectura y capacidad |
| `robotica-hardware` | Alimentación, térmica y compras |
| `robotica-safety-review` | Seguridad |
| `picarx-integration` | SDK y navegación |
| `plant-vision` | Visión e identidad |
| `greenhouse-app-data` | Datos y app |
| `greenhouse-rag` | RAG |

El agente principal integró los informes y verificó en el repo los hallazgos internos clave (láminas 01, 06, 09, 12 y 13; `INVENTARIO:44/47`; índice de ADR; `IDEAS_RAG:20`; `07:23`).

**Omisiones registradas:**
- No se usaron `planner` ni `architect`. La coordinación la hizo el agente principal y `robotica-architecture` cubrió la arquitectura. Se hizo así por eficiencia, a petición del usuario.
- La mayoría de revisores **no leyeron las skills**; lo indicaron ellos mismos. Solo se leyeron `robot-perception` y `eval-harness`, que aportaron poco.
- Las fuentes externas (§11) las consultaron los revisores. El agente principal no las volvió a descargar.

---

## 1. Resumen ejecutivo

**Estado general.** El paquete de esquemas es prudente y bien intencionado:
- Separa lo anunciado de lo verificado.
- Prohíbe inventar cifras.
- Distingue `STOP_REQUESTED`, `ACTUATION_INHIBITED`, `IMMOBILITY_VERIFIED` y `UNKNOWN`.
- Saca la red, el RAG y el disco del camino de parada.
- Separa la medida de zona de la medida de maceta.

Sin embargo, **los diagramas no reflejan fielmente los documentos**. Varias láminas tienen defectos de dibujo que **invierten o borran el sentido de los flujos**. Además, faltan mecanismos concretos justo donde el riesgo es mayor.

**Riesgos principales:**

1. **No existe un mecanismo de corte ni de caducidad independiente de Python. Solo existe como requisito.**
   - En la librería oficial `robot-hat`, ni `Motor` ni `PWM` tienen watchdog ni parada al salir; solo hay `stop()` explícito. Comprobado en v2.0 y 2.5.x.
   - Se **desconoce** si la HAT mantiene el último PWM cuando muere Python.
   - Bloquea D5 y D6.
2. **Al instanciar el SDK se actúa.**
   - `Picarx()` reinicia el MCU y mueve los tres servos: dirección, pan y tilt.
   - `fileDB` ejecuta `sudo chmod 777` y `sudo chown` sobre la configuración, que incluye el sentido de los motores.
   - Un «arranque inhibido» que cree el SDK no está inhibido.
3. **La máquina de estados no permite el paro físico desde cualquier estado.**
   - En `04` solo se llega a `PARO_FISICO` desde `FALLO_ENCLAVADO`.
   - En la lámina 06, el estado `MOVIMIENTO` no tiene salida de fallo y `REARME HUMANO` es un callejón sin salida.
4. **La revisión de la HAT es ambigua dentro del propio repo.**
   - `INVENTARIO:47` se inclina por V4.
   - `INVENTARIO:44` cita el botón **ZERO**, que según SunFounder es de V5 y V44+.
   - La librería aplica el modo de motor V4 por defecto a cualquier placa que no reconozca.
5. **Alimentación y batería.**
   - Por el header, la Pi 5 no negocia USB-PD.
   - La V4 da 5 V/3 A y la V5 da 5 V/5 A (fuente: SunFounder).
   - El ADR prohíbe cargar en el chasis, pero el único cargador documentado es la propia HAT.
   - Faltan en la lista de compra: fusible, contenedor para Li-ion y cargador externo.
6. **Navegación.**
   - El HC-SR04 exige un objeto de al menos 0,5 m² y plano.
   - Los grises dan falsos bordes.
   - No hay encoders.
   - No está definido cómo se detecta una estación.
   - Los ejemplos oficiales retroceden de forma automática.
7. **Datos y RAG.**
   - El nodo «normal o sin evidencia suficiente» de `02` convierte la falta de dato en normalidad.
   - Un sensor que deja de enviar no caduca su último valor.
   - Las «cinco preguntas de aceptación» del RAG no están escritas.
   - No hay modelo de alertas, ni entidades Sensor/Zone/Operator, ni ADR de autenticación.

**Veredicto de puertas, solo sobre el diseño documental.** Ningún APTO autoriza energizar ni mover.

| Puerta | Veredicto | Condición |
|---|---|---|
| D0 | APTO para seguir diseñando | Falta el plano con exclusiones. |
| D1 | **BLOQUEA** | HAT sin identificar, corte sin definir, contradicción de secuencia (§7). |
| D2 | APTO | |
| D3 | APTO | Faltan ADR de stack, SQLite y acceso. |
| D4 | APTO con condición | La cámara debe quedar fijada mecánicamente. |
| D5 | **BLOQUEA** | |
| D6 | **BLOQUEA** | |
| Movimiento | **BLOQUEADO** | |

---

## 2. Base de hechos, decisiones, propuestas y desconocidos

### Hechos observados o confirmados

- **Hardware en fotos.**
  - Hay cajas de PiCar-X, de Raspberry Pi 5 16 GB y de microSD Kingston de 64 GB (`CONTEXTO:5-6`).
  - Las fotos **no** confirman el contenido, el montaje ni el arranque.
- **Estado del repo.**
  - No contiene código de producto `.py` ni `.sh`. El único `.sh` es `herramientas/agentes_ecc/install.sh`.
  - Los 13 SVG son XML válido de 1600×1000, con `<title>` y `<desc>`. No tienen `lang`.
- **Librería SunFounder** (código; la revisión instalada es desconocida):
  - `Picarx.__init__` ejecuta `reset_mcu()` y fija los ángulos de los tres servos (picar-x 2.1.x y v2.0).
  - `Motor` no tiene `atexit` ni watchdog.
  - `fileDB` usa `sudo chmod/chown` mediante `os.popen`.
  - `get_cliff_status` marca borde si cualquier canal queda por debajo de la referencia.
  - El ultrasonido devuelve los centinelas `-1` y `-2`.
- **Ejemplos oficiales** (`python_cliff`, `python_line_track`): retroceden de forma automática.
- **Documentación oficial:**

| Fuente | Dato |
|---|---|
| Raspberry Pi 5 | 5 V/5 A recomendado y 3 A mínimo |
| Raspberry Pi 5, USB | 600 mA con fuente de 3 A; 1,6 A con fuente de 5 A |
| Raspberry Pi 5, ventilador | Comparte el límite de corriente USB |
| Raspberry Pi 5, temperatura | Throttling entre 80 y 85 °C |
| Raspberry Pi 5, cámara | Conector de 22 pines |
| SunFounder HAT V4 | Salida 5 V/3 A, 2 motores |
| SunFounder HAT V5 | Salida 5 V/5 A, 4 motores, botón ZERO |
| SunFounder HC-SR04 | Objeto de al menos 0,5 m², plano |
| SunFounder, cámara del kit | OV5647 |

### Decisiones ya tomadas

- Python y Bash sin ROS (`AGENTS.md`).
- Rufus con Raspberry Pi OS de 64 bits con escritorio (ADR 0001, «aceptada, pendiente de validar»).
- Agentes y skills dentro del repo (ADR 0002).
- `CONTEXTO_Y_PUERTAS.md` es el documento canónico de estado y puertas.
- Movimiento bloqueado (`07:44`).
- La separación de dominios térmicos y el no cargar en el chasis (ADR-D1-001, «adoptada para D0–D1»).

### Propuestas

Todo lo siguiente es propuesta, no decisión ni implementación:
- Los módulos `app/api.py`, `robotd`, `mission/runner.py` y demás.
- Los scripts `00…08_*.sh`.
- SQLite + FTS.
- La máquina de estados de `04`.
- El sensor SHT31/35.
- ToF y bumper.
- Una app de proceso único.
- Monitorización ambiental (ADR 0003, «propuesta»).

### Supuestos no verificados

- Que la HAT es V4 (`INVENTARIO:47`).
- Que el kit incluye el cable FPC para la Pi 5.
- Que la cámara es la OV5647 de la documentación.
- Que Trixie es compatible con el instalador de SunFounder.
- Que existe un sensor ambiental de zona fijo o montado (sin decidir).

### Desconocidos que requieren inspección, fuente o ensayo

| Tipo | Elementos |
|---|---|
| Identificación de piezas | Revisión y firmware de la HAT; pack y celdas; cargador y fuente; módulo y cable de cámara; refrigeración; clase real de la SD (U1 o U3) |
| Comportamiento | Qué hace la HAT si muere el host; estado de las salidas al encender |
| Mecanismos sin definir | Topología del corte; realimentación de inmovilidad; método de detección de estación |
| Medidas pendientes | Cobertura real del ultrasonido; comportamiento de los grises en el suelo real; distancia de frenado en suelo seco y mojado; dimensiones del recinto |
| Configuración | Edad máxima de cada variable; reloj RTC |

---

## 3. Tabla de auditoría por archivo

Severidad: **B** = bloqueante, **A** = alta, **M** = media, **Bj** = baja. Las referencias son `archivo:línea`.

| Archivo | Hallazgos principales | Sev. | Evidencia | Acción recomendada |
|---|---|---|---|---|
| `esquemas/README.md` | Correcto como índice y leyenda. La leyenda (Foto/Anunciado/Propuesto/Pendiente/Bloqueado) **no se aplica de forma uniforme**: 12 de 13 láminas no tienen leyenda. Dice «separación de control» para la lámina 01, que no la dibuja. | M | README:47-53; lámina 01 | Leyenda común a todas las láminas; revisar las descripciones del índice |
| `00-mision-y-alcance.md` | Bien acotado. «La ronda puede avanzar con autonomía» (00:11) se puede leer más allá de «supervisión». La sugerencia de especie está condicionada a validación (00:34) y luego se usa sin esa condición en 03. | Bj | 00:11, 00:34 | Matizar «autonomía»; unificar la condición de la especie |
| `01-arquitectura-y-capacidad-pi.md` | El mermaid es el mejor diagrama de arquitectura del repo, pero la lámina 01 no lo refleja. La lista de `.sh` contradice a 08, COMANDOS y la lámina 11. `01_sensors_check` necesitaría la HAT en D3. «RAG/FTS adecuado» frente a la lámina 07, que lo pone como condicional. Capas `vision`/`risk`/`data`/`rag` frente a 05 y 08. Falta tabla de parámetros pendientes, usuarios/grupos y prioridades. | A | 01:61-62; 01:50-59 | Hacer canónicos los nombres de 08; añadir tabla de parámetros con valor PENDIENTE |
| `02-sensores-alertas-y-compras.md` | El nodo «Estado normal **o sin evidencia suficiente**» convierte la ausencia en normalidad. La caducidad solo se evalúa al llegar una lectura (sensor mudo). Propone I²C/SHT3x mientras pide no asumir interfaz. No decide si el sensor va fijo o en el robot. La lista de compras omite fusible, cargador, contenedor Li-ion y medidores. | A | 02:48; 02:41-42; 02:12; 02:23-35 | Tres salidas (NORMAL/INSUFICIENTE/UNKNOWN); frescura calculada al mostrar; ampliar la lista (§8) |
| `03-flujo-de-visita-vision-y-rag.md` | Buen contrato de conclusión. La sugerencia de especie aparece en D4 sin validación. Contrato de identidad incompleto: etiqueta ilegible, varios marcadores, asignación vigente que no cuadra. Falta rama de calidad insuficiente y repetición de toma. La causalidad solo se regula con un ejemplo. La abstención no tiene motivos tipificados. | A | 03:18, 03:41, 03:53-58 | Tabla de resolución de identidad; enumeración de motivos de abstención; salida estructurada observado/medido/hipótesis/falta |
| `04-estados-y-navegacion-acotada.md` | `PARO_FISICO` solo se alcanza desde `FALLO_ENCLAVADO`. Los estados de evidencia de parada están solo en prosa, no como estados ni guardas. `ESPERA_OPERADOR→TRAMO` se salta PRECHECK. No hay tope por segmento si no se detecta la estación. Detección de estación sin definir. Sin batería baja ni subtensión. | **B** (D5) | 04:9-23, 04:26-30 | Añadir «cualquier estado → PARO_FISICO», guardas de evidencia y tope por segmento; ADR de método de estación |
| `05-datos-app-y-servicios.md` | Faltan las entidades Sensor, Calibration, Zone/Location, Station, Operator y Correction. La tabla no recoge `origin` ni el enum de calidad de 08. `Plant` no tiene `species_id`. Alertas sin máquina de estados ni distinción planta/zona/sistema. `SourceDocument`/`Answer` no son reproducibles (sin chunk, hash, versión de corpus ni ids recuperados). Medidas de zona no vinculables a una planta. Sin autenticación, retención ni privacidad. | A | 05:5-18, 05:15-17, 05:22-24 | Alinear con el contrato de 08 (canónico); ADR de acceso y retención; modelo de alertas |
| `06-presupuesto-electrico-termico-y-espacio.md` | Prudente: no da cifras y advierte de no alimentar a la vez. El árbol tiene una sola raíz «Fuente/batería» y sugiere un único origen. Faltan los dominios térmicos ambiente y cámara. No cita las fuentes concretas de la discrepancia de tensiones (7-12 V frente a 6,0-8,4 V). No menciona que por el header no hay negociación PD. Falta la distancia de frenado según el estado del suelo. | A | 06:8-29, 06:33-38, 06:60 | Dos rutas de alimentación por modo de prueba; añadir zonas ambiente y cámara; citar las 3 fuentes |
| `07-puertas-y-pruebas-de-aceptacion.md` | D5 acepta «realimentación/**criterio** de parada»: un criterio puede sustituir a la realimentación. No dice quién firma cada puerta ni con qué registro. Pide «odometría» sin encoders. Califica la app y SQLite de «viable» antes de cualquier benchmark. Las cinco preguntas RAG no existen. | A | 07:12, 07:23, 07:33, 07:40 | Exigir medio independiente o UNKNOWN; firmante y artefacto por puerta; redactar las preguntas en D0 |
| `08-procesos-python-bash.md` | El documento más completo, y debería ser el canónico para nombres y contratos. Aun así: «un solo dueño» no define el mecanismo (lock, usuario, systemd, lock obsoleto, acceso directo al bus). No advierte de que instanciar el SDK actúa. `robotd` como único importador choca con `vilib` y con los sensores de chasis que `sensing` querría leer en D3. Faltan prioridades y OOM. Faltan ADR de SQLite (WAL/synchronous, backup API). Falta `boot_id` y estado de sincronización horaria. | **B** (D5) | 08:17-27, 08:43-46, 08:86-100, 08:114 | ADR de procesos, usuarios y permisos; adaptador que no instancia `Picarx()`; ADR de SQLite y copias |
| `lamina-01-arquitectura.svg` | La fila superior Kit→Computación→Sensores→Persona no representa ningún flujo. Los conectores inferiores no tienen punta (path multi-M con `marker-end`). No dibuja control, HAT ni corte, aunque el mermaid de 01 sí. App→RAG tiene el sentido invertido respecto al mermaid. «Reglas y misión» mezcla D3 con D5. | A | lamina-01:11-18; PNG | Redibujar desde el mermaid de 01 |
| `lamina-02-sensores-alertas.svg` | Líneas que terminan en el vacío. Los conectores kit→compra sugieren que el ultrasonido alimenta T/HR. Puntas invisibles. Falta la rama inválido→desconocido. Regla «especie + fase» frente a regla de zona. | M | lamina-02:9; PNG | Converger en «Validar»; dibujar la rama de fallo |
| `lamina-03-flujo-inspeccion.svg` | Empieza en «vehículo detenido» (D5/D6) sin etiqueta de fase y sin camino D4 manual. «Identidad dudosa → revisión» acaba sin salida. Flecha invertida App→Contexto que tapa texto. «Especie visual» es un callejón sin salida. Faltan flechas por el defecto de `marker-end`. | A | lamina-03:5,10,11,16; PNG | Entrada D4, ramas REVIEW y calidad, flechas hacia la App |
| `lamina-04-ruta-y-seguridad.svg` | Cono de ultrasonido de unos ±13° sin fuente (supuesto). Estaciones en esquinas de 90°, aunque SunFounder pide «not too curved». Falta la rama «sin estación → seguir» y las de timeout/energía/temperatura/proceso. «Actuación deshabilitada» afirma una inhibición no demostrada. | M | lamina-04:9-18 | Cono marcado como no medido; estaciones en recta; STOP solicitado/UNKNOWN |
| `lamina-05-app-y-datos.svg` | Muestra el flujo RAG, no la app ni el expediente. La flecha CONSULTA cruza el rombo. Dos puntas enfrentadas hacen ambiguo el sentido. «Operador» no existe en el modelo de datos. | M | lamina-05:11,15 | Redibujar con pantallas y entidades, o renombrar a «Consulta RAG» |
| `lamina-06-estados-seguros.svg` | **`MOVIMIENTO` no tiene salida de fallo**; el «cualquier fallo» sale de ESPERA SEGURA. `REARME HUMANO` no tiene destino. Faltan UNKNOWN y PARO FÍSICO. Los nombres no coinciden con 04 ni con 08. «Motores deshabilitados» al arrancar sin mecanismo. | **B** | lamina-06 (PNG verificado) | Redibujar desde 04 corregido |
| `lamina-07-capacidad-pi.svg` | Texto que se sale de la caja («…confirmado»). «RAG local ligero» como condicional frente a 01. No separa la detección puntual de la continua. | Bj | PNG | Separar FTS (viable) de generación (condicional) |
| `lamina-08-potencia-y-termica.svg` | Batería y USB-C de la Pi convergen en una sola caja «PI 5 + ROBOT HAT», lo que sugiere alimentación simultánea, que 06:24 prohíbe. «4 ZONAS»: faltan ambiente y cámara. Texto que se desborda. | A | lamina-08:5-11 | Cajas separadas; una ruta por modo de prueba |
| `lamina-09-componentes-python.svg` | El trazo `deny` sin `fill:none` sale como un **triángulo negro**. Texto superpuesto sobre `mission/runner.py`. **`runner` va directo a `vendor_hat`, saltándose `safety`**. Flecha que termina fuera de la caja. Faltan `rag/answer`, `image_store`, `ops/health` y los adaptadores de cámara y sensores. `capture_job` aparece en D3 cuando es D4. | A | lamina-09:3,12,17,18 (PNG verificado) | Un solo camino al HAT a través de `safety`; corregir el SVG |
| `lamina-10-ciclos-python.svg` | Faltan los ciclos 1 (arranque), 4 (RAG) y 6 (fallo). Sin retorno al temporizador. UNKNOWN y «Nuevo permiso» son callejones sin salida. «Leer con timeout» no tiene rama de fallo. «STOP + ENCLAVAR (inmediato)» contradice que STOP≠parada. «Guardar muestra válida» sugiere que se descartan las inválidas. | A | lamina-10:6-10 | Añadir ciclos y retornos; persistir toda lectura con su calidad |
| `lamina-11-ciclo-bash-y-puertas.svg` | La cadena 03→04→05→07 sugiere tres demonios y que la copia depende del RAG. «SIGTERM deja INHIBITED» se presenta como garantía, pero no cubre SIGKILL, congelación ni corte de alimentación. | M | lamina-11:6,8 | Quitar la cadena; reformular «SIGTERM → STOP solicitado (mejor esfuerzo)» |
| `lamina-12-secuencia-visita.svg` | Rotula «D4 · **HOY**» cuando la fase es D0/D1. «Captura opcional» **sigue a STOP_REQUESTED**, mientras 03 y 08 exigen parada evidenciada. STOP_REQUESTED aparece en verde (color de «ok»). La flecha Repository→Pregunta sugiere que la captura dispara el RAG. Sin leyenda. Identidad sin doble fuente. | A | PNG verificado | «D4 (futuro)»; la captura solo tras evidencia o UNKNOWN; quitar la flecha causal |
| `lamina-13-parada-y-evidencia.svg` | Buena idea: dos caminos. Pero el camino software llega a «PARADA EVIDENCIADA» **sin pasar por la verificación de inmovilidad**. El corte físico aparece con trazo discontinuo (parece opcional). El disparador «intrusión» no tiene sensor. **El pie muestra sintaxis Markdown cruda `[04](04-…md)`**. | A | PNG verificado | Que ambos caminos converjan en «¿inmovilidad?»; corte en trazo continuo; texto plano en el pie |
| `docs/CONTEXTO_Y_PUERTAS.md` | Canónico y correcto. D5 «solo tras cerrar D1» choca con ADR-D1-001:61, que pone la prueba de paro con ruedas elevadas para **cerrar D1**: se energizarían motores antes de D2. No dice quién firma cada puerta. | A | CONTEXTO:24-28; ADR-D1-001:61 | Mover la prueba de paro a D5 o crear un D1b explícito |
| `docs/decisiones/*` y `README` | El índice solo lista 0001 y 0002; faltan 0003 y ADR-D1-001. ADR-D1-001 rompe la convención `NNNN` y usa el estado «adoptada», que no está en la plantilla. ADR-D1-001 cita la ficha DS-4; la vigente es DS-6. | Bj | decisiones/README:26-29 | Actualizar índice, nombre y cita |
| `docs/Diseno_Proyecto_Robotica_Invernadero.md` | Es un antecedente; no prevalece (CONTEXTO:32). Contiene: `04_run_app.sh = streamlit` (l.140), contradiciendo su l.38; RAG como proceso separado (l.47) frente a módulo (08:91); `robot/control.py` con otros estados; preflight que detecta la HAT; venv dado por hecho. | M | Diseno:38,47,61,121,136,140 | Marcar como histórico o alinear |
| `docs/AGENTES_Y_SKILLS.md`, `Repositorios…md` | Presentan uv, FastAPI+Jinja2/HTMX, Alembic, sqlite-vec/LanceDB e `i2cdetect 0x14` como si estuvieran decididos. «Streamlit primero, FastAPI después». | M | AGENTES:58,81,86-88; Repositorios:43 | Marcarlos como candidatos; ADR de stack |
| `IDEAS_RAG.md` | Documento genérico («caja azul»). Permite que el RAG proponga visitas al planificador, lo que choca con 08:68 y la lámina 12. | M | IDEAS:20 (verificado) | Marcarlo como histórico o eliminar esa vía |
| `INVENTARIO_FOTOS_2026-10-22.md` | Contradicción V4/V5 (l.44 ZERO frente a l.47). Por lo demás, buen inventario de pendientes. | A | INVENTARIO:44,47 (verificado) | Revisión PENDIENTE con los dos indicios |
| `docs/COMANDOS_DEL_PROYECTO.md`, `Guia_Paso_01…` | Tratan los instaladores como revisables (correcto). Faltan sus efectos concretos: `install.py` como root, `pip --break-system-packages`, `raspi-config`, dtoverlays, voice-assistant sin versión fijada, `i2samp.sh`. Las cifras de la Pi 5 son correctas. | M | COMANDOS:82-98 | Lista de revisión con commit fijado y diff de `/boot/firmware` |

---

## 4. Arquitectura y límites técnicos (Pi 5 / PiCar-X)

### Qué se puede afirmar con fuente

- La Pi 5 tiene un BCM2712 de 4 núcleos A76 a 2,4 GHz.
- Pide 5 V/5 A y negocia USB-PD por el USB-C.
- Con una fuente de 3 A, el USB queda limitado a 600 mA.
- El ventilador comparte el límite de corriente USB.
- Hace throttling entre 80 y 85 °C.
- `vcgencmd get_throttled` expone la subtensión y el throttling.
- SQLite admite un solo escritor. En WAL con `synchronous=NORMAL` se pueden perder las últimas transacciones tras un corte de corriente (sqlite.org/wal.html).

### Qué **no** se puede afirmar todavía

Que la Pi soporte a la vez la app, la captura, el FTS y una generación local, con margen térmico y de latencia. **16 GB no es un dato de rendimiento.**

### Benchmarks recomendados (no ejecutados; todos los criterios están PENDIENTES)

| ID | Prueba | Qué medir |
|---|---|---|
| B1 | Carga térmica sostenida con la carga prevista | `measure_temp`, `measure_temp pmic`, `get_throttled`, frecuencia. Criterio: ningún bit de throttling activo. |
| B2 | MicroSD en una tarjeta de pruebas | Latencia p50/p99 de commit según modo de SQLite, fsync de foto, MB por foto y por día, espacio proyectado |
| B3 | Bucle periódico | Jitter con y sin visión, RAG y copia en marcha |
| B4 | Cámara | Tiempo de captura, RAM, apertura desde dos procesos |
| B5 | RAG | FTS5 con el corpus real; para un LLM local, tokens/s, RAM pico y temperatura |
| B6 | Memoria | RSS por proceso y qué proceso elige el OOM killer |
| B7 | Recuperación | `kill -9` y corte de corriente durante escrituras; `integrity_check` y huérfanos; vuelta a INHIBITED |
| B8 | Copia | Copia en caliente y restauración en otro destino, con verificación de hashes |

### Límites del PiCar-X

| Componente | Límite |
|---|---|
| Ultrasonido | Solo objetos planos de al menos 0,5 m². Haz no especificado. No cubre laterales ni objetos bajos. Bloquea varios cientos de ms (estimado a partir del código, sin medir). |
| Grises | No es un detector de borde validado. Umbral de borde 500 frente a 200 según el archivo. Sensible a sustrato, humedad, luz y cinta. |
| Tracción | Motores TT **sin encoders**: no hay odometría, solo tiempo × PWM. |
| Giro | Dirección Ackermann: no gira sobre sí mismo y pide curvas suaves. |
| Suelo | Frenado y patinaje desconocidos en suelo mojado. |
| Cámara | Va sobre el pan/tilt, así que no queda fija en D4 sin fijación mecánica. |

### Separación entre control y tareas lentas

Es correcta como principio (08:77). Le falta mecanismo:
- Usuario de servicio para `robotd` en los grupos i2c/gpio; la app en otro usuario sin esos grupos.
- Lock exclusivo con tratamiento del lock obsoleto.
- `Restart=` que no reanude ninguna misión.
- `nice`/`CPUQuota` y `OOMScoreAdjust`.

Además, en una app de un solo proceso, una lectura I²C colgada no se interrumpe con un timeout de Python. Necesita un supervisor fuera de ese hilo.

---

## 5. Peligros y fallos (prioridad: lesión > daño > batería/calor > movimiento no deseado)

| # | Causa | Efecto | Detección | Estado seguro | Evidencia necesaria |
|---|---|---|---|---|---|
| P1 | Python muere o se congela en TRAMO | El PWM puede persistir y el robot sigue sin control | Watchdog **externo** al SO | Corte de actuación; inmovilidad UNKNOWN | Ruedas elevadas: SIGKILL/SIGSTOP, tiempo hasta el corte y giro residual |
| P2 | Se instancia `Picarx()` o se reinicia `robotd` | Reset del MCU y servos en movimiento (dirección y pan/tilt) | Revisar el código y la unidad; registro de pose | No instanciar al arrancar; HAT sin alimentar fuera de D5 | Banco D5 con analizador lógico |
| P3 | Reinicio o subtensión de la Pi por picos de motor | Estado de la HAT desconocido; posible reanudación | Bits de `get_throttled`; arranque inhibido | INHIBIDO + corte externo | Ciclos de encendido con la HAT energizada |
| P4 | HAT mal identificada (V4 frente a V5) | Modo de motor equivocado; tracción imprevisible | `identify()` comparado con la serigrafía | `ActuationBlocked` | Foto de la serigrafía y lectura de `/proc/device-tree/hat` |
| P5 | Obstáculo bajo, lateral o no plano (hoja, pierna, manguera) | Colisión, lesión, daño a la planta | HC-SR04 insuficiente | Parada y registro, **sin esquivar** | Matriz de obstáculos representativos con distancias medidas |
| P6 | Borde, desnivel o agua | Caída o cortocircuito | Los grises no sirven como detector de borde | Exclusión física | Plano D0 con barreras |
| P7 | Falso borde o línea perdida y se copian los ejemplos oficiales | Marcha atrás automática sin cobertura trasera | Prueba estática que prohíba `backward(` | STOP enclavado | Revisión de código y matriz de lecturas de grises |
| P8 | Suelo mojado | Frenado más largo, patinaje | Ninguna | Velocidad derivada del peor caso | Frenado medido en suelo seco y mojado |
| P9 | Estación no detectada | Recorrido sin límite | Tope por segmento independiente | Parada enclavada | Ensayo con la marca retirada |
| P10 | Pack Li-ion 2S en un ambiente cálido y húmedo, o cargado en el chasis | Degradación, cortocircuito, embalamiento térmico | Inspección, temperatura externa, olor, hinchazón | Desconectar; guardar seco y fresco | Etiqueta de las celdas; cargador externo o procedimiento supervisado |
| P11 | USB-C de la Pi y XH/header conectados a la vez | Retroalimentación entre fuentes | No detectable por software | No conectar ambos | Esquema de la revisión real |
| P12 | DC-DC de la HAT por térmica (70–80 °C en V4) | La Pi se apaga sin aviso | Corte abrupto | INHIBIDO | Temperatura del regulador medida |
| P13 | Dos dueños de la HAT o lock obsoleto | Órdenes en conflicto | Lock e identidad del proceso | El segundo sale sin tocar el bus | Prueba con dos instancias y con `kill -9` |
| P14 | Configuración `/opt/picar-x` con permisos 777 | Sentido de motores o calibración alterados | Hash de la configuración en preflight | Configuración propia de solo lectura | Revisión con hash |
| P15 | Calibración oficial (`cali_servo_motor`, `cali_grayscale`) | Movimiento de motores sin ruedas elevadas; el coche se coloca «over a cliff edge» | Procedimiento | Solo en D5, suspendido | Checklist de banco |

---

## 6. Auditoría de flujos completos

- **Arranque.**
  - Documentado en 08:50 y en la lámina 06.
  - Problema: «motores deshabilitados» no tiene mecanismo y el SDK actúa al instanciarse (P2).
  - Falta en la lámina 10.
  - La hora UTC tras arrancar sin red no es fiable: hace falta `time_sync_state` y `boot_id`.
- **Sensado.**
  - Callejón: un sensor que deja de enviar no genera evento, así que el último valor sigue «vigente».
  - Bucle no cerrado: la lámina 10 no vuelve al temporizador.
  - El nodo «normal o insuficiente» de 02 mezcla dos cosas distintas.
  - No se define una alerta de sistema por sensor caído.
- **Captura y visita.**
  - D4 manual (03 y 08) frente a la lámina 03, que empieza en el vehículo detenido.
  - La lámina 12 captura tras STOP_REQUESTED.
  - Faltan las ramas de calidad insuficiente, cámara no disponible y timeout (`CAPTURE_FAILED`).
  - «Identidad dudosa → revisión» no tiene salida.
  - Ni la cámara ni el pan/tilt quedan fijos.
- **App y datos.**
  - No hay flujo para resolver las visitas o imágenes sin atribuir (cola REVIEW).
  - Correcciones sin entidad propia.
  - Autenticación aplazada.
  - Retención y cuota sin definir.
- **Alertas.**
  - Sin estados (abierta/reconocida/cerrada/caducada), sin deduplicación ni histéresis.
  - No distingue alertas de planta, zona y sistema.
- **RAG.**
  - El filtro por `plant_id` está declarado, pero no como filtro SQL previo a la puntuación.
  - Las medidas de zona no se pueden vincular a una planta.
  - Las consultas de varias plantas son contradictorias entre documentos.
  - Se valida que la cita exista, pero no que respalde la frase.
  - Faltan los motivos de abstención.
  - Falta el ADR de egreso si se usa portátil o nube.
  - IDEAS:20 deja que el RAG proponga visitas.
- **Navegación.**
  - No está definido cómo se detecta una estación.
  - No hay tope por segmento.
  - `ESPERA_OPERADOR→TRAMO` se salta el precheck.
  - Sin odometría.
- **Parada.**
  - En 04, el paro físico no se alcanza desde cualquier estado.
  - En la lámina 13, el camino software llega a «parada evidenciada» sin verificar la inmovilidad.
  - En 07:12, «criterio» puede sustituir a la realimentación.
- **Fallo y recuperación.**
  - El destino del rearme es distinto en cada sitio: PRECHECK (04:21), INHIBIDO (04:23), INHIBITED (08:74) y ninguno en la lámina 06.
  - La recuperación tras un corte de corriente con un commit o una foto a medias no está definida: falta conciliar huérfanos y marcar la visita como incompleta.

---

## 7. Matriz de contradicciones

Jerarquía canónica según el repo:
1. `CONTEXTO_Y_PUERTAS.md` para estado y puertas (CONTEXTO:32).
2. La documentación oficial de SunFounder y Raspberry Pi para el hardware real (CONTEXTO:36).
3. Entre los esquemas, se propone `08` como canónico para nombres y contratos, porque es el más detallado y al que remite el README.
4. `Diseno_…` es un antecedente y no prevalece.

| Tema | Lado A | Lado B | Canónico / resolución |
|---|---|---|---|
| Secuencia de la prueba de paro | ADR-D1-001:61 (para cerrar D1) | CONTEXTO:24,27; 07:12 (D2 sin HAT; D5 tras D1) | **CONTEXTO**. Mover la prueba a D5. |
| Paro físico | ADR-D1-001:32-35; lámina 13 (siempre disponible) | 04:22 (solo desde FALLO_ENCLAVADO) | ADR y lámina 13. Corregir 04. |
| Destino del rearme | 04:21 PRECHECK; 04:23 INHIBIDO | 08:74 INHIBITED; lámina 06 sin destino | 08. Unificar en INHIBITED → precheck. |
| Nombres de estado | 04 (español) | 08 (inglés); lámina 06 (otros); Diseno:121 | Elegir un único vocabulario (08). |
| Criterio de D5 | 07:12 «criterio» | 07:49-51; CONTEXTO:30 (realimentación o UNKNOWN) | CONTEXTO. |
| Fase actual | Lámina 12 «D4 · HOY» | CONTEXTO y AGENTS (diseño e inventario) | CONTEXTO. |
| Captura tras parada | Lámina 12 (tras STOP_REQUESTED) | 03:28; 08:15 (parada evidenciada) | 03 y 08. |
| Scripts `.sh` | 01:61-62 | 08:86-95; COMANDOS:82-85; lámina 11 | 08 y COMANDOS. |
| Módulos | 01 (capas), 05 (servicios) | 08 (rutas); lámina 09; Diseno:105 | 08. |
| RAG proceso o módulo | Diseno:47 (separado) | 08:91 (módulo) | 08 (pendiente de ADR). |
| Stack de la app | Diseno:140 Streamlit; Repositorios:43; AGENTES:86 FastAPI/HTMX | Diseno:38; 05:22 (sin decidir) | **Sin decidir** (05). |
| Preflight | Diseno:136 (detecta la HAT) | 08:86 (sin SDK); D2 sin HAT | 08. |
| venv | Diseno:33 | 08:100 «no asumir» | 08. |
| Revisión de la HAT | INVENTARIO:47 (V4) | INVENTARIO:44 (botón ZERO → V5/V44+) | **PENDIENTE** (inspección). |
| Tensión de entrada de la HAT | SunFounder PiCar-X «7-12V» | Fichas V4 y V5 «6,0–8,4 V» | Ficha de la revisión real. |
| Carga | FAQ PiCar-X 5 V/2 A | Ficha V5 5 V/3 A, 15 W | Según la revisión. |
| Alimentación simultánea | 06:24 (prohibida) | Lámina 08 (convergen en una caja) | 06. |
| Especie sugerida | 00:34 (solo validada) | 03:18; lámina 03 (siempre) | 00. |
| Comienzo del flujo de inspección | Lámina 03 (vehículo detenido) | 03:16; lámina 12 (D4 manual) | 03. |
| Odometría | 07:40 | INVENTARIO:42 (sin encoders) | INVENTARIO. |
| RAG y visitas | IDEAS:20 (propone visitas) | 08:68; lámina 12 | 08. |
| Consulta de varias plantas | Diseno:177,182 | 08:64 (`plant_id` obligatorio) | 08 (pendiente de ADR). |
| SIGTERM | Lámina 11 (garantía) | CONTEXTO:30 (Python no garantiza la parada) | CONTEXTO. |
| Campos de exposición | 05:12 | Diseno:164; AGENTES:80 | Pendiente de contrato `CaptureSettings`. |

---

## 8. Correcciones propuestas a los esquemas (para una segunda tarea, pendiente de aprobación)

### 8.1 Bloqueantes de seguridad

1. **04 y lámina 06: estados.**
   - Transición «cualquier estado → PARO_FISICO».
   - Guardas `ACTUATION_INHIBITED` e `IMMOBILITY_VERIFIED`/`UNKNOWN` antes de PRECHECK y de capturar.
   - Salida de fallo desde `MOVIMIENTO`/`TRAMO` y destino del rearme (INHIBITED → precheck).
   - `ESPERA_OPERADOR→TRAMO` debe pasar por un precheck reducido.
   - Tope por segmento independiente.
   - Batería baja y subtensión.
2. **Lámina 13.**
   - Que el camino software no concluya «parada evidenciada» sin la verificación de inmovilidad.
   - Corte físico en trazo continuo.
3. **Lámina 12.**
   - «D4 (futuro)».
   - La captura solo tras la evidencia definida; si no la hay, UNKNOWN.
   - STOP_REQUESTED fuera del color «ok».
4. **07:12.** Sustituir «criterio» por «realimentación independiente validada o UNKNOWN con restricciones de D6». Añadir firmante y artefacto por puerta.
5. **ADR-D1-001:61 y CONTEXTO.** Resolver la secuencia de la prueba de paro.
6. **08, contrato del adaptador.**
   - No instanciar `Picarx()`, no `reset_mcu` ni ángulos al iniciar, no `fileDB`, no `backward`.
   - `identify()` que falle ante una revisión ambigua.
   - Centinelas del ultrasonido como INVALID.
   - Grises con `edge_hint=UNVALIDATED`.
   - Usuario, grupos y lock de `robotd`.
7. **Lámina 11.** «SIGTERM → STOP solicitado (mejor esfuerzo)».
8. **02 y 06, compras de seguridad** (clasificación, nada autorizado):

| Clase | Elementos |
|---|---|
| Imprescindible para seguridad | Corte físico de la actuación; fusible o protección de línea; cargador 2S externo con equilibrado, o procedimiento supervisado; contenedor para Li-ion; medidor de tensión y corriente; termómetro externo; Active Cooler o disipador antes de carga sostenida; fuente USB-C de 27 W si la actual no lo acredita |
| Necesario para la misión | Sensor T/HR con escudo; sensor de lux; segunda microSD y medio de copia; ToF o bumper si en D6 se mide un hueco |
| Mejora opcional | Sensor PAR; sensor de sustrato; encoders |
| No justificado en V1 | Temperatura de hoja o de sustrato; audio (`i2samp.sh`) |

### 8.2 Importantes de arquitectura

9. Declarar **08 como canónico** para nombres. Alinear 01 (scripts y capas), 05 (tabla de entidades) y la lámina 09. Marcar `Diseno_…` e `IDEAS_RAG.md` como históricos o alinearlos.
10. **05, modelo de datos.**
    - Entidades Sensor, Calibration, Zone/Location, Station, Operator y Correction (`supersedes`).
    - `species_id` y `origin`.
    - `boot_id` y `time_sync_state`.
    - Alertas con estados, `alert_kind` (planta/zona/sistema), deduplicación y acuse.
    - Cola REVIEW.
11. **02.** Tres salidas (NORMAL/INSUFICIENTE/UNKNOWN). Frescura calculada al mostrar y alerta por sensor mudo. Decidir si el sensor va fijo o en el robot.
12. **03.**
    - Tabla de resolución de identidad con `identity_source`.
    - Rama de calidad insuficiente y repetición de toma.
    - Contrato `CaptureSettings` (exposición, ganancia, balance de blancos, pose del pan/tilt, carta de gris, versión del perfil de comparabilidad).
    - Sugerencia de especie desactivada hasta tener el dataset.
13. **RAG.**
    - Filtro SQL por `plant_id` antes del FTS.
    - Vínculo zona→planta.
    - `chunk_id`, `content_hash`, `corpus_version` y `retrieved_ids`.
    - Motivos de abstención tipificados.
    - Salida estructurada observado/medido/hipótesis/falta.
    - Responsable del corpus.
    - Redactar las 5 preguntas y los 14 casos mínimos (informe RAG) **antes** de implementar.
14. **ADR nuevos:**
    - Procesos, usuarios y permisos.
    - Stack de la app y entorno Python.
    - SQLite (modo de diario, `synchronous`, orden «fsync de la foto → commit») y copias (backup API o `VACUUM INTO`).
    - Acceso y autenticación.
    - Retención, privacidad y EXIF.
    - Egreso de datos del RAG.
    - Método de detección de estación.
    - Exclusión de `i2samp.sh` y lista de revisión del instalador.
15. **Índice de ADR:** añadir 0003 y ADR-D1-001, normalizar el nombre y actualizar la cita DS-4 → DS-6.
16. **06 y lámina 08:** dos rutas de alimentación por modo de prueba; zonas térmicas ambiente y cámara; citar las 3 fuentes de tensión; mencionar la falta de PD por el header.
17. **07:** quitar «odometría» o declarar los encoders como pendientes; matizar «viable» como «viable en principio, pendiente de B1/B2».

### 8.3 Mejoras visuales

18. **Flechas:** un `<path>` por flecha. Hoy los paths con varios `M` y un solo `marker-end` borran las puntas en las láminas 01, 02, 03 y 09.
19. **Lámina 09:** `fill:none` en el trazo `deny`; recolocar el texto superpuesto; quitar la arista runner→HAT.
20. **Lámina 13:** quitar el Markdown crudo del pie.
21. **Desbordes de texto** en las láminas 07, 08 y 10 (la caja UNKNOWN).
22. **Lámina 05:** que la flecha CONSULTA no cruce el rombo.
23. **Leyenda común** (Foto/Anunciado/Propuesto/Pendiente/Bloqueado + fase D) en las 13 láminas, con colores fijos. Hoy el verde significa cosas distintas en las láminas 01 y 12.
24. **Tamaño de letra:** subir el texto de 12–13 px a 14 px o más, para impresión en A4 apaisado.
25. **Accesibilidad:** añadir `xml:lang="es"` y no codificar el estado solo con el color (añadir icono o texto).
26. **Coherencia con los documentos:** redibujar las láminas 01 y 06 desde los diagramas mermaid corregidos de 01 y 04; ampliar la lámina 10 con los ciclos 1, 4 y 6.

---

## 9. Preguntas para el equipo y evidencia que las cierra

| # | Pregunta | Evidencia que la cierra |
|---|---|---|
| Q1 | ¿Qué revisión de HAT tenéis (V4x, V44+ o V5)? | Fotos de las dos caras sin alimentar. Comprobar ZERO, micrófono, WS2812 y nº de puertos de motor (2 en V4, 4 en V5). Luego `/proc/device-tree/hat`. |
| Q2 | ¿Qué firmware lleva el MCU? | Procedimiento oficial «On-Board MCU», sin flashear |
| Q3 | ¿Qué pack y celdas trae el kit? ¿Con qué se carga? | Etiqueta del pack y de las celdas; decisión sobre cargador externo |
| Q4 | ¿Qué fuente USB-C tenéis? | Etiqueta con los perfiles PD |
| Q5 | ¿Qué cámara y cable hay? ¿Cable de 22 pines? | Fotos de la serigrafía y de los extremos; `rpicam-hello --list-cameras` en D4 |
| Q6 | ¿Hay refrigeración y cabe con la HAT puesta? | Inventario y holgura medida |
| Q7 | ¿Qué hacen los motores y servos si la Pi muere, se reinicia o se instancia el SDK? | Banco D5 con ruedas elevadas: SIGKILL, reinicio, encendido; vídeo y analizador |
| Q8 | ¿Qué componente corta la actuación, dónde va y cómo se rearma? | Esquema con el punto de corte y prueba de rearme manual |
| Q9 | ¿Qué mecanismo da la caducidad independiente de Python? | Diseño + inyección de fallo |
| Q10 | ¿Qué realimentación demuestra la inmovilidad? | Método validado o declarar UNKNOWN con restricciones |
| Q11 | ¿Cómo se detecta una estación? | ADR + matriz de lecturas de grises y de cámara en parada |
| Q12 | ¿Suelo, cinta, luz y agua reales? | Plano D0 con exclusiones; lecturas de grises por superficie; frenado en seco y mojado |
| Q13 | ¿Cuál es el E-stop de D6 y a qué distancia de personas, agua y bordes se trabaja? | Plano medido y tipo de E-stop |
| Q14 | ¿Quién firma cada puerta? | Plantilla de registro de puerta |
| Q15 | ¿El sensor ambiental va fijo o en el robot? ¿Qué zonas hay? | Decisión D0 y plano de zonas |
| Q16 | ¿Edad máxima de cada variable? | Ficha del sensor + intervalo medido |
| Q17 | ¿App solo en localhost o en LAN? ¿Roles? | ADR + prueba de que sin credenciales da 401 |
| Q18 | ¿Retención y cuota de fotos en 64 GB? ¿Puede haber personas en las fotos? | MB por foto medidos; ADR de privacidad |
| Q19 | ¿Quién confirma la especie y aprueba el corpus? ¿Se admiten consultas de varias plantas? ¿Puede salir algún dato de la LAN? | ADR de RAG y de egreso |
| Q20 | ¿Qué SKU exacto es la SD (U1 o U3) y tiene la Pi RTC con batería? | Foto de la tarjeta; arranque sin red comparando la hora |
| Q21 | ¿Es compatible el instalador SunFounder con Trixie? | Instalación con commit fijado en una SD de prueba tras la copia D2, con diff de `/boot/firmware` y `pip freeze` |

---

## 10. Viabilidad por función

| Función | Juicio |
|---|---|
| App local + SQLite + reglas + FTS | **Viable en principio**, pendiente de B1/B2 |
| T/HR y luz de zona | **Requiere componentes** (sensor protegido, decisión fijo o móvil, calibración) |
| Humedad de sustrato por maceta | **Requiere componentes** y calibración por sustrato (opcional) |
| Identificar el ejemplar (marcador + estación) | **Viable en principio**, depende de la cámara y el marcador reales |
| Fotos repetibles y comparables | **Viable con restricciones**: fijación del pan/tilt, controles manuales, carta de gris y luz natural |
| Sugerencia de especie | **Requiere datos** de las especies reales; se puede dejar fuera de V1 |
| Estado o enfermedad | Solo como observación; **diagnóstico fuera de V1** |
| Alertas explicables | **No demostrable todavía** (sin modelo de alertas, sensores ni umbrales con fuente) |
| RAG con citas y abstención | **Viable en principio** con un corpus curado; la validación del respaldo necesita una persona |
| Generación LLM local | **No demostrable todavía**; alternativa: portátil, con ADR de egreso |
| Alimentar la Pi 5 desde la HAT | **No demostrable todavía** (revisión, PD, ensayo) |
| Parada por software enclavada | **Viable con restricciones**, nunca como única barrera |
| Corte físico y caducidad independientes | **Requiere componentes** y diseño |
| Inmovilidad verificada | **No demostrable todavía** |
| Seguimiento de línea en recta | **Viable con restricciones** tras D5/D6 |
| Detección de estación | **No demostrable todavía** |
| Odometría | **Requiere componentes** (encoders) |
| Obstáculos: parada | **Ayuda limitada**; con restricciones |
| Obstáculos: esquivar y continuar | **Fuera de V1** |
| Detección de bordes y agua | **No demostrable**: exclusión física |
| Navegación libre, riego, autonomía sin operador, audio | **Fuera de V1** |

---

## 11. Fuentes primarias consultadas (por los revisores)

| Fuente | Afirmación respaldada |
|---|---|
| https://github.com/sunfounder/robot-hat/blob/v2.0/robot_hat/motor.py, `pwm.py` | La velocidad se escribe por I²C (0x14–0x16); sin watchdog ni parada al salir |
| https://raw.githubusercontent.com/sunfounder/robot-hat/2.5.x/robot_hat/motor.py | PWM a 0 al construir; modo según dispositivo; sin `atexit` |
| …/robot-hat/2.5.x/robot_hat/device.py | `reset_mcu` por GPIO5 vía `pinctrl`; V5 detectada por UUID; V4 sin UUID, que es el valor por defecto |
| …/robot-hat/2.5.x/robot_hat/pin.py | `lgpio`/RP1; salida a 0 al construir |
| …/robot-hat/2.5.x/robot_hat/filedb.py | `sudo chmod`/`chown` mediante `os.popen` |
| …/robot-hat/2.5.x/robot_hat/modules.py | Centinelas del ultrasonido; umbral de grises |
| …/robot-hat/2.5.x/install.py, `i2samp.sh` | Instalación como root, `--break-system-packages`, `raspi-config`, dtoverlays, `asound.conf`, reinicio |
| https://raw.githubusercontent.com/sunfounder/picar-x/2.1.x/picarx/picarx.py (y v2.0) | `__init__` hace reset y mueve los servos; referencias de borde y línea |
| https://docs.sunfounder.com/projects/picar-x-v20/en/latest/python/install_all_modules.html | Ramas 2.5.x/2.1.x; `sudo`; vilib sin rama fijada |
| …/picar-x-v20/en/latest/_shared/pi_start/install_os_trixie.html | 64 bits con Imager; no menciona compatibilidad con Trixie |
| …/picar-x-v20/en/latest/python/python_cliff.html, `python_line_track.html`, `python_calibrate.html` | Retroceso automático; la calibración mueve el coche |
| …/picar-x-v20/en/latest/hardware/cpn_ultrasonic.html | HC-SR04; objeto de al menos 0,5 m² y plano; ángulo no especificado |
| …/picar-x-v20/en/latest/hardware/cpn_robot_hat.html | «Accepts 7-12V» |
| …/picar-x-v20/en/latest/faq.html | Carga a 5 V/2 A; conectar la cámara antes de encender |
| …/picar-x-v20/en/latest/hardware/cpn_camera.html | OV5647, 65°; no instalar con alimentación |
| https://docs.sunfounder.com/projects/robot-hat-v4/en/latest/robot_hat_v4/features.html | V4: salida 5 V/3 A, 2 motores, batería 6,0–8,4 V, DC-DC con protección térmica |
| …/robot_hat_v5/features.html | V5: salida 5 V/5 A, carga de 15 W, 4 motores |
| …/robot_hat_v4/hardware_introduction.html, …/robot_hat_v5/hardware_introduction.html | La batería alimenta la Pi y la HAT a la vez; ZERO/USR/RST; ADC A4 |
| …/robot_hat_v4/battery.html, …/robot_hat_v5/battery.html | 2×18650, 2000 mAh, XH2.54 3P, corte por sobredescarga a 6,0 V; sin límites de temperatura |
| https://www.raspberrypi.com/documentation/computers/raspberry-pi.html | 27 W / 3 A mínimo; límites USB de 600 mA y 1,6 A; ventilador; subtensión; throttling entre 80 y 85 °C; `PSU_MAX_CURRENT` |
| https://www.raspberrypi.com/documentation/computers/os.html | Bits de `get_throttled`; `measure_temp` y `measure_temp pmic` |
| https://www.raspberrypi.com/products/raspberry-pi-5/ | BCM2712; 16 GB; USB-PD |
| https://www.raspberrypi.com/documentation/accessories/camera.html | 22 pines en Pi 5; enfoque por modelo |
| https://www.raspberrypi.com/documentation/computers/camera_software.html | Desactivar AE/AWB con ganancia y `awbgains` explícitos |
| https://www.raspberrypi.com/products/camera-cable/ | Cable Standard–Mini para el conector de 22 vías |
| Product brief Pi 5 DS-6 (pip-assets.raspberrypi.com) | 0–70 °C de ambiente; el dato se tomó del resultado de búsqueda, no del PDF completo |
| https://sqlite.org/wal.html | Un solo escritor; con NORMAL se pueden revertir transacciones tras un corte de corriente |

**Sin resolver:**
- La página del módulo de grises (`cpn_grayscale`) dio 404.
- La web de Kingston dio 403 y las fichas de distribuidores no coinciden sobre la clase de la tarjeta.
- No se verificaron los arXiv citados en `IDEAS_RAG.md`.
