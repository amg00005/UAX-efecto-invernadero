# Efecto Invernadero

Proyecto de robótica de la UAX (curso 2026/27): un robot móvil de inspección para un invernadero y una aplicación web local con asistencia trazable. El sistema combina datos ambientales, fotografías e historial de cada planta para señalar riesgos y explicar qué evidencia los respalda.

**Estado (27-10-2026): puertas D0–D1, diseño e inventario.** El robot no está montado y el sistema operativo no está verificado. No hay movimiento autorizado. El siguiente paso es cerrar inventario, fuente de alimentación y refrigeración. La grabación de la microSD puede adelantarse; el primer arranque espera a que la fuente y la refrigeración queden identificadas.

## Alcance

Cada planta tiene una etiqueta estable (por ejemplo `PL-003`). El robot recorre una ruta corta con estaciones conocidas, se detiene ante cada ejemplar, identifica la etiqueta, registra ambiente de zona cuando los sensores estén seleccionados y calibrados, y guarda fotografías comparables en el expediente. Una medida de zona no se presenta como medida de una maceta. Si la visión y la estación se contradicen, la visita queda pendiente de revisión.

La aplicación muestra estado, histórico, alertas, comparador de fotos y salud de sensores y robot. El asistente recupera el historial y el contexto de la especie, cita las fuentes y se abstiene cuando la evidencia falta, es antigua o se contradice.

Queda fuera de la V1: navegación libre, garantía de detección de plagas u obstáculos, humedad de sustrato inferida desde una foto, riego o contacto con las plantas, y cualquier movimiento sin supervisión humana. El asistente y la aplicación no envían órdenes a los motores.

## Hardware y software

| Elemento | Detalle |
|----------|---------|
| Robot | Kit SunFounder PiCar-X. El contenido y la revisión de la Robot HAT no están inventariados. |
| Ordenador | Raspberry Pi 5, 16 GB |
| Almacenamiento | microSD Kingston 64 GB |
| Sistema | Raspberry Pi OS 64-bit con escritorio (Debian Trixie), a grabar con Rufus. Decidido en ADR 0001; instalación no verificada. |
| Código | Python y Bash, sin ROS |

La arquitectura prevista tiene seis capas: control y navegación con parada segura, percepción, datos locales, reglas de riesgo, aplicación web y recuperación con citas. El marco de la interfaz y de la API queda pendiente de ADR.

## Plan de trabajo

El avance se organiza en puertas D0–D6. No se abre la siguiente sin la evidencia de la anterior. El detalle, los procedimientos de grabación y arranque, y el uso de agentes están en la documentación, todo almacenado en el drive conjunto(solicitar acceso a Lorenzo):

- Puertas y evidencia: [`docs/CONTEXTO_Y_PUERTAS.md`](docs/CONTEXTO_Y_PUERTAS.md)
- Grabación de la microSD: [`docs/Guia_Paso_01_Rufus_PiCarX.md`](docs/Guia_Paso_01_Rufus_PiCarX.md)
- Preguntas abiertas: [`docs/PREGUNTAS_ABIERTAS.md`](docs/PREGUNTAS_ABIERTAS.md)
- Agentes y skills: [`docs/AGENTES_Y_SKILLS.md`](docs/AGENTES_Y_SKILLS.md)
- Decisiones: [`docs/decisiones/`](docs/decisiones/)
- Sesiones: [`docs/sesiones/`](docs/sesiones/)

| Puerta | Contenido |
|--------|-----------|
| D0–D1 | Misión, variables, inventario, fuente, refrigeración y corte de motores |
| D2 | Grabación de la microSD, primer arranque sin HAT y acceso remoto |
| D3 | Expedientes, API, aplicación y asistente con fotos manuales |
| D4 | Cámara y etiquetas con tracción inhibida |
| D5 | Banco: servos, parada, fallos y obstáculo, con ruedas en el aire |
| D6 | Rondas lentas y supervisadas solo en ruta validada |

## Puesta en marcha del repositorio

1. Solicitar acceso a `amg00005` y clonar `https://github.com/amg00005/UAX-efecto-invernadero.git`.

## Normas

- No versionar contraseñas, claves SSH, tokens ni números de serie.
- Cada decisión relevante va a un ADR en `docs/decisiones/`.
- Cada sesión usa `docs/sesiones/PLANTILLA_SESION.md`. Toda publicación a GitHub incluye ese registro en la misma rama o pull request. El procedimiento está en [`docs/ordenes/README.md`](docs/ordenes/README.md).
- Las imágenes de la microSD no entran en el repositorio.
- Una rama por tarea y pull request hacia `main`. Prefijos de commit: `feat:`, `fix:`, `docs:`, `test:`, `chore:`.