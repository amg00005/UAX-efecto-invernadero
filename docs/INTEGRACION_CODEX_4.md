# Integración de la cuarta tanda

Esta rama no modifica los módulos que otro equipo mantiene abiertos. Los puntos
siguientes describen la integración necesaria y no constituyen pruebas físicas.

## T29 · Telemetría del banco de seguridad

`tools/analizar_banco.py` acepta JSONL con `t`, `action`, `speed`, `cliff`,
`stop_requested_at`, `stop_applied_at`, `recovery` y `help_requested`. El
`robot_estado.json` actual solo publica estado/pose y no aporta el historial de
órdenes ni esas marcas temporales. `search_runner` debe anexar un fichero JSONL
de sesión con esos campos, incluido un evento cuando se enclave una parada.

Con esos datos el análisis exige retroceso de como máximo 1 s continuado y 3 s
en cualquier ventana de 40 s, y rechaza avance o giro con precipicio.

## T31 · Guardia independiente

Tras arrancar búsqueda o mando, el lanzador debe crear un proceso separado con
`scripts/guardia_motores.sh --pid <PID> --heartbeat <ctl/*.hb> --registro <log>
--backend <modulo:factoria>`. La factoría física debe exponer únicamente
`stop()` y usar la ruta de parada ya probada de la HAT. La guardia no inicia
motores, ni instala systemd ni compite con el proceso que sigue vivo.

Prueba de banco pendiente: ruedas elevadas, ordenar movimiento limitado, matar
el proceso principal con `kill -9`, y medir desde el último latido hasta que las
ruedas estén paradas. Debe quedar evidencia de la latencia y del registro.

## T32 · Marcador de salida

Al acabar `search_homing` debe barrer la cámara, convertir el fotograma a gris y
llamar `detect_exit_marker`. Si aparece, un ángulo negativo indica giro a la
izquierda; la distancia es aproximada. El árbitro de obstáculos y la parada
siguen teniendo prioridad. Imprimir `docs/marcador_salida.svg` y medir su tamaño
real antes de usarlo.

## T33 · Simulador

Se añadieron textura reproducible (`moteado` por defecto), cono de 15° y
`odometry_cm`, que continúa acumulando cuando hay contacto mientras
`travelled_cm` no progresa. Las pruebas unitarias dan 19/19 en ambos efectos.
Métrica comparable de barrido real pendiente: ejecutar antes y después con la
misma versión de `tools/barrido_busqueda.py`, escenarios, semillas, duración y
JSON guardado; no se declaran métricas físicas ni e2e inventadas.

## T36 · Invariantes

No se añadieron todavía: `origin/main` de esta rama no contiene el commit de
seguridad que introduce `AYUDA_NECESARIA` en `voice.py`. Tras integrarlo, crear
el arnés contra `Explorer` y `MotionGuard` con semilla fija; si falla, conservar
el contraejemplo mínimo aquí sin modificar los módulos de seguridad.

## T37 · Ultrasonido y T35 · batería

Los dos recopiladores son offline y no accionan motores. Queda medir 10–150 cm,
0/15/30°, cartón/pared/tela/pata de silla para proponer parámetros de
`RangeFilter`; y anotar HAT/polímetro en reposo y banco para validar umbrales
de batería. Los umbrales mostrados son provisionales.
