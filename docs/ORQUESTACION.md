# Cómo usar el equipo de agentes

| Trabajo | Agentes especializados | Resultado esperado |
|---|---|---|
| Alcance y arquitectura | `robotica-architecture`, `robotica-hardware` | Requisitos, diagrama, ADR, dependencias y bloqueos. |
| Imagen/arranque/operación | `robotica-ops`, `robotica-hardware` | Procedimiento por etapas, copia y prueba de restauración. |
| Integración de PiCar-X | `picarx-integration`, `robotica-safety-review` | Contratos de adaptadores y pruebas de banco antes de movimiento. |
| Visión y datos | `plant-vision`, `greenhouse-app-data` | Captura, esquema y aceptación sobre fotografías reales. |
| RAG | `greenhouse-rag`, `greenhouse-app-data` | Recuperación por plant_id, corpus, citas y evaluación. |
| Implementación | ECC implementer/backend + agente específico pertinente | Python/Bash acotado a la puerta abierta. |
| Verificación y revisión | ECC verifier/reviewer + `robotica-safety-review` | Pruebas, hallazgos priorizados, bloqueo o pase a la siguiente puerta. |

El principal delega solo tareas independientes, como máximo tres a la vez. Cada agente lee instrucciones del proyecto. Los agentes consultivos no editan. Implementación y revisión son etapas separadas; no se aprueba movimiento por una respuesta textual.

Ejemplo para Codex o Claude Code: «Estamos en D0. Usa robotica-architecture para la misión, robotica-hardware para incertidumbres del PiCar-X y greenhouse-rag para definir preguntas y corpus; integra sus resultados en un ADR. Sin código ni montaje». Después: «Con D3 aceptada, usa el implementador ECC para la ficha y el historial, y greenhouse-app-data para revisar el contrato; ejecuta las pruebas pertinentes y entrega el handoff».

Handoff mínimo: objetivo, fuentes/archivos consultados, supuestos, cambios propuestos o hechos, pruebas realizadas, bloqueos y siguiente decisión. Los agentes pueden discrepar; el principal resuelve con evidencia y actualiza el ADR.
