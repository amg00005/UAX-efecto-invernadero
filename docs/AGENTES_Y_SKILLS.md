# Agentes y skills del proyecto

Todo lo que hay en `.claude/agents/` y `.claude/skills/` viaja con el repo: quien lo clone y abra
Claude Code en la raíz lo tiene disponible. Las skills se cargan solo cuando la tarea las necesita.
Los agentes se invocan por su nombre (p. ej. «usa `python-reviewer` sobre `src/`»). Decisión y
criterios de selección: [ADR 0002](decisiones/0002-agentes-y-skills.md).

Recordad las puertas: estas herramientas ayudan a diseñar, escribir y revisar software. **Ninguna
autoriza movimiento**; eso solo lo hace la evidencia física de cada puerta
([CONTEXTO_Y_PUERTAS](CONTEXTO_Y_PUERTAS.md)).

## Agentes (19)

| Agente | Origen | Cuándo |
|--------|--------|--------|
| `picarx-integration`, `plant-vision`, `greenhouse-rag`, `greenhouse-app-data` | Propios | Contratos de cada capa (consultivos, solo lectura) |
| `robotica-architecture`, `robotica-hardware`, `robotica-ops`, `robotica-safety-review` | Propios, globales | Se instalan con `herramientas/agentes_ecc/install.sh --global --apply` |
| `planner`, `architect` | ECC | Planificar cada puerta o capa antes del código |
| `tdd-guide` | ECC | Escribir primero la prueba que falla |
| `code-reviewer`, `python-reviewer` | ECC | Revisión tras escribir código |
| `security-reviewer` | ECC | Antes de cada PR |
| `silent-failure-hunter` | ECC | Errores tragados en silencio: crítico en código de hardware (I²C, cámara) |
| `type-design-analyzer` | ECC | Separar dominio y hardware con tipos claros |
| `fastapi-reviewer` | ECC | Capas 3 y 5 (datos y app; FastAPI es propuesta, ADR 0007) |
| `rag-pipeline-reviewer` | ECC | Capa 6: citas, abstención, métricas |
| `a11y-architect` | ECC | Capa 5: accesibilidad de la app |
| `doc-updater` | ECC | Mantener docs al día tras cada cambio |
| `commit-reviewer`, `pr-test-analyzer` | ECC | Commits y cobertura de pruebas en PRs |
| `build-error-resolver` | ECC | Cuando falle la instalación o las pruebas |

## Skills (35)

Todas están en `.claude/skills/`, una subcarpeta por skill. Claude Code solo las detecta en ese
nivel, así que no se agrupan por origen: el origen está en la columna «Origen» de estas tablas.

### Desde ya (D0–D2)

