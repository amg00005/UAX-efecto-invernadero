# 02 — Sensores, alertas y compras

**Estado:** requisitos y opciones; no hay pieza nueva comprada ni interfaz aprobada.

## Matriz de instrumentación

| Variable/función | Estado de evidencia | Qué mide y dónde | Recomendación / bloqueo de interfaz |
|---|---|---|---|
| Seguimiento de línea/suelo | Hoja del kit lo anuncia; pieza no inspeccionada | Contraste bajo el coche; no es odometría ni detector de desnivel validado | Usar como guiado solo tras inventario y ensayo; pinout/interfaz dependen de HAT real |
| Obstáculo frontal | Hoja del kit lo anuncia; pieza no inspeccionada | Distancia frontal solo dentro de cobertura/rango que se midan | Mantener como ayuda; estudiar puntos ciegos. No da seguridad omnidireccional |
| Imagen | Kit/hoja anuncian cámara pan/tilt; módulo y cable reales no inspeccionados | Apariencia/identidad/estado visible | Identificar módulo, sensor, cable/extremos (CSI 15/22 según piezas), orientación, FOV y montaje; no conectar en vivo |
| Temperatura + humedad relativa de aire | No aparece sensor dedicado confirmado | Ambiente de zona | Comprar módulo digital combinado I²C de fabricante con ficha (p. ej. SHT31/35 breakout); ubicación protegida de sol, rocío y calor de Pi |
| Luz | No aparece sensor de luz confirmado | Iluminancia ambiental en punto/orientación | Añadir luxómetro digital si el objetivo es luz ambiental; si se requiere luz fotosintética, sensor PAR/PPFD, pues lux no equivale a PAR |
| Humedad de sustrato | No aparece sensor confirmado | Una maceta concreta | Opcional por planta prioritaria; sensor capacitivo con interfaz compatible y calibración por sustrato. No reutilizar lectura de zona |
| Temperatura de hoja/sustrato | No aparece | Superficie o sustrato concreto | No comprar inicialmente salvo pregunta de investigación que lo justifique |

Las recomendaciones son opciones, no BOM aprobada ni compra autorizada. No fijar pin/cable ni comprar
por interfaz asumida. Antes de comprar/conectar: identificar revisión HAT; revisar datasheet, bus,
dirección, niveles lógicos, consumo, ADC, conector, calibración, protección ambiental y compatibilidad.
Registrar por candidato estado `IDEA` → `INTERFAZ_VERIFICADA` → `APROBADO_D1` → `COMPRADO` → `VALIDADO`;
no avanzar estados por inferencia desde la caja o guía.

El SHT31/35 es un **ejemplo** de candidato, no una elección: su bus (I²C), niveles lógicos y
compatibilidad dependen de la HAT real. Para un invernadero el candidato necesita además protección
frente a condensación y radiación (filtro o escudo), una referencia de calibración y un plan de deriva
con humedad alta.

**Decisión pendiente (Q15):** ¿el sensor ambiental va en una estación fija o en el robot? Montado en el
robot da lecturas puntuales que cambian con la ruta y se calientan con la Pi y la batería; no forma una
serie de zona. La propuesta de diseño es **estación fija por zona**, salvo que D0 justifique otra cosa.

## Compras clasificadas (nada autorizado; la auditoría del 27-10-2026 las clasifica)

| Elemento | Clase | Incertidumbre que resuelve / bloqueo |
|---|---|---|
| Corte físico de la actuación (pulsador que desenergiza) | Imprescindible para seguridad | Parada independiente de Python; topología según HAT real (Q1, Q8) |
| Caducidad externa de la actuación | Imprescindible para seguridad | Python muerto o congelado (Q9); diseño tras Q1 |
| Fusible o protección de línea de batería | Imprescindible para seguridad | Cortocircuito del pack; valor según pack y HAT (Q3) |
| Cargador externo adecuado al pack (química y celdas por confirmar, Q3) o procedimiento supervisado | Imprescindible para seguridad | ADR-D1-001 prohíbe cargar en el chasis sin supervisión (Q3) |
| Bolsa o contenedor para la batería (Li-ion según la ficha del kit; confirmar con la etiqueta, Q3) | Imprescindible para seguridad | Carga y almacenaje |
| Medidor de tensión/corriente USB y DC; termómetro externo | Imprescindible para los ensayos D1/D5 | Picos de corriente y dominios térmicos que no son el SoC |
| Refrigeración activa compatible con la HAT | Imprescindible antes de carga sostenida | Throttling del SoC (Q6) |
| Fuente USB-C de 5 V/5 A para la Pi (recomendación oficial de Raspberry Pi), si la actual no lo acredita | Imprescindible para D2 | Subtensión y límite USB (Q4) |
| Sensor T/HR de zona con escudo + sensor de lux | Necesario para la misión | Ambiente de zona (Q15) |
| Medio externo y segunda microSD | Necesario para la misión | Copia restaurable fuera de la SD |
| ToF o bumper | Necesario para D6 si el ensayo muestra huecos de cobertura | Obstáculos bajos y laterales |
| Sensor PAR/PPFD, sensor de sustrato, encoders | Mejora opcional | Pregunta agronómica, riego por maceta, odometría |
| Temperatura de hoja o sustrato; audio | No justificado en V1 | — |
| Cable de cámara de 22 a 15 pines | Solo si la inspección del cable falla (Q5) | Compatibilidad con Pi 5 |

## Flujo de medida y alerta

```mermaid
flowchart LR
  S[Sensor con ID, ubicación y calibración] --> R[Leer con timeout · supervisor fuera del hilo]
  R --> G[Guardar SIEMPRE con calidad: VALID / STALE / INVALID / UNKNOWN · ámbito zone o plant_pot]
  G --> Q{VALID y vigente?}
  Q -- No --> U[UNKNOWN · «sin dato fiable» + alerta de sistema]
  Q -- Sí --> RULE[Regla versionada · de zona o de ejemplar]
  RULE --> I[INSUFICIENTE · ventana sin datos suficientes]
  RULE --> N[NORMAL · solo con dato VALID y regla evaluada]
  RULE --> A[ALERTA OPEN · valor, regla, ventana y fuente]
  U --> APP[App + historial]
  I --> APP
  N --> APP
  A --> APP
```

Si la medición es vieja, inválida o de ubicación incierta, la app muestra «sin dato fiable» y no la
convierte en normalidad. La frescura se **recalcula al mostrar**: un sensor que deja de enviar no genera
lecturas, así que su último valor pasa a `STALE` por edad y se abre una alerta de sistema. Edad máxima,
ventana e histéresis: PENDIENTES de ficha y medida. Ciclo de alertas en
[ADR 0005](../docs/decisiones/0005-datos-persistencia-acceso-y-retencion.md).
