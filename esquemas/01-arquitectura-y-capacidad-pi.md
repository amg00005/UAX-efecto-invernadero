# 01 — Arquitectura y capacidad de Raspberry Pi

**Estado:** arquitectura propuesta; cargas y periféricos reales pendientes de medir.

## Despliegue lógico

```mermaid
flowchart LR
  subgraph PI[Raspberry Pi 5 · placa y SO sin verificar]
    subgraph D3[D3 · app de datos · usuario sin grupos de bus]
      ING[Adquisición · sensores ambientales] --> DB[(Repositorio único · SQLite + originales)]
      DB <--> DOM[Reglas · risk]
      VIS[Captura · Picamera2 · D4] --> DB
      DB --> RET[Recuperación por plant_id + validación de citas]
      RET --> APP[App web]
      DB --> APP
    end
    subgraph D5[FUTURO D5+ · BLOQUEADO · otro usuario]
      SUP[robotd · supervisor de estados] --> ADP[Adaptador HAT · único importador del SDK]
    end
    APP -. intención + request_id + TTL · STOP .-> SUP
  end
  S[Sensores ambientales · por seleccionar] --> ING
  CAM[Cámara del kit · por verificar] --> VIS
  OP[Operador] <--> APP
  ADP -.-> HAT[Robot HAT + actuadores · revisión pendiente]
  CUT[Corte físico + caducidad externa · Q8/Q9] -->|desenergiza sin Python| HAT
  RET -. generación opcional, solo con ADR de egreso .-> PC[Portátil local opcional]
```

La lámina 01 dibuja un diagrama equivalente (sin el portátil opcional). Los sensores del chasis (ultrasonido y grises) pertenecen al
HAT y solo los leería `robotd` en D5+; no entran en la app D3.

## Qué cabe razonablemente en la Pi 5 de 16 GB

| Función | Decisión inicial | Condición/limitación |
|---|---|---|
| Lectura periódica de unos pocos sensores | Adecuada | Frecuencia baja; driver y bus dependen de sensores/revisión real |
| Captura de fotografías y marcador/QR | Adecuada por etapas | Validar cámara/cable; captura en parada |
| App Python, SQLite y reglas | Adecuada para prototipo por etapas | Framework/proceso UI/API: propuesta ADR 0007, pendiente de aceptar; limitar escritura, imágenes y acceso de red |
| Comparación visual clásica / clasificación pequeña | Posible | Dataset acotado; medir latencia, RAM y temperatura sostenida |
| Detección continua de objetos/vídeo | No baseline | Exigiría medir aceleración, fps, calor, energía y cobertura; el kit no promete ello |
| Entrenamiento de visión profunda | Fuera de la Pi como flujo normal | Preparar/entrenar en PC; ejecutar modelo cuantizado solo tras benchmark |
| RAG estructurado y búsqueda FTS | Adecuado en principio (hipótesis) | SQLite y corpus pequeño, citación ligada a IDs; medir con B5. La generación de texto es otra fila |
| Generación LLM local | Opcional experimental | 16 GB no son un acelerador; medir calidad/latencia/RAM/calor. Usar portátil local si conviene |
| Control y seguridad | Separados de visión/RAG | Prioridad determinista; el corte y timeout deben tener protección física independiente probada |

No usar el valor de RAM como garantía de rendimiento. La microSD de 64 GB exige cuota y política de
retención para originales, copias fuera del medio y monitorización de espacio.

## Benchmarks propuestos (no ejecutados; criterios PENDIENTES)

| ID | Qué medir en la Pi real |
|---|---|
| B1 | Térmico sostenido con la carga prevista: `measure_temp`, `get_throttled`, frecuencia; sin throttling (ADR-D1-001) |
| B2 | microSD de pruebas: commit SQLite p50/p99, `fsync` de foto, MB por foto y por día |
| B3 | Jitter del bucle periódico con y sin visión, RAG y copia |
| B4 | Cámara: tiempo de captura, RAM, apertura desde dos procesos |
| B5 | RAG: FTS5 con el corpus real; si hay LLM local, tokens/s, RAM pico y temperatura |
| B6 | Memoria: RSS por proceso y qué proceso elige el OOM killer |
| B7 | Recuperación: `kill -9` y corte durante escritura; integridad y vuelta a `INHIBITED` |
| B8 | Copia en caliente y restauración en otro destino, con hashes |

Lámina 07 resume esta clasificación.

## Capas de software propio

Todo código propio en Python y Bash:

Nombres de paquete canónicos: los de [08](08-procesos-python-bash.md).

- `hardware`: adaptador del HAT, solo dentro del futuro `robotd`; biblioteca del fabricante encapsulada (ADR 0004).
- `sensing`: lectura tipada de sensores ambientales, calibración, validez, timestamp y calidad.
- `perception`: captura con Picamera2, etiquetas, especies acotadas, calidad, comparación y abstención visual.
- `mission`: estaciones, ruta y secuencia de visita.
- `safety`: precondiciones, estados, inhibición y eventos; sin sustituir hardware de seguridad.
- `risk`: reglas explícitas por cultivo y datos vigentes.
- `data`: SQLite, originales, hashes, exportación y retención.
- `rag`: recuperación, citas, comparación de evidencias y generador desacoplado.
- `app`: D3 pantallas y datos; una futura solicitud de ronda queda bloqueada hasta D5/D6. Sin PWM/GPIO/shell.
- `ops`: registro, preflight, salud, copia y restauración.

Los `.sh` serán lanzadores reproducibles con los nombres canónicos de [08](08-procesos-python-bash.md)
y `docs/COMANDOS_DEL_PROYECTO.md` (`00_preflight.sh`, `01_camera_check.sh`, `02_capture_station.sh`,
`04_run_app.sh`, `07_backup.sh`, `08_restore_test.sh`…). Aún no son scripts ejecutables. El lanzador de
robot se bloquea hasta D5.
