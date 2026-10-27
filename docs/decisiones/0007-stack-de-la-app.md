# 0007 — Stack de la app web (propuesta)

- **Fecha:** 27-10-2026
- **Estado:** propuesta. Se acepta al cerrar los requisitos de acceso de D3.
- **Puerta:** D3
- **Validada por:** pendiente

## Contexto

`esquemas/05` deja abierta la elección entre Streamlit, FastAPI u otra opción. Pero otros documentos ya daban
una por hecha:
- `Diseno_Proyecto…md` usa Streamlit en el lanzador `04_run_app.sh`;
- `Repositorios…md` dice «Streamlit primero, FastAPI después»;
- `AGENTES_Y_SKILLS.md` habla de FastAPI + Jinja2/HTMX.

Los requisitos propuestos en ADR 0004 y 0005 (pendientes de aceptar) son:
- autenticación y roles si se abre a la LAN;
- auditoría de cada escritura;
- un solo escritor de SQLite;
- un IPC futuro limitado con `robotd`;
- nada de PWM, GPIO ni shell.

## Decisión propuesta

- **Una sola app Python con FastAPI y plantillas Jinja2** renderizadas en el servidor, con el mínimo de JavaScript.
- **Un único stack.** No se implementan dos stacks en paralelo.
- **Streamlit se descarta para V1.** Su modelo de reejecución del script complica lo siguiente (su soporte de autenticación en la versión que se fijara queda **por verificar**; la decisión no depende de ello):
  - los roles;
  - la auditoría por petición;
  - un contrato de API estable para el futuro IPC.
- **El RAG es un módulo de la misma app**, no un servicio aparte. Solo se separa si un ADR y el benchmark B5 lo justifican.

## Supuestos

Pocos usuarios, red local y la Pi como servidor. Hay que verificarlo con el benchmark B1/B2 y los requisitos del equipo.

## Fuentes

Requisitos internos de ADR 0004/0005 y `esquemas/05`.
La documentación de FastAPI/Jinja2 se consultará al implementar. No se ha verificado aquí ninguna versión.

## Pruebas / evidencia

- Prototipo D3 en la Pi:
  - acceso sin credenciales → 401;
  - escritura auditada;
  - latencia y temperatura con B1.

## Cómo revertirla

Si el equipo prioriza la rapidez de prototipo sin acceso por LAN, puede aceptar Streamlit en solo `localhost` mediante un
ADR que sustituya a este. Nunca deben convivir los dos stacks.
