# Registro de sesión — 2026-10-27 · auditoría y corrección de esquemas

## Objetivo

1. Hacer una auditoría técnica de solo lectura de todos los esquemas, láminas y flujos.
2. Corregir los esquemas y documentos de diseño afectados por los hallazgos demostrables:
   - sin código de producto;
   - sin instalar paquetes;
   - sin tocar hardware, la microSD ni la habilitación del movimiento;
   - sin cerrar Q1–Q10 por suposición.

## Trabajo realizado

### Auditoría

- Hecha con siete agentes consultivos, como máximo tres a la vez: `robotica-architecture`, `robotica-hardware`, `robotica-safety-review`, `picarx-integration`, `plant-vision`, `greenhouse-app-data` y `greenhouse-rag`.
- El agente principal integró los informes.
- Informe: [evidencias/2026-10-27-auditoria-esquemas.md](evidencias/2026-10-27-auditoria-esquemas.md).

### Corrección

Las 13 láminas se regeneraron con un sistema visual común:
- texto de 14 px o más y paleta con significado fijo;
- leyenda en cada lámina y un trazo con punta por flecha;
- etiqueta «Fase actual» en todas.

Defectos eliminados en las láminas:

| Lámina | Defecto |
|---|---|
| 09 | Triángulo negro; etiqueta superpuesta; flecha que saltaba `safety` |
| 13 | Markdown crudo en el pie |
| 01, 02, 03, 09 | Flechas sin punta |
| 05 | Flecha que cruzaba un rombo |
| 06 | `MOVIMIENTO` sin salida de fallo; `REARME` sin destino |
| 12 | Captura tras `STOP_REQUESTED`; rótulo «D4 · HOY» |

Documentos modificados:
- `esquemas/00`–`08` y el README de `esquemas/`;
- `docs/CONTEXTO_Y_PUERTAS.md` y el índice `docs/sesiones/README.md`;
- `ADR-D1-001` y el índice de ADR;
- avisos de vigencia en `Diseno_…`, `Repositorios_…`, `AGENTES_Y_SKILLS.md`, `IDEAS_RAG.md` y `INVENTARIO_FOTOS…`.

Decisiones nuevas, todas en estado **propuesta**:
- [0004](../decisiones/0004-procesos-permisos-y-adaptador-hat.md): procesos, usuarios, adaptador del HAT sin crear `Picarx()`.
- [0005](../decisiones/0005-datos-persistencia-acceso-y-retencion.md): SQLite `FULL`, copias, alertas, acceso y retención.
- [0006](../decisiones/0006-estados-de-parada-y-secuencia-de-ensayos.md): vocabulario de estados, `PHYSICAL_STOP` desde cualquier estado, captura solo con `ACTUATION_INHIBITED` evidenciado; propone trasladar la prueba de paro a D5 (pendiente de aceptar).
- [0007](../decisiones/0007-stack-de-la-app.md): FastAPI + Jinja2.

## Retos y soluciones

| Reto / bloqueo | Cómo se investigó | Solución o decisión |
|---|---|---|
| Láminas incoherentes entre sí y con sus documentos | Renderizado en Chrome headless + análisis del SVG | Regenerarlas con un script de documentación (fuera del repo) que comprueba flechas, desbordes y solapes; revisión visual de cada PNG |
| Contradicción D1/D5 sobre la prueba de paro | `CONTEXTO_Y_PUERTAS.md` (canónico) frente a `ADR-D1-001` | La prueba física del corte ya era de D5 en `CONTEXTO`; ADR 0006 (propuesta) propone que D1 se cierre solo con el diseño. Mientras tanto, el punto «Paro físico» de D1 queda abierto |
| Instanciar el SDK actúa | Código de `picar-x` 2.1.x verificado (`reset_mcu()` y ángulos en `__init__`) | El adaptador no crea `Picarx()` al arrancar (ADR 0004) |
| Regla de captura ambigua | Revisores independientes de seguridad y arquitectura | Captura solo con `ACTUATION_INHIBITED` evidenciado; la foto registra `IMMOBILITY_VERIFIED` o `UNKNOWN` |

## Verificación y evidencia

**Ejecutado:**
- Script de comprobación de las 13 láminas: 0 incidencias.
  - Detecta flechas que cruzan nodos o textos, texto desbordado o superpuesto y extremos sueltos.
  - Fuente mínima: 14 px.
  - Se probó contra defectos inyectados a propósito.
