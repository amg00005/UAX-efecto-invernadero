# Registro de decisiones (ADR)

Una decisión por archivo: `NNNN-titulo-corto.md`. No se borran; si una decisión cambia, se crea otra
que la sustituye y se marca la antigua como «Sustituida por NNNN».

## Plantilla

```markdown
# NNNN — Título

- **Fecha:**
- **Estado:** propuesta | aceptada | sustituida por NNNN
- **Puerta:** D0…D6
- **Validada por:**

## Contexto
## Decisión
## Supuestos
## Fuentes
## Pruebas / evidencia
## Cómo revertirla
```

## Índice

| ADR | Título | Estado |
|-----|--------|--------|
| [0001](0001-sistema-operativo-y-grabacion.md) | Raspberry Pi OS 64-bit grabado con Rufus | aceptada (pendiente de validar) |
| [0002](0002-agentes-y-skills.md) | Agentes y skills de Claude Code dentro del repositorio | aceptada |
| [0003](0003-monitorizacion-ambiental-alertas-y-autonomia-acotada.md) | Monitorización ambiental, alertas y autonomía acotada | propuesta |
| [ADR-D1-001](ADR-D1-001-seguridad-termica-y-alimentacion.md) | Base de seguridad térmica y de alimentación (nombre histórico, fuera de la serie `NNNN`) | aceptada para D0–D1 (propuesta de trasladar la prueba de paro a D5 en 0006, pendiente) |
| [0004](0004-procesos-permisos-y-adaptador-hat.md) | Procesos, permisos y adaptador del Robot HAT | propuesta |
| [0005](0005-datos-persistencia-acceso-y-retencion.md) | Datos: persistencia, copias, acceso y retención | propuesta |
| [0006](0006-estados-de-parada-y-secuencia-de-ensayos.md) | Vocabulario de estados, parada y secuencia de ensayos | propuesta |
| [0007](0007-stack-de-la-app.md) | Stack de la app web | propuesta |

> `ADR-D1-001` conserva su nombre para no romper enlaces existentes; las decisiones nuevas siguen `NNNN`.
> 0001, 0003 y ADR-D1-001 son anteriores a esta plantilla completa (les faltan algunas secciones o usan
> otro texto de estado). Se conservan sin reescribir; se completarán cuando el equipo las revise o sustituya.
