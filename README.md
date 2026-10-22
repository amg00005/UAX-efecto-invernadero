# Efecto Invernadero 🌱🤖

Inspector de plantas autónomo sobre un **SunFounder PiCar-X** con **Raspberry Pi 5 (16 GB)**.
El robot recorre una ruta marcada en un invernadero y se detiene frente a cada planta etiquetada
(p. ej. `PL-003`). Allí toma fotografías comparables y guarda un expediente por ejemplar. Una app
web local permite consultar ese historial con un motor **RAG** que cita sus fuentes y se abstiene
cuando faltan datos.

Código propio en **Python y Bash, sin ROS**.

> **Fase actual: D0 — diseño e inventario.** No hay hardware validado ni movimiento autorizado.
> Ver [`docs/CONTEXTO_Y_PUERTAS.md`](docs/CONTEXTO_Y_PUERTAS.md).

## Arquitectura por capas

| Capa | Contenido | Puerta |
|------|-----------|--------|
| 1. Control y navegación | Adaptador sobre `robot-hat` / `picar-x`; un solo proceso dueño de la tracción | D5–D6 |
| 2. Visión e identificación | Cámara + lectura de etiquetas; si no es legible → visita «pendiente de revisión» | D4 |
| 3. Backend y datos | API local (p. ej. FastAPI) y base de datos con expediente por planta | D3 |
| 4. App web | Vista general, fichas, cronología y comparador de imágenes | D3 |
| 5. RAG | Consultas sobre historial y protocolos, con citas y abstención; **nunca gobierna actuación** | D3 |

## Mapa del repositorio

```
.
├── AGENTS.md / CLAUDE.md            # instrucciones del proyecto para Codex y Claude Code
├── .claude/agents/                  # 19 agentes: propios + selección de ECC
├── .claude/skills/                  # 31 skills: ECC, robótica, superpowers, Anthropic
├── docs/AGENTES_Y_SKILLS.md         # catálogo: qué agente/skill usar en cada capa
├── .codex/                          # agentes del proyecto y configuración (Codex)
├── DISENO_PREVIO.md                 # diseño inicial
├── IDEAS_RAG.md                     # ideas para el motor RAG
├── INVENTARIO_FOTOS_2026-10-22.md   # inventario provisional del hardware
├── LECTURA_GUIA_2026-10-22.md       # lectura de la guía del curso
├── PASO_01_MICROSD.md               # resumen del paso 01
├── docs/
│   ├── CONTEXTO_Y_PUERTAS.md        # puertas D0–D6 y qué evidencia exige cada una
│   ├── ORQUESTACION.md              # cómo usar el equipo de agentes
│   ├── Diseno_Proyecto_Robotica_Invernadero.md
│   ├── Repositorios_Proyecto_Robotica_Invernadero.md
│   ├── Guia_Paso_01_Rufus_PiCarX.md # procedimiento completo de grabación de la microSD
│   ├── decisiones/                  # ADR: una decisión por archivo
│   ├── sesiones/                    # resumen y evidencias de cada sesión de trabajo
│   └── referencias/                 # guía PDF del curso 26/27
└── herramientas/agentes_ecc/        # agentes globales de robótica + instalador
```

## Preparar tu ordenador (cada miembro del equipo)

El proyecto se apoya en una **instalación manual de [ECC](https://github.com/affaan-m/ECC)**
en Claude Code y/o Codex.

1. Instala ECC una sola vez, siguiendo su README. No mezcles el plugin con la instalación manual.
2. Clona este repo e instala los cuatro agentes globales de robótica:
   ```bash
   bash herramientas/agentes_ecc/install.sh --global          # vista previa
   bash herramientas/agentes_ecc/install.sh --global --apply  # copia
   ```
   Los agentes del proyecto (`.claude/agents/`, `.codex/agents/`) ya vienen en el repo.
3. Abre Claude Code o Codex en la raíz del repo y empieza por:
   > Estamos en D0. Usa `robotica-architecture` para la misión, `robotica-hardware` para las
   > incertidumbres del PiCar-X y `greenhouse-rag` para definir preguntas y corpus; integra sus
   > resultados en un ADR. Sin código ni montaje.

## Normas del repo

- **Nada de contraseñas, claves SSH, tokens ni números de serie** en commits ni actas.
- Cada decisión relevante → un ADR en [`docs/decisiones/`](docs/decisiones/).
- Cada sesión → un resumen en [`docs/sesiones/`](docs/sesiones/).
- Las copias de seguridad de la microSD **no** van al repo (pesan GB); guardadlas en un disco externo.
- Rama por tarea y pull request a `main`; commits `feat:`, `fix:`, `docs:`, `test:`, `chore:`.