- Revisión visual de cada PNG renderizado.
- XML válido en los 13 SVG.
- Enlaces relativos en 46 archivos Markdown: correctos. Bloques de código cerrados.
- Revisión independiente:
  - `robotica-safety-review`: sus hallazgos ALTA y MEDIA están aplicados.
  - `architect`: sus hallazgos ALTA y casi todos los MEDIA están aplicados.

**No ejecutado:**
- Renderizado de Mermaid: el permiso para cargar la librería desde la CDN fue denegado. Se revisó la sintaxis a mano y se quitaron los `;` dentro de los diagramas.
- Ninguna prueba física: no se tocó hardware.

**Fuentes externas:**
- Solo se reverificó `picar-x` 2.1.x `picarx.py`.
- Las demás fuentes (fichas Robot HAT V4/V5, `robot-hat` 2.5.x, DS-6, ultrasonido) las consultaron los agentes y no se reverificaron. Así se marca en los documentos.

### Segunda revisión externa (misma sesión)

Una revisión externa encontró seis puntos. Se comprobaron contra el repo: cuatro eran ciertos y dos lo eran en parte.

| Punto | Corrección aplicada |
|---|---|
| `CONTEXTO` daba como regla vigente lo que propone la ADR 0006 | Marcado como propuesta pendiente de aceptación; nada autoriza energizar la actuación en D1 ni D2 |
| `07` permitía cerrar D5 con inmovilidad `UNKNOWN` y restricciones sin definir | `UNKNOWN` bloquea D6 y cualquier movimiento hasta validar en banco una alternativa observable aprobada por ADR (`07`, ADR 0006, `CONTEXTO`) |
| `PHYSICAL_STOP` no distinguía causas ni separaba inhibir de demostrar inmovilidad | Causa registrada `ESTOP_PRESSED` / `EXTERNAL_TIMEOUT`; inhibe la actuación pero la inmovilidad sigue `UNKNOWN` sin realimentación (`04`, ADR 0006, lámina 06) |
| Pruebas en suelo mojado sin bloquear | Bloqueadas hasta evaluar la protección frente al agua del montaje real (`07`, `04`, `CONTEXTO`) |
| Límite del lock de `robotd` | ADR 0004 aclara que el lock solo frena instancias cooperantes; la aceptación verifica los permisos reales de los dispositivos |
| `ops/health.py` aislado en la lámina 09 | Conectado al repositorio en modo lectura; «solo informa, no es corte» |

Láminas 06 y 09 regeneradas: 0 incidencias en la comprobación automática; revisión visual hecha.

Tercera revisión externa: `ADR-D1-001` (líneas 36 y 63), `07` (fila D1) y `04` daban por vigente el traslado de la prueba de paro a D5. Se marcan como **propuesta pendiente de aceptar ADR 0006**; mientras tanto no se energiza la actuación. *(Precisión posterior: la prueba sí tiene puerta vigente, D5, que ya figuraba en `CONTEXTO_Y_PUERTAS.md` antes de esta sesión; lo pendiente es solo si también se exige para cerrar D1, como dice ADR-D1-001.)*

### Revisión final con agentes (misma sesión)

Tres revisores independientes de solo lectura: `robotica-safety-review`, `architect` y `picarx-integration`.
Se aplicaron sus hallazgos contrastados contra el repo:

- **Iteración Claude Code:** siete agentes especializados prepararon la auditoría técnica; después tres
  revisores volvieron a contrastar seguridad, arquitectura y la integración PiCar-X. Sus hallazgos se
  verificaron contra los documentos antes de aplicarlos.
- **Iteración Codex:** dos revisores ECC independientes revisaron el alcance de Q1–Q21 y el formato
  Markdown. La segunda pasada encontró la condición pendiente de ADR 0006 en Q8; se añadió y se volvió a
  revisar sin hallazgos demostrables.

