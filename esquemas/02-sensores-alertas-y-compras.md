# 02 — Sensores, alertas y compras

**Estado:** requisitos y opciones; no hay pieza nueva comprada ni interfaz aprobada.

## Matriz de instrumentación

| Variable/función | Disponible según hoja/foto | Qué mide y dónde | Recomendación |
|---|---|---|---|
| Seguimiento de línea/suelo | Módulo de grises de 3 canales anunciado | Contraste bajo el coche; no es odometría ni detector de desnivel validado | Usar como guiado en pista con contraste; ensayar suelo real |
| Obstáculo frontal | Ultrasonido anunciado | Distancia frontal solo dentro de cobertura/rango que se midan | Mantener como ayuda; considerar ToF frontal/laterales o bumpers tras analizar puntos ciegos |
| Imagen | Cámara pan/tilt anunciada; modelo/cable no confirmados | Apariencia/identidad/estado visible | Confirmar módulo/cable CSI de Pi5, FOV y montaje; marcador por ejemplar |
| Temperatura + humedad relativa de aire | No aparece sensor dedicado confirmado | Ambiente de zona | Comprar módulo digital combinado I²C de fabricante con ficha (p. ej. SHT31/35 breakout); ubicación protegida de sol, rocío y calor de Pi |
| Luz | No aparece sensor de luz confirmado | Iluminancia ambiental en punto/orientación | Añadir luxómetro digital si el objetivo es luz ambiental; si se requiere luz fotosintética, sensor PAR/PPFD, pues lux no equivale a PAR |
| Humedad de sustrato | No aparece sensor confirmado | Una maceta concreta | Opcional por planta prioritaria; sensor capacitivo con interfaz compatible y calibración por sustrato. No reutilizar lectura de zona |
| Temperatura de hoja/sustrato | No aparece | Superficie o sustrato concreto | No comprar inicialmente salvo pregunta de investigación que lo justifique |

Las recomendaciones de producto son clases de componente, no autorización de cableado. Antes de
comprar/conectar: revisar datasheet, dirección/bus, rango lógico, consumo, ADC disponible, conectores,
calibración, protección ambiental y compatibilidad con revisión HAT real.

## Orden de compra sugerido

1. **Paquete mínimo ambiental:** sensor combinado temperatura/humedad relativa + sensor de luz,
   ambos documentados para zona. Elegir modelos tras identificar bus y sitio de montaje.
2. **Para atribuir riego:** sensor capacitivo de sustrato de laboratorio/aficionado compatible,
   solo si se acuerda medir una o más macetas y se puede calibrar. Para varias plantas se requiere
   uno por punto medido o un método manual registrado.
3. **Para cubrir obstáculos:** sensor ToF con campo de visión apropiado y/o bumper físico,
   únicamente después de dibujar las dimensiones y analizar altura/ancho de obstáculos y laterales.
4. **Para sistema sostenido:** solución de refrigeración compatible con HAT y estructura, fuente
   USB-C conforme a Pi 5 en modo escritorio/banco y corte físico adecuado para la actuación. Verificar
   potencia antes de seleccionar; no asumir que la salida HAT alimenta todo.
5. **Para datos:** medio externo para copia restaurable; no llenar la SD con imágenes ni respaldos.

## Flujo de medida y alerta

```mermaid
flowchart LR
  S[Sensor con ID y ubicación] --> R[Leer valor + unidad + hora]
  R --> Q{Dato válido, fresco y calibrado?}
  Q -- No --> U[Marcar desconocido / sensor en fallo]
  Q -- Sí --> C[Guardar ámbito: zona o maceta]
  C --> RULE[Regla versionada para cultivo/contexto]
  RULE --> E{Condición de riesgo demostrada?}
  E -- Sí --> A[Alerta revisable con valor, ventana, regla y fuente]
  E -- No --> N[Estado normal o sin evidencia suficiente]
  U --> APP[App + historial]
  A --> APP
  N --> APP
```

Si la medición es vieja, inválida o de ubicación incierta, la app debe mostrar «sin dato fiable» y no
convertirlo en normalidad.
