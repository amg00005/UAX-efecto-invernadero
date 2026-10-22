# Equipo de agentes de robótica para Codex y Claude Code

> **En este repositorio:** los archivos de `project/` del paquete original ya están en la raíz del
> repo. Desde aquí usa solo la instalación global:
> `bash herramientas/agentes_ecc/install.sh --global --apply`. La opción `--project` del texto de
> abajo se refiere al paquete .zip original (v1.1, 22-10-2026).

Complemento de una instalación **manual existente de Everything Claude Code (ECC)**. Incluye cuatro agentes globales reutilizables, cuatro agentes del PiCar-X e instrucciones del proyecto. Conserva los agentes, habilidades y ajustes ECC ya instalados. No instala el plugin ECC, hooks, MCP, paquetes Python ni drivers.

## Contenido

| Nivel | Rol | Trabajo |
|---|---|---|
| Global | `robotica-architecture` | Misión, arquitectura, contratos, decisiones y diagramas. |
| Global | `robotica-hardware` | Revisión física, fichas y compatibilidad eléctrica. |
| Global | `robotica-ops` | Imagen, Python/Bash, despliegue, logs y copias. |
| Global | `robotica-safety-review` | Fallos, parada física y puertas de ensayo. |
| Proyecto | `picarx-integration` | Adaptadores del kit y pruebas de banco. |
| Proyecto | `plant-vision` | Identidad de planta y fotos comparables. |
| Proyecto | `greenhouse-rag` | Evidencia por ejemplar, citas y abstención. |
| Proyecto | `greenhouse-app-data` | Ficha, cronología, esquema de datos y app. |

Cada rol existe en formato Codex (`.toml`) y Claude Code (`.md`). Los agentes de diseño e investigación tienen instrucciones de consulta; el agente principal delega la implementación en los roles ECC que ya existan. `.codex/config.toml` limita la concurrencia a tres. `AGENTS.md` define el trabajo y `CLAUDE.md` lo importa para Claude.

## Instalación

En el ordenador donde ejecutas Codex y Claude Code, descomprime este paquete. Con **Git Bash o WSL** en Windows, revisa qué directorio interpreta cada herramienta como `HOME` antes de copiar. Ejecuta desde el directorio descomprimido:

```bash
bash install.sh --global --project "/ruta/al/repositorio/de/robotica"
bash install.sh --global --project "/ruta/al/repositorio/de/robotica" --apply
```

El primer comando muestra una vista previa; el segundo copia únicamente archivos nuevos. Si encuentra un archivo distinto con el mismo nombre, se detiene **antes de copiar nada**. En especial, fusiona a mano `.codex/config.toml` si ya existe; mantén los ajustes ECC vigentes y añade la sección `[agents]` según corresponda. Para instalar solo agentes globales: `bash install.sh --global --apply`. También puedes usar `project/` como repositorio inicial y añadir tu código allí.

Esto se instala en el **ordenador de desarrollo**, no en la Raspberry Pi. No ejecuta nada en el robot. La Raspberry Pi se prepara después de inventariar la revisión de HAT, cámara, alimentación y mecanismo de parada. El diseño de la arquitectura precede al montaje y a la escritura de scripts de control.

## Primer encargo

En Codex o Claude Code, desde la raíz del proyecto:

> Estamos en D0. Utiliza `robotica-architecture` para definir alcance y arquitectura, `robotica-hardware` para revisar las incertidumbres del PiCar-X y `greenhouse-rag` para definir la memoria por planta. Integra el resultado en diagramas compactos, ADR y contratos Python/Bash. No ejecutes comandos en el hardware ni autorices movimiento.

Continúa siguiendo `docs/CONTEXTO_Y_PUERTAS.md` y `docs/ORQUESTACION.md`. Hay documentación y notas previas en `project/`. Después de validar cada puerta, los agentes ECC implementadores escriben Python y `.sh`; los revisores comprueban el resultado. Si los nombres de roles ECC de tu instalación son distintos, ajusta únicamente las referencias en `AGENTS.md` y `docs/ORQUESTACION.md`.

## Fuentes de formato

- [Codex: subagents](https://developers.openai.com/codex/subagents) y [AGENTS.md](https://developers.openai.com/codex/guides/agents-md/).
- [Claude Code: custom subagents](https://code.claude.com/docs/en/sub-agents) y [memory](https://code.claude.com/docs/en/memory).
- [Everything Claude Code](https://github.com/affaan-m/ECC).

## Cambios v1.1 (22-10-2026)

- `project/.codex/config.toml`: sustituida la clave inexistente `max_concurrent_threads_per_session` por la documentada `agents.max_threads = 3`; eliminado `enabled` (los subagentes vienen activos por defecto).
- Los 8 agentes Codex (`.toml`) añaden `sandbox_mode = "read-only"`: en Codex los subagentes heredan el sandbox del principal, así que sin esta clave los agentes consultivos podían editar o ejecutar. En Claude Code ya eran de solo lectura por su lista `tools`.
- `INVENTARIO_FOTOS_2026-10-22.md`: anexo con la lectura de la hoja de montaje y los envases.

Paquete preparado el 22 de octubre de 2026. La ejecución contra el CLI concreto del usuario requiere el equipo donde están instalados Codex y Claude Code.