- **D1:** `ADR-D1-001` deja el punto «Paro físico» de D1 **abierto** hasta aceptar o rechazar ADR 0006; ya no aplica la propuesta de hecho.
- **Firmware:** en D1 solo se identifica por documentación o etiqueta. Leerlo en placa exige una sesión de banco definida por ADR, con motores y servos desconectados.
- **Modo A:** la HAT queda **desmontada** en D2–D4 (`06`, lámina 08).
- **Vocabulario y ADR:** las referencias a ADR 0004–0007 y su vocabulario se marcan como propuesta. `08` informa los hechos de parada por separado, nunca «parada confirmada».
- **Pulsador:** el pulsador de corte (Q8) se prueba en D5; Q13 solo cubre su ubicación en el recinto.
- **Adaptador:** rechaza velocidades negativas, usa pines y modo de una configuración aprobada (nunca los detectados por defecto) y trata cualquier lectura negativa del ultrasonido como `INVALID`. La revisión de la HAT sale de esa configuración tras inspeccionar la serigrafía.
- **Coherencia:**
  - el Mermaid de `01` guarda antes de aplicar reglas;
  - `00` usa `zone`/`plant_pot` y deja abierto Q15;
  - ADR 0006 tiene ya su sección de supuestos;
  - ciclo de alertas con `ACKNOWLEDGED`/`EXPIRED`;
  - datos de las fichas V4/V5 pasan a «de fuente», con URL.
- **Láminas:**
  - 02, 04, 05, 07, 08, 11, 12 y 13 ajustadas;
  - lámina 12: sin evidencia → `LATCHED_STOP`;
  - lámina 13: muestra `PHYSICAL_STOP` y sus causas.

### Revisión de cohesión de todo el proyecto (misma sesión)

Una revisión externa señaló que D5 ya era la puerta vigente de los ensayos de corte; se precisó en `CONTEXTO`,
`07`, `04` y `ADR-D1-001` (0006 solo propone quitar ese requisito del cierre de D1). Después, dos revisores de
solo lectura (`architect` para raíz y `docs/`; `robotica-architecture` para esquemas, ADR, sesiones y agentes)
revisaron todo el repo. Se corrigió:

- **D6 e inmovilidad `UNKNOWN`:** en D6 solo se fotografía con `IMMOBILITY_VERIFIED`; la inmovilidad
  `UNKNOWN` solo cabe en el banco D5 (`CONTEXTO`, `03`, `04`, `08`, ADR 0006).
- **Agentes del proyecto:** `picarx-integration` y `greenhouse-app-data` se alinean con las propuestas
  ADR 0004/0005/0007 (Picamera2, sin `Picarx()` al arrancar, sin Streamlit) y exigen la puerta firmada.
- **README y `Repositorios_…`:** el SO «a grabar», no «grabado»; estado al 27-10; casilla de fuente y
  refrigeración antes de alimentar; D6 supervisada, sin `UNKNOWN` ni suelo mojado; mapa con `esquemas/`,
  `COMANDOS` y `PREGUNTAS_ABIERTAS`; orden D1→D2 y SDK solo en D5 o más tarde; `vilib` fuera del diseño.
- **HAT desmontada en D3–D4** (`CONTEXTO`, `07`).
- **Documento vivo [`docs/PREGUNTAS_ABIERTAS.md`](../PREGUNTAS_ABIERTAS.md)** con Q1–Q21 actualizadas
  (Q12: solo suelo seco; Q13: ubicación del pulsador).
