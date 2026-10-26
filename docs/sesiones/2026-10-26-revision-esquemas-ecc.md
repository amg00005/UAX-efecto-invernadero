# Registro de sesión — 2026-10-26 · revisión de esquemas ECC

## Objetivo

Revisar con agentes ECC los esquemas/documentos del robot, resolver contradicciones sin habilitar
movimiento y mejorar los diagramas visuales usando solo hardware anunciado o verificado en evidencia.

## Trabajo realizado

- Cambios y archivos principales: se actualizaron los documentos `esquemas/00`–`08`, las láminas SVG
  04, 05, 06, 08 y 12, y se añadió la lámina 13 para hacer visible la diferencia entre orden de
  parada, inhibición física, evidencia de inmovilidad y rearme. También se alinearon
  `docs/CONTEXTO_Y_PUERTAS.md`, `README.md`, `docs/Diseno_Proyecto_Robotica_Invernadero.md` y el
  ADR de alimentación/térmica.
- Decisiones tomadas: `CONTEXTO_Y_PUERTAS.md` queda declarado como referencia canónica de fase;
  D2 sin HAT/actuadores, D3 datos manuales sin acceso HAT y D4 cámara fija/inmóvil con tracción
  inhibida/desconectada. Capturar no autoriza otro segmento. No se eligió framework UI/API ni
  revisión/tensión del Robot HAT.

## Retos y soluciones

| Reto / bloqueo | Cómo se investigó | Solución o decisión |
|---|---|---|
| Los documentos describían diferentes puertas y elección de UI | Auditorías ECC de arquitectura y lectura cruzada de contexto, esquemas y diseño previo | Canonizar contexto/puertas; marcar diseño anterior como no normativo y framework pendiente de ADR |
| Estado de “parada confirmada” no tenía evidencia independiente | Auditoría de seguridad y revisión de FSM/secuencia SVG | Distinguir `STOP_REQUESTED`, `ACTUATION_INHIBITED`, `IMMOBILITY_VERIFIED` y `UNKNOWN`; exigir pruebas físicas D5 |
| Tensiones y rutas de alimentación dependían de revisiones distintas | Auditoría de hardware y referencias de fabricante documentadas en ADR | No elegir batería/cableado ni conectar Pi USB-C junto con HAT/header sin identificar la revisión y manual exactos; separar temperatura por componente |
| Sin renderizador SVG instalado para inspección visual rasterizada | Búsqueda de utilidades locales disponibles | Validar XML, estructura, dimensiones y enlaces; dejar revisión de renderizado/impresión como pendiente |

## Verificación y evidencia

- Comprobaciones ejecutadas y resultado: `git diff --check` pasó; parseo XML de los 13 SVG y
  comprobación de `viewBox` pasó; enlaces relativos de los 15 Markdown modificados resolvieron.
  La primera comprobación encontró un espacio final en una cabecera, que se eliminó; la repetición
  quedó limpia.
- Comprobaciones no ejecutadas y motivo: no se realizó renderizado de SVG ni de Mermaid; no hay
  renderizador SVG/CLI Mermaid instalado (el `convert.exe` disponible es el utilitario de Windows,
  no ImageMagick). No hubo pruebas físicas, conexión/cableado, mediciones eléctricas ni pruebas de
  movimiento.
- Si depende de hardware real: identificación HAT/batería/fuente/cámara/cable/refrigeración, ensayo
  térmico y de parada, movimiento residual y D5/D6 siguen pendientes; los agentes ECC no los validan.

## Estado y pendientes

- Resultado final: actualización local en revisión, sin commit ni publicación.
- Pendientes / siguiente paso: verificar los artefactos; revisar SVG renderizados/impresos en un
  entorno gráfico; obtener fotos de inventario legibles y completar D1 antes de cualquier conexión.
- Riesgos, supuestos o límites: propuestas de diseño no son instrucciones de cableado ni autorización
  de actuación. No se fijaron parámetros físicos.

## Archivos incluidos en la publicación

- Lista de documentos/código/dibujos: archivos modificados en `esquemas/`, `README.md`, contexto,
  diseño antecedente, ADR y este registro.
- Exclusiones importantes: no se incluyen imágenes de SD, credenciales, números de serie ni datos
  personales.

## Identificación de publicación a GitHub

- Estado: Publicado en PR abierto (pendiente de revisión/merge)
- Rama de trabajo: `docs/revision-esquemas-ecc`
- Rama destino: `main`
- Método: pull request
- Título del commit: `docs(esquemas): mejora diagramas y puertas ECC`
- Título del PR: `docs(esquemas): mejora diagramas y puertas ECC`
- PR nº / URL: [#2](https://github.com/amg00005/UAX-efecto-invernadero/pull/2)
- Commit SHA o URL del commit (rellenar cuando GitHub lo asigne): `b000eb308eaceaa901b57ebb678657fc68d5961c`
- Fecha de publicación: 2026-10-26
