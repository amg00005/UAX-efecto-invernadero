# Órdenes de trabajo y publicaciones a GitHub

Estas instrucciones son permanentes para cualquier persona o agente que trabaje en el repositorio.
Complementan `AGENTS.md` y el apartado **Normas del repo** del `README.md`.

## Obligatorio al cerrar una sesión

1. Crear una entrada nueva dentro de `docs/sesiones/` a partir de
   [`PLANTILLA_SESION.md`](../sesiones/PLANTILLA_SESION.md). Usar un nombre estable como
   `AAAA-MM-DD-tema-breve.md`; no sobrescribir el resumen de otra sesión.
2. Explicar el objetivo y resultado, qué archivos/cambios se hicieron, los retos encontrados y cómo
   se resolvieron, verificaciones ejecutadas y las que quedaron pendientes.
3. Indicar con precisión qué quedó sin hacer y si alguna prueba depende de hardware real.
4. No registrar secretos, contraseñas, tokens, claves SSH, IPs privadas sensibles ni números de serie.

## Obligatorio para cada subida/publicación

- El registro de sesión correspondiente se sube **junto con los cambios de esa tarea**, dentro de la
  misma rama y pull request (o el mismo commit si el proyecto autorizó otro flujo). No subir primero
  el código y dejar la sesión para “algún día”.
- En “Identificación de publicación” anotar:
  - Rama de trabajo y rama destino.
  - Método: pull request o push directo autorizado.
  - Título de commit (`docs: ...`, `feat: ...`, etc.) y, si hay PR, su título, número y enlace.
  - SHA o enlace del commit publicado cuando GitHub ya lo haya asignado.
- El SHA del commit que contiene su propio registro no se conoce antes de crear ese commit. No
  adivinarlo: anotar rama y título antes de publicar y completar el SHA/URL al conocerlo, en el mismo
  PR antes de merge si es posible, o en un registro posterior de seguimiento.
- Si no hubo publicación, decirlo explícitamente y dejar sus datos como **Pendiente — no publicado**.
- Antes de publicar, revisar `git status`, diff, pruebas, archivos grandes y secretos; incluir solo
  los cambios propios de la tarea. No incluir copias de la SD, credenciales ni datos personales.

## Orden recomendado de trabajo

1. Leer `AGENTS.md`, el contexto/puertas y los documentos del área.
2. Acordar objetivo, alcance, dependencias, evidencia de aceptación y puerta D0–D6 aplicable.
3. Implementar o documentar únicamente lo autorizado; preservar cambios preexistentes del equipo.
4. Ejecutar comprobaciones proporcionadas y registrar sus resultados reales.
5. Completar el registro de sesión y revisarlo junto con el diff.
6. Publicar solo con autorización del responsable del repositorio y registrar identificadores/enlaces.

Este protocolo no autoriza por sí mismo commits, pushes, instalaciones ni cambios físicos. Para
robótica, respetar siempre las puertas y prohibiciones de `AGENTS.md` y
`docs/CONTEXTO_Y_PUERTAS.md`.
