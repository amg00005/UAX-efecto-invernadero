# 0002 — Agentes y skills de Claude Code dentro del repositorio

- **Fecha:** 2026-10-22
- **Estado:** aceptada
- **Puerta:** D0 (herramientas de trabajo; no afecta al hardware)
- **Validada por:** _pendiente_

## Contexto

El equipo quiere que todos tengan los mismos agentes y skills a lo largo del proyecto, empezando por
ECC. ECC trae 71 agentes y 311 skills: instalarlo entero en el proyecto llenaría el contexto y
mezclaría temas ajenos (pagos, redes sociales, otros lenguajes). También se pidió valorar **Soup**.

## Decisión

Copiar al repo (`.claude/agents/`, `.claude/skills/`) una **selección revisada**:
15 agentes y 23 skills de ECC, 4 skills de robotics-agent-skills, 2 de superpowers y 2 de
anthropics/skills. Catálogo completo en [`../AGENTES_Y_SKILLS.md`](../AGENTES_Y_SKILLS.md).
Una herramienta por función cuando hay solapes. Soup queda descartada.

## Criterios

- Encaja con alguna capa o puerta del proyecto.
- Licencia permisiva (MIT/Apache-2.0) y repositorio activo.
- Sin instaladores remotos (`curl | bash`), claves de API ni acciones autónomas externas.
- Revisada antes de copiar; las licencias se conservan en `.claude/licencias/`.

## Fuentes (versión copiada)

| Fuente | Commit | Fecha |
|--------|--------|-------|
| [affaan-m/ECC](https://github.com/affaan-m/ECC) | `90606c8` | 2026-10-20 |
| [arpitg1304/robotics-agent-skills](https://github.com/arpitg1304/robotics-agent-skills) | `f9bc546` | 2026-08-11 |
| [obra/superpowers](https://github.com/obra/superpowers) | `2ce8aa1` | 2026-10-21 |
| [anthropics/skills](https://github.com/anthropics/skills) | `dbd4588` | 2026-10-09 |
| [trailofbits/skills](https://github.com/trailofbits/skills) | `1e0cb77` | 2026-10-22 |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | `aeac41d` | 2026-10-13 |

**Ampliación (22-10-2026, 23:15):** se añaden `modern-python` y `property-based-testing` (Trail of
Bits), `source-driven-development` (addyosmani) y `robotics-security` (robotics-agent-skills).
Total: 35 skills. De Trail of Bits se copian solo las carpetas de skills, sin sus hooks.

## Supuestos

- Los miembros con ECC instalado globalmente tendrán nombres duplicados con los mismos archivos.
- Las skills de robótica incluyen mucho contenido de ROS que no aplica.

## Pruebas / evidencia

- [ ] Abrir Claude Code en el repo y comprobar que aparecen los agentes (`/agents`) y las skills.
- [ ] Usar `python-reviewer` y `systematic-debugging` en la primera tarea de código y anotar el resultado.

## Cómo revertirla

Borrar las carpetas copiadas de `.claude/agents/` y `.claude/skills/` (las propias del proyecto
son `picarx-integration`, `plant-vision`, `greenhouse-rag` y `greenhouse-app-data`).