- **Notas de vigencia:** SO decidido en ADR 0001 (guía y lectura de la guía), SQLite como propuesta en
  `Diseno_…`, `DISENO_PREVIO.md` como antecedente, excepción de plantilla para 0001/0003/ADR-D1-001,
  estados caducados de sesiones anteriores (PR #1 fusionado) y nota histórica en la sesión del 22-10.
- **Menores:** capas en `AGENTES_Y_SKILLS`, `COMANDOS` («hasta abrir D5»), batería según Q3 en `02`,
  recuento de agentes del README, `0003` D5/D6, identidad `REVIEW` en `04`.

### Revisión ECC de alcance de preguntas y formato (esta iteración)

Dos revisores ECC independientes, en solo lectura, confirmaron que la frase inicial de
`docs/PREGUNTAS_ABIERTAS.md` aplicaba indebidamente todos los Q abiertos a D1, D5, D6 y movimiento.
Se sustituyó por una regla de alcance por pregunta y se añadió la columna `Alcance que afecta` para Q1–Q21.
La captura de personas se señala como condición de privacidad para D4/D6 cuando puedan entrar en el encuadre.

La comprobación de formato detectó dos espacios finales en la nota añadida a `Guia_Paso_01_Rufus_PiCarX.md`.
Eran un salto duro de Markdown intencional; se cambió por `\` para conservar el salto y permitir que
`git diff --check` lo valide sin whitespace al final de línea.

Una segunda pasada con los mismos dos revisores detectó que el alcance de Q8 no decía explícitamente
que el punto «Paro físico» de D1 queda abierto hasta decidir ADR 0006. Se añadió esa condición en
`docs/PREGUNTAS_ABIERTAS.md`; el resto de alcances Q1–Q21 no tuvo hallazgos demostrables.

No se tocaron `CLAUDE.md` ni `AGENTS.md` (instrucciones del proyecto).

### Iteración cruzada Claude Code y Codex

La auditoría de Claude Code se desarrolló en rondas con siete agentes especializados y, después,
tres revisores independientes (seguridad, arquitectura e integración PiCar-X), con un máximo de tres
agentes simultáneos. Sus hallazgos se contrastaron con los archivos del repositorio y las fuentes citadas;
se aplicaron las correcciones sostenidas y se mantuvieron como bloqueos las cuestiones que requieren
decisión del equipo o comprobación física.

Codex revisó las correcciones en iteraciones posteriores con agentes ECC de solo lectura: auditoría de
alcance de Q1–Q21 y registro de sesión, revisión de formato Markdown, y una segunda pasada tras corregir
Q8 para dejar explícito que el punto «Paro físico» de D1 sigue abierto hasta aceptar o rechazar la ADR 0006.
Las comprobaciones finales no encontraron más defectos demostrables en esos alcances. Esta revisión
cruzada no sustituye las decisiones pendientes ni las pruebas físicas.

## Estado y pendientes

- **Resultado:** esquemas coherentes en el diseño. **D1, D5, D6 y el movimiento siguen BLOQUEADOS.** Ninguna lámina ni ADR valida hardware.
- **Pendiente del equipo:**
  - aceptar o rechazar los ADR 0004–0007;
  - responder Q1–Q21 (documento vivo [`docs/PREGUNTAS_ABIERTAS.md`](../PREGUNTAS_ABIERTAS.md)), sobre todo Q1 (revisión HAT), Q3 (batería y carga), Q5 (cámara), Q8–Q10 (corte, caducidad, realimentación), Q11 (estación) y Q14 (firmante de puertas);
  - redactar las cinco preguntas de aceptación del RAG.
- **Riesgos:**
  - `/proc/device-tree/hat` supone una EEPROM de identificación sin verificar.
  - Que construir las primitivas de `robot_hat` no escriba en el bus está sin verificar (D5).

## Archivos incluidos en la publicación

- `esquemas/*.md` y `esquemas/lamina-01…13-*.svg`
- `docs/decisiones/0004`–`0007`, `ADR-D1-001` y `README.md`
- `docs/CONTEXTO_Y_PUERTAS.md` y `docs/sesiones/README.md`
- notas en `docs/Diseno_…`, `docs/Repositorios_…`, `docs/AGENTES_Y_SKILLS.md`, `IDEAS_RAG.md` e `INVENTARIO_FOTOS…`
- esta entrada y la evidencia de auditoría
- **Excluido:** el script generador de láminas (herramienta temporal fuera del repo), los PNG de renderizado, código de producto, secretos y datos de la SD.

## Identificación de publicación a GitHub

- Estado: Publicado y fusionado en main
- Rama de trabajo: `docs/revision-esquemas-ecc` (rama del PR #2, ya fusionado)
- Rama destino: `main`
- Método: commit y actualización de la rama del PR mediante la API de GitHub; el entorno bloqueó la escritura de `.git/index.lock` local
- Título del commit de contenido: `docs(robot): consolida revisión de diseño ECC`
- Título del commit de registro: `docs(sesiones): registra publicación de auditoría ECC`
- Título del PR: `docs(robot): consolida auditoría de diseño y seguridad ECC`
- PR n.º / URL: [#2](https://github.com/amg00005/UAX-efecto-invernadero/pull/2)
- Commit SHA de contenido: `7b9aceaea8b989dc6820bb24fa3b185ccda59cd7`
- Merge commit en main: `ecda4088a6e78114fc05889e7466bb71c86b1204`
- Commit final de actualización del registro en main: `fb2cc4331533ce4a7edec92f0c6b33dca7c4cbfc`
- Fecha de publicación: 2026-10-27
