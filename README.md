# Efecto Invernadero 🌱🤖

Proyecto de robótica de la UAX (curso 2026/27): un **robot móvil de inspección para un
invernadero** que combina datos ambientales, fotografías e historial de cada planta, y una
**aplicación web con IA trazable** para detectar riesgos y explicar qué evidencia los respalda.

> **Estado actual (27-10-2026): fase D0–D1 — diseño e inventario.** El robot aún no está montado ni
> tiene sistema operativo verificado; no hay movimiento autorizado. Siguiente paso: cerrar D0/D1
> (inventario, fuente y refrigeración). Grabar la microSD ([Paso 1](#paso-1--grabar-la-microsd-d2)) puede
> adelantarse; el primer arranque (D2) espera a la fuente y la refrigeración identificadas en D1.

---

## ¿De qué va el proyecto?

En un invernadero hay varias plantas, cada una con una etiqueta (por ejemplo `PL-003`). Hoy, saber
cómo ha evolucionado una planta exige ir, mirarla y apuntarlo a mano. Nuestro robot lo automatiza:

1. **Recorre** una ruta corta marcada, con estaciones conocidas, y se detiene ante cada planta.
   Detecta un obstáculo como evento de seguridad: para, lo registra y avisa; no ejecuta esquiva libre
   ni continúa sin una política validada.
2. **Identifica cada ejemplar** por etiqueta o marcador y lo contrasta con la estación. La visión
   puede proponer la especie con una confianza, pero una clasificación visual no sustituye una
   identidad estable. Si hay contradicción, la visita queda *pendiente de revisión*.
3. **Mide y registra** temperatura, humedad relativa y luz de la zona cuando los sensores reales se
   hayan seleccionado, instalado y calibrado. Una medida ambiental no se presenta como medida de una
   maceta; la humedad de sustrato requiere un sensor o medida de esa maceta concreta.
4. **Hace fotos comparables** y las guarda en el expediente de la planta, junto con fecha, estación,
   calidad, cuidados registrados, mediciones e incidencias.
5. Una **app web local** muestra el estado y el histórico por planta, alertas de riesgo explicables,
   comparador de fotos y la salud de los sensores y del robot.
6. Un asistente **RAG** responde preguntas como *«¿Qué ha cambiado en PL-003 y qué evidencias son
   compatibles con ese cambio?»* combinando el historial con contexto curado de su especie. Cita las
   fuentes y los datos usados; si falta evidencia, es antigua o se contradice, se abstiene en vez de
   inventar una causa o un diagnóstico.

**Lo que NO hace (V1):** navegar libremente por espacios desconocidos, garantizar la detección de
todas las plagas u obstáculos, deducir la humedad de sustrato desde una foto, regar o tocar las
plantas, ni moverse sin una persona supervisando.

### Hardware

| Pieza | Detalle |
|-------|---------|
| Robot | Caja/hoja SunFounder **PiCar-X** anuncia chasis, Robot HAT, 2 motores, 3 servos, cámara, ultrasonidos y sensores de suelo; contenido/revisión no inventariados aún |
| Ordenador | **Raspberry Pi 5, 16 GB** |
| Almacenamiento | microSD Kingston **64 GB** |
| Sistema | **Raspberry Pi OS 64-bit** con escritorio (Debian Trixie), a grabar con **Rufus** (decidido en ADR 0001; aún no verificado instalado) |
| Software | Código propio en **Python y Bash, sin ROS** |

### Arquitectura en 6 capas

| Capa | Qué hace | Tecnología prevista |
|------|----------|---------------------|
| 1. Control y navegación | Seguir una ruta validada, detectar fallos/obstáculos y parar de forma segura | `robot-hat`, `picar-x` (SunFounder) detrás de un adaptador propio |
| 2. Percepción y sensores | Leer marcador, capturar imágenes y registrar ambiente de zona | Cámara + sensores a seleccionar y calibrar |
| 3. Datos | Guardar expedientes, visitas, mediciones y fotos de cada planta | Python + base local; elección UI/API pendiente de ADR y requisitos |
| 4. Reglas de riesgo | Señalar umbrales o tendencias configurados con evidencia | Reglas Python, datos con unidad, calidad y fecha |
| 5. App web | Vista general, fichas, alertas, cronología y comparador | Servida desde Python al navegador; framework pendiente |
| 6. RAG | Responder preguntas con citas sobre el historial y especie confirmada | Recuperación de documentos + modelo de lenguaje |

El RAG y la app **nunca** dan órdenes a los motores: solo un proceso controla la tracción.

---

## Pasos a seguir

Trabajamos por **puertas** (D0–D6): no se pasa a la siguiente sin la evidencia de la anterior.
Detalle de cada puerta en [`docs/CONTEXTO_Y_PUERTAS.md`](docs/CONTEXTO_Y_PUERTAS.md). Al terminar
cada paso: anotarlo en [`docs/sesiones/`](docs/sesiones/) y, si se ha decidido algo, en un ADR en
[`docs/decisiones/`](docs/decisiones/).

### Paso 0 — Misión e inventario (D0–D1)

- [ ] Definir el espacio: plano, número de plantas (4–6), estaciones de parada, luz y suelo.
- [ ] Definir qué variables se medirán (temperatura, humedad relativa, luz y posibles medidas de
  maceta), su ámbito, unidad, frecuencia y el riesgo que cada una ayuda a detectar.
- [ ] Definir quién supervisa, criterios de éxito y lo que queda fuera de la V1.
- [ ] Abrir el kit e inventariar cada pieza; fotografiar la **versión de la Robot HAT** (V4x, V44+ o V5: sin suponerla).
- [ ] Revisar la etiqueta del cargador y contrastarla con el manual oficial aplicable a la Pi y con la ruta real. La recomendación genérica de Pi 5 no identifica la fuente del equipo ni autoriza alimentación conjunta con HAT.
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

- [ ] Insertar la microSD en la Pi 5 (contactos hacia la placa). **Sin Robot HAT ni actuadores.**
- [ ] Antes de alimentar: comprobar la etiqueta de la fuente USB-C y la refrigeración instalada (D1).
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
- [ ] Base de datos y API local con expediente, mediciones de zona o maceta y calidad del dato.
- [ ] App web: vista general, ficha, cronología, comparador y alertas que indiquen su evidencia.
- [ ] RAG con citas, más una batería de preguntas de prueba que incluya casos en los que debe
  responder «no hay datos» o «no se puede atribuir esta causa».

### Paso 4 — Cámara y etiquetas (D4)

- [ ] Identificar módulo/cable de cámara y probar captura fija con tracción físicamente inhibida/desconectada; no conectar/desconectar CSI energizado. No conectar HAT como parte automática de D4.
- [ ] Leer etiquetas con la cámara **con el coche quieto y los motores desactivados**.
- [ ] Fotos repetibles; probar también con etiquetas ilegibles, ausentes o contradictorias.
- [ ] Evaluar la clasificación de especies solo contra las especies conocidas del invernadero, con
  confianza, negativos y revisión humana; nunca como única prueba de identidad.

### Paso 5 — Pruebas de banco (D5)

- [ ] Calibrar servos y motores con las **ruedas en el aire**.
- [ ] Velocidad limitada, parada física probada y *timeout* que no dependa de Python.
- [ ] Ensayar fallos: batería baja, cámara desconectada, programa colgado.
- [ ] Ensayar detección de obstáculo, parada, registro del evento y recuperación únicamente si se
  ha validado físicamente.
- [ ] Revisión de seguridad con el agente `robotica-safety-review` antes de habilitar movimiento.

### Paso 6 — Rondas supervisadas (D6)

- [ ] Recorrido lento y supervisado solo dentro de la ruta validada, en un espacio protegido y con una
  persona presente; solo con inmovilidad verificable (`UNKNOWN` bloquea D6) y en suelo seco
  (mojado bloqueado hasta evaluar la protección frente al agua).
- [ ] Registrar exclusiones y puntos ciegos de la ruta.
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

**Agentes (19 en `.claude/agents/`, más 4 `robotica-*` globales)**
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
├── esquemas/                        # diseño canónico: documentos 00–08 y láminas SVG 01–13
├── docs/
│   ├── CONTEXTO_Y_PUERTAS.md        # puertas D0–D6 y evidencia de cada una (canónico)
│   ├── PREGUNTAS_ABIERTAS.md        # Q1–Q21 pendientes y evidencia que cierra cada una
│   ├── COMANDOS_DEL_PROYECTO.md     # encargos y comandos por puerta
│   ├── ORQUESTACION.md              # cómo usar el equipo de agentes
│   ├── AGENTES_Y_SKILLS.md          # catálogo de agentes y skills por paso
│   ├── Diseno_Proyecto_Robotica_Invernadero.md
│   ├── Repositorios_Proyecto_Robotica_Invernadero.md
│   ├── Guia_Paso_01_Rufus_PiCarX.md # grabación de la microSD paso a paso
│   ├── decisiones/                  # ADR: una decisión por archivo
│   ├── sesiones/                    # resumen y evidencias de cada sesión
│   │   └── PLANTILLA_SESION.md      # plantilla obligatoria para sesiones/publicaciones
│   ├── ordenes/                     # protocolo para sesiones y publicaciones a GitHub
│   └── referencias/                 # guía PDF del curso 26/27
└── herramientas/agentes_ecc/        # agentes globales de robótica + instalador
```

## Normas del repo

- **Nunca** subir contraseñas, claves SSH, tokens ni números de serie.
- Cada decisión importante → un ADR en [`docs/decisiones/`](docs/decisiones/).
- Cada sesión de trabajo → un registro en [`docs/sesiones/`](docs/sesiones/), usando [`PLANTILLA_SESION.md`](docs/sesiones/PLANTILLA_SESION.md).
- **Cada publicación a GitHub debe incluir su registro de sesión en la misma rama/PR.** Anotar qué se hizo, retos encontrados y cómo se resolvieron, comprobaciones, archivos publicados y el método/nombre con que se publicó (rama, título del commit y del PR, y enlace o identificador cuando exista). Si se desconoce el SHA antes del push, no inventarlo: completarlo después, cuando GitHub lo asigne. Procedimiento: [`docs/ordenes/README.md`](docs/ordenes/README.md).
- Las copias de la microSD **no** van al repo (pesan GB): a un disco externo.
- Una rama por tarea y *pull request* a `main`. Commits con prefijo `feat:`, `fix:`, `docs:`, `test:` o `chore:`.
