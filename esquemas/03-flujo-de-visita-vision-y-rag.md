# 03 — Visita, visión y RAG

```mermaid
sequenceDiagram
  participant O as Operador
  participant A as App Python
  participant M as Misión/control futuro D5+
  participant S as Sensores
  participant V as Cámara/visión
  participant D as Datos SQLite + originales
  participant R as Recuperación/RAG
  Note over O,D: Fase actual D0/D1: diseño e inventario; no movimiento autorizado
  O->>A: D3 registra datos/fotos manuales
  A->>D: Ficha, medida con ámbito o imagen manual
  D-->>A: Validación de campos/procedencia
  Note over O,V: D4 futuro: operador captura con cámara fija e inmóvil; tracción inhibida/desconectada
  O->>V: Identifica plant_id y estación; captura manual
  V->>V: Calidad + marcador + sugerencia de especie
  V->>D: Original, hash, metadatos y observaciones
  Note over A,M: Solicitud de ronda solo se diseña para D5+; no se implementa en D3/D4
  opt Futuro D5/D6 tras aprobación y ensayo físico
    O->>A: Nueva autorización explícita por segmento
    A->>M: request_id + route_version + TTL
    M->>S: Lecturas con vigencia/estado
    alt fallo/obstáculo/sensor crítico inválido
      M-->>A: STOP_REQUESTED; inmovilidad UNKNOWN salvo feedback independiente validado
    else estación alcanzada
      M->>V: Solo tras estado de parada definido por evidencia validada
      V->>D: Captura vinculada a visita
    end
  end
  O->>A: Pregunta por plant_id
  A->>R: Consulta acotada
  R->>D: Historial, medidas, cuidados, fotos comparables
  R->>R: Fuentes curadas de especie confirmada
  R-->>A: Conclusión limitada, citas o abstención
```

## Contrato de identidad y visión

- La estación + QR/marcador resuelven `plant_id`; si discrepan, no atribuir foto ni evento.
- La visión estima especie entre clases conocidas o devuelve «desconocida», confianza y versión.
- Inferencia de enfermedad es hipótesis: separar «observado en imagen» de «posibles explicaciones».
- Comparar solo fotos con planta/ángulo/fecha/calidad suficientemente compatibles. Con sombras,
  desenfoque o cambio de encuadre, indicar que no son comparables.
- Mantener original, hash, modelo, umbral/versión y cualquier revisión humana.

## Contrato de conclusión

Orden de evidencia: observación visual → medición (incluida área espacial) → cuidados registrados →
condiciones y necesidades documentadas de especie confirmada → hipótesis compatibles y limitaciones.

Ejemplo aceptable: «Se observan hojas caídas en la foto del día X. La humedad relativa de zona estuvo
por debajo de la regla configurada durante Y, fuente Z. No hay medida de humedad de la maceta; por
tanto, los datos no permiten atribuir el decaimiento a falta de riego».

La ausencia de registro no demuestra que un cuidado no ocurrió. Citas deben abrir evidencia recuperada;
si identidad, frescura, calidad o correlación no bastan, abstenerse y pedir verificación humana.
