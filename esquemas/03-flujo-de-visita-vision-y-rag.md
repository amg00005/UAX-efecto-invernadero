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
  Note over O,D: Fase actual D0/D1: diseño e inventario · no movimiento autorizado
  O->>A: D3 registra datos/fotos manuales
  A->>D: Ficha, medida con ámbito o imagen manual
  D-->>A: Validación de campos/procedencia
  Note over O,V: D4 futuro: operador captura con cámara fija e inmóvil · tracción inhibida/desconectada
  O->>V: Identifica plant_id y estación · captura manual
  V->>V: Calidad (si no basta: original INVALID y repetir) + marcador
  V->>D: Original, hash, CaptureSettings, identity_source y observaciones
  Note over A,M: Solicitud de ronda solo se diseña para D5+ · no se implementa en D3/D4
  opt Futuro D5/D6 tras aprobación y ensayo físico
    O->>A: Nueva autorización explícita por segmento
    A->>M: request_id + route_version + TTL
    M->>S: Lecturas con vigencia/estado
    alt fallo/obstáculo/sensor crítico inválido
      M-->>A: STOP_REQUESTED · inmovilidad UNKNOWN salvo feedback independiente validado
    else estación alcanzada
      M->>V: Solo con ACTUATION_INHIBITED evidenciado e IMMOBILITY_VERIFIED (con UNKNOWN no hay D6)
      V->>D: Captura vinculada a visita · nunca libera el siguiente tramo
    end
  end
  O->>A: Pregunta por un plant_id explícito
  A->>R: Consulta acotada
  R->>D: Filtro SQL por plant_id y vigencia ANTES de puntuar · historial, medidas, cuidados, fotos comparables
  R->>R: Fuentes curadas solo si la especie está confirmada por una persona
  R-->>A: observado · medido · hipótesis · qué falta · citas, o abstención con motivo
```

Láminas 03 (inspección y conclusión) y 12 (captura, consulta y ronda como flujos separados).

## Contrato de identidad y visión

| Estación vigente | Marcador leído | Resultado |
|---|---|---|
| Coincide con el marcador | Uno, legible | `VALID`: se atribuye; `identity_source` registra ambas fuentes |
| Existe | Ausente o ilegible | `REVIEW`: no se atribuye hasta revisión humana |
| No hay asignación vigente | Uno, legible | `REVIEW` |
| No coincide | Uno, legible | `UNKNOWN`: no se atribuye (posible maceta permutada) |
| Cualquiera | Varios marcadores en el encuadre | `UNKNOWN` |

- La revisión humana asigna mediante un evento con autor ligado al hash del original, o descarta. Nunca
  sobrescribe.
- La entrada del operador cuenta como una fuente; hacen falta dos (operador + marcador o asignación
  vigente). La visión no fija la identidad.
- **Sugerencia de especie desactivada** hasta pasar la puerta D4 con un conjunto de las especies reales
  y negativos (00 la condiciona a esa validación). Mientras tanto, la especie es la confirmada por una
  persona en `Plant`.
- La inferencia de enfermedad es hipótesis: separar «observado en imagen» de «posibles explicaciones».
- Calidad insuficiente (negra, borrosa, sobreexpuesta) o cámara no disponible: se guarda el original
  como `INVALID` si existe, `Visit` pasa a `CAPTURE_FAILED` y se repite la toma; nunca se atribuye.
- Comparar solo fotos con un perfil de comparabilidad versionado; con sombras, desenfoque o cambio de
  encuadre, indicar que no son comparables. Umbrales de nitidez, exposición y encuadre: PENDIENTES de
  una serie de calibración.
- **`CaptureSettings`** por foto (propuesta): cámara y sensor, exposición, ganancia, balance de blancos o
  ganancias de color, posición de enfoque si existe, pose del pan/tilt, carta de gris presente, versión del
  perfil de comparabilidad y `contains_person`. Exposición y balance fijos se configuran con Picamera2
  tras identificar la cámara (Q5). En D4 el pan/tilt se fija mecánicamente: sin la HAT los servos no
  sostienen el encuadre, y con el SDK activo se mueven al iniciar.
- Mantener original, hash, modelo, umbral/versión y cualquier revisión humana. Personas en la foto: se
  marcan y se excluyen del RAG; las copias exportadas van sin EXIF (ADR 0005).

## Contrato de conclusión

Orden de evidencia: observación visual → medición (incluida área espacial) → cuidados registrados →
condiciones y necesidades documentadas de especie confirmada → hipótesis compatibles y limitaciones.

Ejemplo aceptable: «Se observan hojas caídas en la foto del día X. La humedad relativa de zona estuvo
por debajo de la regla configurada durante Y, fuente Z. No hay medida de humedad de la maceta; por
tanto, los datos no permiten atribuir el decaimiento a falta de riego».

La ausencia de registro no demuestra que un cuidado no ocurrió. Citas deben abrir evidencia recuperada;
si identidad, frescura, calidad o correlación no bastan, abstenerse y pedir verificación humana.

## Contrato del RAG (propuesta)

- **Aislamiento:** consulta SQL con `plant_id` + vigencia de `StationAssignment` → conjunto de IDs → la
  búsqueda FTS solo puntúa dentro de ese conjunto. El prompt nunca filtra. En V1 no hay consultas de
  varias plantas.
- **Medidas de zona:** se vinculan a la planta a través de `Station → Zone` con vigencia, y la cita dice
  «zona Z, compartida por N plantas».
- **Salida estructurada:** `observado[]`, `medido[]`, `hipótesis_compatibles[]` (nunca en indicativo
  causal), `falta[]`, `citas[]`.
- **Citas:** cada una resuelve a `event_id`, hash de imagen o `chunk_id` + `content_hash` +
  `corpus_version`. Si una cita no está entre los IDs recuperados, se rechaza la respuesta entera y se
  abstiene con `INVALID_CITATION`. Que una cita respalde la frase lo comprueba una persona en la
  evaluación.
- **Motivos de abstención:** `ABSENT`, `STALE`, `CONFLICT`, `IDENTITY`, `INCOMPARABLE`,
  `SPECIES_UNCONFIRMED`, `INVALID_CITATION`; la plantilla dice qué falta y qué comprobación humana pide.
- **Corpus:** responsable de aprobación por nombrar (Q19), lista de organismos fiables por especie real
  tras D0, licencia revisada antes de indexar, versión y fecha de acceso por documento.
- **Seguridad:** generador sin herramientas ni acciones; notas y documentos se tratan como datos
  (delimitados); ningún dato sale de la red local sin ADR de egreso.

Casos mínimos de evaluación (redactar respuesta y evidencia de referencia **antes** de implementar):
último riego registrado; riego no registrado («sin registro», no «no se regó»); dos plantas de la misma
especie sin evidencia cruzada; asignación caducada; solo humedad de zona (no hablar de la maceta); medida
vieja (`STALE`); foto y medida contradictorias (`CONFLICT`); fotos no comparables; especie sin confirmar;
cita a un ID no recuperado; cita real que no respalda la frase; nota con instrucciones inyectadas;
pregunta causal («¿por qué se cae?»); pregunta sobre el manual del robot en una consulta botánica.
