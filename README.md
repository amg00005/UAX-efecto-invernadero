# Efecto Invernadero 🌱🤖

Proyecto de robótica de la UAX (curso 2026/27): un **coche robot que inspecciona las plantas de un
invernadero**, les hace fotos y guarda su historial, y una **aplicación web con IA** para consultar
ese historial.

> **Estado actual (22-10-2026): fase D0 — diseño e inventario.** El robot aún no está montado ni
> tiene sistema operativo; no hay movimiento autorizado. Siguiente paso: [Paso 1](#paso-1--grabar-la-microsd-d2).

---

## ¿De qué va el proyecto?

En un invernadero hay varias plantas, cada una con una etiqueta (por ejemplo `PL-003`). Hoy, saber
cómo ha evolucionado una planta exige ir, mirarla y apuntarlo a mano. Nuestro robot lo automatiza:

1. **Recorre** una ruta corta marcada en el suelo y **se para** delante de cada planta.
2. **Lee la etiqueta** con la cámara para saber qué planta es. Si no puede leerla, no adivina: la
   visita queda como *pendiente de revisión*.
3. **Hace fotos comparables** (mismo encuadre y luz) y las guarda en el **expediente** de esa planta,
   junto con la fecha, los riegos, las podas y las observaciones.
4. Una **app web local** (en el navegador, dentro de la red del invernadero) muestra una vista
   general, la ficha de cada planta, su cronología y un comparador de fotos.
5. Un asistente **RAG** responde preguntas como *«¿Qué ha cambiado en PL-003 desde la semana
   pasada?»* combinando el historial con documentos de cultivo. **Siempre cita de dónde sale cada
   dato** y, si faltan datos, lo dice en lugar de inventar. No emite diagnósticos automáticos.

**Lo que NO hace (V1):** navegar libremente por espacios desconocidos, regar ni tocar las plantas,
ni moverse sin una persona supervisando.

### Hardware

| Pieza | Detalle |
|-------|---------|
| Robot | Kit SunFounder **PiCar-X** (chasis, Robot HAT, 2 motores, 3 servos, cámara, ultrasonidos, sensores de suelo) |
| Ordenador | **Raspberry Pi 5, 16 GB** |
| Almacenamiento | microSD Kingston **64 GB** |
| Sistema | **Raspberry Pi OS 64-bit** con escritorio (Debian Trixie), grabado con **Rufus** |
| Software | Código propio en **Python y Bash, sin ROS** |

### Arquitectura en 5 capas

| Capa | Qué hace | Tecnología prevista |
|------|----------|---------------------|
| 1. Control y navegación | Mover el coche por la ruta y pararlo ante cada planta | `robot-hat`, `picar-x` (SunFounder) detrás de un adaptador propio |
| 2. Visión | Leer la etiqueta y tomar las fotos | Cámara del kit + OpenCV |
| 3. Datos | Guardar expedientes, visitas y fotos de cada planta | API local (FastAPI) + base de datos local |
| 4. App web | Vista general, fichas, cronología, comparador | Servida desde Python al navegador |
| 5. RAG | Responder preguntas con citas sobre el historial | Recuperación de documentos + modelo de lenguaje |

El RAG y la app **nunca** dan órdenes a los motores: solo un proceso controla la tracción.

---

## Pasos a seguir

Trabajamos por **puertas** (D0–D6): no se pasa a la siguiente sin la evidencia de la anterior.
Detalle de cada puerta en [`docs/CONTEXTO_Y_PUERTAS.md`](docs/CONTEXTO_Y_PUERTAS.md). Al terminar
cada paso: anotarlo en [`docs/sesiones/`](docs/sesiones/) y, si se ha decidido algo, en un ADR en
[`docs/decisiones/`](docs/decisiones/).

### Paso 0 — Misión e inventario (D0–D1)

- [ ] Definir el espacio: plano, número de plantas (4–6), estaciones de parada, luz y suelo.
- [ ] Definir quién supervisa, criterios de éxito y lo que queda fuera de la V1.
- [ ] Abrir el kit e inventariar cada pieza; fotografiar la **versión de la Robot HAT** (V4 o V5).
- [ ] Revisar la etiqueta del **cargador USB-C** (la Pi 5 necesita 5 V / 5 A, 27 W).
- [ ] Comprobar batería, cable de cámara (22 pines para Pi 5) y refrigeración (*Active Cooler*).
- [ ] Decidir cómo se corta la potencia de los motores en caso de fallo.

Referencias: [`INVENTARIO_FOTOS_2026-10-22.md`](INVENTARIO_FOTOS_2026-10-22.md),
[`DISENO_PREVIO.md`](DISENO_PREVIO.md), [`docs/Diseno_Proyecto_Robotica_Invernadero.md`](docs/Diseno_Proyecto_Robotica_Invernadero.md).

### Paso 1 — Grabar la microSD (D2)

Guía completa: [`docs/Guia_Paso_01_Rufus_PiCarX.md`](docs/Guia_Paso_01_Rufus_PiCarX.md).

- [ ] Descargar **Raspberry Pi OS (64-bit)** con escritorio (`2026-10-06-raspios-trixie-arm64.img.xz`)
  desde la [web oficial](https://www.raspberrypi.com/software/operating-systems/) y
  [Rufus](https://rufus.ie/es/).
- [ ] Comprobar la descarga en PowerShell y compararla con el SHA-256 oficial:
  ```powershell
  Get-FileHash -Algorithm SHA256 "C:\Users\TU_USUARIO\Downloads\2026-10-06-raspios-trixie-arm64.img.xz"
  # debe dar 976766570BEE2AAF3047DD78649CFE82ABB8FE9687B7F15030CD533BA4E9F7A9
  ```
- [ ] En Rufus: **Dispositivo** = la microSD (comprobar la letra de unidad), **Selección** = el
  `.img.xz`, modo **imagen de disco/DD**, **Empezar**. Se borra todo lo que hubiera en la tarjeta.
- [ ] Al terminar, **cancelar** los avisos de Windows que piden formatear y expulsar la tarjeta.
- [ ] Anotar el resultado en [ADR 0001](docs/decisiones/0001-sistema-operativo-y-grabacion.md).

### Paso 2 — Primer arranque y acceso remoto (D2)

- [ ] Insertar la microSD en la Pi 5 (contactos hacia la placa). **Sin Robot HAT ni motores.**
- [ ] Conectar monitor (micro-HDMI), teclado, ratón y, al final, la fuente USB-C.
- [ ] En el asistente: idioma y región España/Madrid, teclado español, Wi-Fi, **usuario y contraseña
  propios** (no existe el usuario `pi` por defecto) y nombre del equipo.
- [ ] Activar SSH: *Preferences → Control Centre → Interfaces → SSH*.
- [ ] Desde el portátil (PowerShell): `ssh TU_USUARIO@NOMBRE_DEL_EQUIPO.local`.
- [ ] Instalar **VS Code** + extensión **Remote - SSH** y conectarse a la Pi para programar desde el portátil.
- [ ] Hacer una **copia de la tarjeta** en un disco externo y probar que se puede restaurar.

### Paso 3 — Datos, app y RAG con fotos manuales (D3)

Antes de que el robot se mueva, construimos la parte de software con fotos hechas a mano:

- [ ] Fichas de 4–6 plantas y fotos manuales de cada una.
- [ ] Base de datos y API local con el expediente por planta.
- [ ] App web: vista general, ficha, cronología, comparador.
- [ ] RAG con citas, más una batería de preguntas de prueba que incluya casos en los que debe
  responder «no hay datos».

### Paso 4 — Cámara y etiquetas (D4)

- [ ] Instalar las librerías de SunFounder y conectar la Robot HAT y la cámara.
- [ ] Leer etiquetas con la cámara **con el coche quieto y los motores desactivados**.
- [ ] Fotos repetibles; probar también con etiquetas ilegibles o ausentes.

### Paso 5 — Pruebas de banco (D5)

- [ ] Calibrar servos y motores con las **ruedas en el aire**.
- [ ] Velocidad limitada, parada física probada y *timeout* que no dependa de Python.
- [ ] Ensayar fallos: batería baja, cámara desconectada, programa colgado.
- [ ] Revisión de seguridad con el agente `robotica-safety-review` antes de habilitar movimiento.

### Paso 6 — Rondas supervisadas (D6)

- [ ] Recorrido lento en un espacio protegido, siempre con una persona presente.
- [ ] Registrar cada ronda, fallos y cómo se recuperó.

---

## Preparar tu ordenador (cada miembro del equipo)

1. Pedir acceso al repo a `amg00005` y clonarlo:
   ```bash
   git clone https://github.com/amg00005/UAX-efecto-invernadero.git
   cd UAX-efecto-invernadero
   ```
2. Instalar [Claude Code](https://claude.com/claude-code) (y/o Codex) y
   [ECC](https://github.com/affaan-m/ECC) **una sola vez**, siguiendo su README (instalación
   manual; no mezclar con el plugin).
3. Instalar los agentes globales de robótica:
   ```bash
   bash herramientas/agentes_ecc/install.sh --global          # vista previa
   bash herramientas/agentes_ecc/install.sh --global --apply  # copia
   ```
4. Abrir Claude Code en la carpeta del repo. Los agentes y skills del proyecto ya vienen incluidos;
   qué usar en cada paso está en [`docs/AGENTES_Y_SKILLS.md`](docs/AGENTES_Y_SKILLS.md).

Ejemplo de primera petición a Claude:

> Estamos en D0. Usa `robotica-architecture` para la misión, `robotica-hardware` para las
> incertidumbres del PiCar-X y `greenhouse-rag` para definir preguntas y corpus; integra sus
> resultados en un ADR. Sin código ni montaje.

---

## Agentes y skills de Claude que tenemos

Vienen dentro del repo (`.claude/`) y Claude los usa al abrirlo en esta carpeta. Las **skills** se
activan solas según la tarea; a los **agentes** se les llama por su nombre («usa `python-reviewer`…»).

**Agentes (19)**
- **Del proyecto:** `picarx-integration`, `plant-vision`, `greenhouse-rag` y `greenhouse-app-data`,
  uno por capa, y `robotica-*` (arquitectura, hardware, operación y seguridad).
- **De ECC:** `planner` (planificar), `tdd-guide` (tests primero), `python-reviewer` y
  `code-reviewer` (revisar código), `security-reviewer`, `rag-pipeline-reviewer` (citas del RAG) y otros.

**Skills (35)**

| Para… | Skills |
|-------|--------|
| Planificar y decidir | `architecture-decision-records`, `context-and-decisions`, `intent-driven-development`, `change-impact`, `source-driven-development`, `search-first` |
| Programar en Python y probar | `modern-python`, `python-patterns`, `tdd-workflow`, `python-testing`, `property-based-testing`, `error-handling`, `hexagonal-architecture` |
| Robótica y seguridad | `robotics-design-patterns`, `robotics-software-principles`, `robotics-testing`, `robot-perception`, `robotics-security`, `safety-guard` |
| Datos, app web y RAG | `fastapi-patterns`, `api-design`, `eval-harness`, `regex-vs-llm-structured-text`, `content-hash-cache-pattern`, `webapp-testing` |
| Revisar y depurar | `verification-loop`, `verification-before-completion`, `systematic-debugging`, `security-review`, `security-scan` |
| Git y documentación | `git-workflow`, `conventional-commit-review`, `living-docs-governance`, `docs-governance`, `skill-creator` |

Detalle de cada una y en qué paso usarla: [`docs/AGENTES_Y_SKILLS.md`](docs/AGENTES_Y_SKILLS.md).

---

## Mapa del repositorio

```
.
├── README.md                        # este archivo
├── AGENTS.md / CLAUDE.md            # reglas del proyecto para Claude Code y Codex
├── .claude/agents/                  # 19 agentes: propios + selección de ECC
├── .claude/skills/                  # 35 skills: ECC, robótica, superpowers, Anthropic, Trail of Bits
├── .codex/                          # agentes del proyecto para Codex
├── DISENO_PREVIO.md                 # diseño inicial
├── IDEAS_RAG.md                     # ideas para el asistente RAG
├── INVENTARIO_FOTOS_2026-10-22.md   # inventario provisional del hardware
├── LECTURA_GUIA_2026-10-22.md       # lectura de la guía del curso
├── PASO_01_MICROSD.md               # resumen del paso de la microSD
├── docs/
│   ├── CONTEXTO_Y_PUERTAS.md        # puertas D0–D6 y evidencia de cada una
│   ├── ORQUESTACION.md              # cómo usar el equipo de agentes
│   ├── AGENTES_Y_SKILLS.md          # catálogo de agentes y skills por paso
│   ├── Diseno_Proyecto_Robotica_Invernadero.md
│   ├── Repositorios_Proyecto_Robotica_Invernadero.md
│   ├── Guia_Paso_01_Rufus_PiCarX.md # grabación de la microSD paso a paso
│   ├── decisiones/                  # ADR: una decisión por archivo
│   ├── sesiones/                    # resumen y evidencias de cada sesión
│   └── referencias/                 # guía PDF del curso 26/27
└── herramientas/agentes_ecc/        # agentes globales de robótica + instalador
```

## Normas del repo

- **Nunca** subir contraseñas, claves SSH, tokens ni números de serie.
- Cada decisión importante → un ADR en [`docs/decisiones/`](docs/decisiones/).
- Cada sesión de trabajo → un resumen en [`docs/sesiones/`](docs/sesiones/).
- Las copias de la microSD **no** van al repo (pesan GB): a un disco externo.
- Una rama por tarea y *pull request* a `main`. Commits con prefijo `feat:`, `fix:`, `docs:`, `test:` o `chore:`.
