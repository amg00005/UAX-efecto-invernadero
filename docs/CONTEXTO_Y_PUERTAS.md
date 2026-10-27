# Contexto operativo y puertas del proyecto

## Confirmado

- Caja SunFounder PiCar-X; Raspberry Pi 5 de 16 GB; microSD Kingston de 64 GB.
- Las fotos confirman cajas/hoja del kit, no el contenido pieza a pieza, el montaje, el arranque de la SD ni la instalación de Raspberry Pi OS.
- Código propio Python/Bash, sin ROS. Rufus en Windows y Raspberry Pi OS 64-bit con escritorio como imagen de trabajo.
- Misión candidata: 4–6 plantas identificadas, ruta corta marcada, fotos comparables, sensores de
  ambiente de zona, app con alertas explicables e historial por ejemplar, y RAG con citas y
  abstención.

## Pendiente de inspección física

Serigrafía/revisión Robot HAT; batería y cargador (salida y conectores); módulo y cable de cámara;
refrigeración y espacio; esquema de corte de potencia de actuación; plano, suelo, luz, agua y altura
de plantas; y sensores reales de temperatura, humedad, luz y, si se usan, humedad de sustrato.

## Puertas

| Puerta | Evidencia para continuar |
|---|---|
| D0 Misión | Plano del espacio, plantas, estaciones, operador, modos, exclusiones, variables a medir, ámbito de cada medida y criterios de éxito. |
| D1 Hardware | Inventario real, esquemas y fichas de esa revisión, selección y calibración prevista de sensores, presupuesto eléctrico/térmico y plan de paro. |
| D2 Base | SD Rufus, primer arranque aislado **sin Robot HAT ni actuadores**, alimentación adecuada y copia restaurable fuera de SD. |
| D3 Datos | Robot HAT desmontada. Fichas, fotos manuales, medidas con unidad/ámbito/calidad, app Python con alertas explicables, corpus curado, RAG con citas y casos de abstención; sin acceso HAT. Stack UI/servicio pendiente de decisión. |
| D4 Percepción | Cámara fija/inmóvil identificada y fotos repetibles, confianza y negativos; tracción físicamente inhibida/desconectada y Robot HAT desmontada. |
| D5 Actuación | Solo tras cerrar D1; ruedas elevadas, servo y motores limitados, corte físico, timeout independiente de Python, movimiento residual y realimentación de parada ensayados ante fallos. |
| D6 Rondas | Recinto protegido, operador presente, movimiento lento en ruta validada, exclusiones/puntos ciegos registrados, paradas ante obstáculos y recuperación registrada. |

Cada puerta se cierra con una entrada en `docs/sesiones/` que nombra a quien la firma, la fecha y la evidencia; un agente o un diagrama no cierran una puerta. **Prueba del corte:** los ensayos de corte físico y caducidad con ruedas elevadas son parte de **D5** (tabla de arriba; vigente). [ADR-D1-001](decisiones/ADR-D1-001-seguridad-termica-y-alimentacion.md) exige además esa prueba para cerrar D1, lo que obligaría a energizar la actuación antes de D2. [ADR 0006](decisiones/0006-estados-de-parada-y-secuencia-de-ensayos.md) (**propuesta pendiente**) propone que D1 se cierre solo con el **diseño** del corte. Mientras no se decida, el punto «Paro físico» de D1 queda abierto y, en ningún caso, D1 ni D2 autorizan energizar la actuación.

No usar valores de tensión, umbrales, velocidades ni timeout de otra revisión como si fueran medidas del coche. `STOP_REQUESTED` no es parada confirmada; sin realimentación independiente el estado de inmovilidad es `UNKNOWN`, y `UNKNOWN` bloquea D6 y cualquier movimiento fuera del banco (el ensayo D5 con ruedas elevadas es donde se busca esa evidencia) hasta validar en banco una alternativa observable. En D6 solo se fotografía con `IMMOBILITY_VERIFIED`. Las pruebas en suelo mojado esperan a evaluar la protección frente al agua del montaje real. Un bloqueo de Python no puede depender de que Python envíe la parada. El RAG nunca gobierna actuación.

Este documento es la referencia canónica para estado y puertas. `docs/Diseno_Proyecto_Robotica_Invernadero.md` es un antecedente de arquitectura y no prevalece si contradice estas puertas; sus elecciones de UI/API siguen sin cerrar.

## Fuentes del proyecto

Diseño canónico en `esquemas/` (00–08) y decisiones en `docs/decisiones/`; preguntas abiertas en `docs/PREGUNTAS_ABIERTAS.md`. Antecedentes: `DISENO_PREVIO.md`, `INVENTARIO_FOTOS_2026-10-22.md`, `LECTURA_GUIA_2026-10-22.md`, `PASO_01_MICROSD.md` y la guía PDF entregada. La documentación oficial de SunFounder y Raspberry Pi prevalece para hardware de la revisión real; cualquier conflicto se documenta antes de instalar o cablear.
