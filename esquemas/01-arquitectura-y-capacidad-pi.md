# 01 — Arquitectura y capacidad de Raspberry Pi

**Estado:** arquitectura propuesta; cargas y periféricos reales pendientes de medir.

## Despliegue lógico

```mermaid
flowchart LR
  subgraph ROBOT[PiCar-X y Raspberry Pi 5]
    S[Sensores de ambiente y chasis] --> ING[Adquisición Python]
    CAM[Cámara] --> VIS[Captura y visión Python]
    ING --> DOM[Modelo de eventos y reglas de riesgo]
    VIS --> DOM
    CTRL[FUTURO D5+ · control determinista Python] --> HAT[Adaptador Robot HAT]
    SAFE[Requisito por diseñar · corte/timeout independiente] -. no representa circuito real .-> HAT
    DOM --> DB[(SQLite + índice textual)]
    DOM --> IMG[(Fotos originales y derivados)]
    DB --> RET[Recuperación por planta y fechas]
    RET --> GEN[Generación RAG opcional]
    DB --> APP[App web Python]
    IMG --> APP
    GEN --> APP
  end
  OP[Operador en red local] <--> APP
  GEN -. si Pi no supera pruebas .-> PC[Portátil/servidor local opcional]
  PC -. respuesta con evidencias; no actúa .-> APP
```

## Qué cabe razonablemente en la Pi 5 de 16 GB

| Función | Decisión inicial | Condición/limitación |
|---|---|---|
| Lectura periódica de unos pocos sensores | Adecuada | Frecuencia baja; driver y bus dependen de sensores/revisión real |
| Captura de fotografías y marcador/QR | Adecuada por etapas | Validar cámara/cable; captura en parada |
| App Python, SQLite y reglas | Adecuada para prototipo por etapas | Framework/proceso UI/API pendiente de ADR; limitar escritura, imágenes y acceso de red |
| Comparación visual clásica / clasificación pequeña | Posible | Dataset acotado; medir latencia, RAM y temperatura sostenida |
| Detección continua de objetos/vídeo | No baseline | Exigiría medir aceleración, fps, calor, energía y cobertura; el kit no promete ello |
| Entrenamiento de visión profunda | Fuera de la Pi como flujo normal | Preparar/entrenar en PC; ejecutar modelo cuantizado solo tras benchmark |
| RAG estructurado y búsqueda FTS | Adecuado | SQLite y corpus pequeño, citación ligada a IDs |
| Generación LLM local | Opcional experimental | 16 GB no son un acelerador; medir calidad/latencia/RAM/calor. Usar portátil local si conviene |
| Control y seguridad | Separados de visión/RAG | Prioridad determinista; el corte y timeout deben tener protección física independiente probada |

No usar el valor de RAM como garantía de rendimiento. La microSD de 64 GB exige cuota y política de
retención para originales, copias fuera del medio y monitorización de espacio.

## Capas de software propio

Todo código propio en Python y Bash:

- `hardware`: adaptadores de cámara, HAT y sensores; bibliotecas de fabricante encapsuladas.
- `sensing`: lectura tipada, calibración, validez, timestamp y calidad.
- `vision`: etiquetas, especies acotadas, calidad, comparación y abstención visual.
- `mission`: estaciones, ruta y secuencia de visita.
- `safety`: precondiciones, estados, inhibición y eventos; sin sustituir hardware de seguridad.
- `risk`: reglas explícitas por cultivo y datos vigentes.
- `data`: SQLite, originales, hashes, exportación y retención.
- `rag`: recuperación, citas, comparación de evidencias y generador desacoplado.
- `app`: D3 pantallas y datos; una futura solicitud de ronda queda bloqueada hasta D5/D6. Sin PWM/GPIO/shell.
- `ops`: registro, preflight, salud, copia y restauración.

Los `.sh` serán lanzadores reproducibles (por ejemplo `00_preflight.sh`, `01_sensors_check.sh`,
`02_camera_check.sh`, `03_app.sh`, `04_backup.sh`, `05_restore_test.sh`). Nombres ilustrativos,
aún no scripts ejecutables. El lanzador de robot se bloquea hasta D5.
