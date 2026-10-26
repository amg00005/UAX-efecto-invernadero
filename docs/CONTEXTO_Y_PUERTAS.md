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
| D3 Datos | Fichas, fotos manuales, medidas con unidad/ámbito/calidad, app Python con alertas explicables, corpus curado, RAG con citas y casos de abstención; sin acceso HAT. Stack UI/servicio pendiente de decisión. |
| D4 Percepción | Cámara fija/inmóvil identificada y fotos repetibles, confianza y negativos; tracción físicamente inhibida/desconectada. |
| D5 Actuación | Solo tras cerrar D1; ruedas elevadas, servo y motores limitados, corte físico, timeout independiente de Python, movimiento residual y realimentación de parada ensayados ante fallos. |
| D6 Rondas | Recinto protegido, operador presente, movimiento lento en ruta validada, exclusiones/puntos ciegos registrados, paradas ante obstáculos y recuperación registrada. |

No usar valores de tensión, umbrales, velocidades ni timeout de otra revisión como si fueran medidas del coche. `STOP_REQUESTED` no es parada confirmada; sin realimentación independiente el estado de inmovilidad es `UNKNOWN`. Un bloqueo de Python no puede depender de que Python envíe la parada. El RAG nunca gobierna actuación.

Este documento es la referencia canónica para estado y puertas. `docs/Diseno_Proyecto_Robotica_Invernadero.md` es un antecedente de arquitectura y no prevalece si contradice estas puertas; sus elecciones de UI/API siguen sin cerrar.

## Fuentes del proyecto

Ver `DISENO_PREVIO.md`, `INVENTARIO_FOTOS_2026-10-22.md`, `LECTURA_GUIA_2026-10-22.md`, `PASO_01_MICROSD.md` y la guía PDF entregada. La documentación oficial de SunFounder y Raspberry Pi prevalece para hardware de la revisión real; cualquier conflicto se documenta antes de instalar o cablear.
