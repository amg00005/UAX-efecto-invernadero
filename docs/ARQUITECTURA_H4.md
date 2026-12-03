# Arquitectura H4: búsqueda de residuos

## Flujo

`sensor/visión -> candidatos -> clasificación local -> incidencia -> app local`.

La cámara y los sensores generan lecturas; `blob_candidates` selecciona regiones de
contraste y `residue_locator` las proyecta sobre un plano de suelo **solo cuando la
calibración manual exista**. La clasificación local decide `OK`, `INCIDENCIA` o duda.
Una incidencia guarda foto, confianza, motivo y ubicación estimada en JSONL; la app
local permite asignarla y cerrarla. La API externa es informativa y nunca autoriza
movimiento ni cambia una decisión local segura.

## Movimiento y parada

La exploración, el árbitro de parada y la fusión de obstáculos siguen siendo los
únicos componentes que pueden solicitar movimiento. Cualquier dato inválido, una
parada del operador o la pérdida de condiciones de seguridad bloquea el avance.
El interruptor de la HAT es la parada física; el software no acredita por sí solo
un corte físico, watchdog ni inmovilidad.

## Mapa y correcciones

La rejilla de ocupación conserva observaciones de obstáculos. Los waypoints y la
vuelta a salida son estimaciones, no odometría certificada. `landmark_correction`
reduce el error al cruzar una marca gris o una marca visual conocida, rechazando
saltos grandes. Las marcas de `config/marcas.example.json` son ejemplos y deben
medirse en el robot antes de usarse.

## Operación local

Los paneles se enlazan en LAN. La reproducción de sesión y la carga HTTP trabajan
con rutas/localhost explícitos y no arrancan el robot. El guardián de almacenamiento
solo propone limpieza bajo `capturas/` y `datos/`; las fotos pendientes de incidencia
se excluyen. Las rondas programadas únicamente proponen un comando tras preflight,
batería y presencia de operador: no ejecutan la búsqueda automáticamente.

## Límites abiertos

- Falta validar en el entorno real la calibración de cámara, la precisión de la
  proyección, las marcas y los umbrales de clasificación.
- La cobertura y la navegación evitan obstáculos observados, pero no garantizan una
  misión autónoma completa ni sustituyen la supervisión humana.
- Cualquier envío externo requiere la política de datos acordada por el equipo.
