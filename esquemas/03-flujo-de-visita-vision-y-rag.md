# 03 — Visita, visión y RAG

```mermaid
sequenceDiagram
  participant O as Operador
  participant A as App Python
  participant M as Misión/control
  participant S as Sensores
  participant V as Cámara/visión
  participant D as Datos SQLite + originales
  participant R as Recuperación/RAG
  O->>A: Solicita ronda autorizada
  A->>M: ID de ruta (sin PWM)
  M->>M: Preflight local y tramo validado
  M->>S: Captura ambiental y de navegación
  S-->>M: Valor + unidad + frescura + estado
  alt sensor crítico u obstáculo inválido
    M-->>A: Parada enclavada y motivo
  else estación alcanzada y detenido
    M->>V: Capturar imagen
    V->>V: Calidad + marcador + sugerencia de especie
    V->>D: Original, hash, metadatos y observaciones
    S->>D: Medidas con ámbito zona/maceta
    D-->>A: Visita y evidencia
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