| Skill | Origen | Para qué |
|-------|--------|----------|
| `architecture-decision-records`, `context-and-decisions` | ECC | ADR y vocabulario del dominio (planta, etiqueta, expediente, puerta) |
| `intent-driven-development`, `change-impact` | ECC | Criterios de aceptación verificables e impacto antes de tocar interfaces |
| `hexagonal-architecture` | ECC | Dominio separado del SDK de SunFounder (adaptadores) |
| `robotics-design-patterns`, `robotics-software-principles` | [arpitg1304/robotics-agent-skills](https://github.com/arpitg1304/robotics-agent-skills) | Watchdog, HAL, máquinas de estados, valores por defecto seguros. **Ignorad las partes de ROS** |
| `search-first` | ECC | Buscar librerías probadas antes de escribir utilidades |
| `safety-guard` | ECC | Confirmación ante comandos destructivos; bloquear escrituras fuera de una carpeta |
| `git-workflow`, `conventional-commit-review` | ECC | Ramas y commits del equipo |
| `living-docs-governance`, `docs-governance` | ECC | Docs, enlaces e índice de ADR coherentes |
| `systematic-debugging` | [obra/superpowers](https://github.com/obra/superpowers) | Causa raíz antes de proponer arreglos |
| `verification-before-completion` | obra/superpowers | Evidencia antes de dar algo por terminado |
| `skill-creator` | [anthropics/skills](https://github.com/anthropics/skills) | Crear nuestras skills propias (ver lagunas) |
| `source-driven-development` | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | Basar cada decisión en la documentación oficial (SunFounder, Raspberry Pi) y citarla, no en la memoria del modelo |

### Por capa, cuando se abra su puerta

| Capa / puerta | Skills |
|---------------|--------|
| Código Python (todas) | `python-patterns`, `python-testing`, `tdd-workflow`, `error-handling`, `verification-loop` |
| Arranque del proyecto Python (D3) | `modern-python` ([Trail of Bits](https://github.com/trailofbits/skills)): `uv`, `ruff`, `pyproject.toml`. **En la Pi**, `picamera2` se instala con `apt` y el entorno virtual debe crearse con `--system-site-packages` |
| Pruebas exhaustivas | `property-based-testing` (Trail of Bits): cientos de casos automáticos con Hypothesis; ideal para el lector de etiquetas `PL-\d{3}` y el formato de los expedientes |
| Red, SSH y app web (D2–D3) | `robotics-security` (robotics-agent-skills): robot conectado a la red, secretos, accesos. Ignorad lo específico de ROS |
| Hardware en banco (D5) | `robotics-testing` (mocks de hardware, pruebas de banco) |
| Visión (D4) | `robot-perception` (calibración, ArUco/AprilTag; 1.600 líneas, usad solo RGB), `regex-vs-llm-structured-text` (validar `PL-\d{3}`), `content-hash-cache-pattern` (hash por foto) |
| API y datos (D3) | `fastapi-patterns`, `api-design` |
| App web (D3) | `webapp-testing` (Playwright; ejecutar en el portátil, no en la Pi) |
| RAG (D3) | `eval-harness` (preguntas de prueba antes de programar) |
| Seguridad | `security-review`, `security-scan` (usa `npx ecc-agentshield`, paquete oficial de ECC) |

> `systematic-debugging` menciona `superpowers:test-driven-development`: aquí su equivalente es
> `tdd-workflow` de ECC.

## Si ya tienes ECC instalado globalmente

Algunos nombres coinciden con tu instalación manual de ECC en `~/.claude/`. Son los mismos archivos
(ECC commit `90606c8`, 20-10-2026), así que no hay conflicto de comportamiento. Para actualizar,
copiad de nuevo las carpetas desde ECC y registradlo en un ADR.

## Lagunas: skills propias que conviene escribir (con `skill-creator`)

> Las tecnologías citadas aquí (Trixie, `i2cdetect`, Alembic, sqlite-vec, LanceDB, HTMX…) son **candidatas**,
> no decisiones. Las decisiones están en `docs/decisiones/` (ADR 0004–0007, en propuesta). Según ADR 0004,
> la HAT no se sondea por el bus fuera de `robotd`.

1. **picamera2 en Pi 5 / Trixie**: `apt install python3-picamera2`, venv con
   `--system-site-packages`, exposición y balance de blancos fijos para fotos comparables.
2. **PiCar-X en Pi 5**: robot-hat, `i2cdetect` (0x14), RP1 y `lgpio` en vez de `RPi.GPIO`, grupos y systemd.
3. **Puertas de seguridad sin ROS**: parada de emergencia, watchdog independiente de Python,
   ruedas en el aire, checklist por puerta.
4. **Lectura de etiquetas**: ArUco (`cv2.aruco` ≥ 4.7), `QRCodeDetector`, OCR de respaldo, confianza.
5. **Comparación de fotos de una planta**: SSIM, alineado, normalización de luz.
6. **SQLite en la Pi**: WAL, migraciones (Alembic), copias de seguridad.
7. **RAG local en ARM64**: embeddings locales, sqlite-vec o LanceDB, citas obligatorias, umbral de abstención.
8. **FastAPI + Jinja2/HTMX** sin framework de JS.
9. **Bitácora de sesión** con el formato de `docs/sesiones/`.

## Descartado

| Herramienta | Motivo |
|-------------|--------|
| [Soup](https://github.com/MakazhanAlpamys/Soup) | No es una skill: es un CLI para *entrenar/afinar* LLM. Necesita GPU CUDA (la Pi 5 no tiene) y el RAG no requiere entrenar modelos. Reconsiderar solo si se decide afinar un modelo propio en otro equipo |
| NVIDIA/skills | Robótica para Isaac Sim/Jetson (GPU NVIDIA); su RAG pide `NVIDIA_API_KEY` y modelos remotos |
| Plugin completo de superpowers | Añade hook de arranque y flujo obligatorio que compite con ECC; solo copiamos 2 skills |
| `brainstorming` (superpowers) | Levanta un servidor Node local |
| `writing-plans` (superpowers), `blueprint` (ECC) | Duplican al agente `planner` |
| addyosmani/agent-skills (resto) | Duplica ECC y trae hooks propios; solo copiamos `source-driven-development` |
| Plugins completos de Trail of Bits | `modern-python` instala hooks que interceptan `pip`/`python`; solo copiamos las carpetas de las skills |
| Skills de ECC de publicación/pagos (`x-api`, `social-publisher`, `crosspost`, `agent-payment-x402`) y con claves (`deep-research`, `exa-search`) | Actúan fuera o piden claves innecesarias |
| `database-reviewer` (ECC) | Específico de PostgreSQL |
| Agregadores de skills (claudskills.com, skills.sh…) | Procedencia dudosa; reempaquetan contenido ajeno |

## Licencias

ECC, superpowers y addyosmani/agent-skills: MIT. robotics-agent-skills: Apache-2.0.
anthropics/skills: Apache-2.0 (en cada carpeta). Trail of Bits: **CC-BY-SA-4.0** (si modificáis
`modern-python` o `property-based-testing` y las compartís, debe ser con la misma licencia y citando
a Trail of Bits). Copias de las licencias en [`.claude/licencias/`](../.claude/licencias/).
