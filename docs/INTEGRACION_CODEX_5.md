# Integración de T38–T45

Esta rama añade herramientas y módulos aislados. No modifica los componentes de
control, aplicación o navegación que estaban reservados a otro equipo.

## T38 · Comparación de barridos

`tools/comparar_barridos.py` compara dos JSON de `barrido_busqueda.py` con
bootstrap reproducible (semilla explícita), IC del 95 % y veredicto por métrica.
Antes de decidir una regresión hay que ejecutar ambos barridos con mismos
escenarios, semillas, duración y fallos. No hay aún resultados de una tanda
física ni se ha declarado mejora alguna.

## T39 · Dudas

`tools/banco_dudas.py` cubre papel plano, sombra y cable sintéticos, sin
personas, contra API falsa en acierto/fallo/caída. Las pruebas unitarias dan
resultados reproducibles, pero los umbrales de `doubt_judge` se mantienen sin
cambio hasta revisar fotos reales excluidas de Git. Añadir fotos a
`datasets/dudas/` siguiendo su README.

## T40 · Espacio libre visual

`free_space_model` devuelve `None` sin modelo y usa NumPy solo al cargar
`.npz`. En `search_vision` o `vision_obstacle`, combinar ambas señales de forma
conservadora: una salida `bloqueado=True` debe bloquear; modelo ausente o duda
no debe autorizar por sí solo. Dataset y modelos permanecen bajo `datos/` y
`models/`, fuera de Git. Falta entrenarlo y medir matriz de confusión en aula.

## T41 · Audio

`generar_audios.py` lee las frases de `voice.PHRASES`, valida sus caracteres y
usa argumentos sin shell. `voice.py` debería intentar `aplay` con una lista de
argumentos para el WAV pregenerado y usar espeak como reserva. Falta medir en
la Pi la latencia de ambos métodos y decidir si `assets/voz/` se versiona según
su tamaño total.

## T42 · Zonas

El editor escucha exclusivamente en `127.0.0.1`; guarda `config/zonas.json`
solo si `zones.parse_zone_map` lo acepta. Advierte solapes y huecos. Para usar
el mapa de fondo hay que añadir una lectura de `robot_mapa.json` al HTML sin
exponer la app en LAN por defecto.

## T43 y T44 · Sesión y datos

`check_sesion.sh` solo inspecciona ficheros locales y comandos informativos; no
lee secretos. Antes de una sesión hay que completar la comprobación de cámara,
hora sincronizada, procesos activos, temperatura y permisos de configuración
local en el lanzador real. `limpiar_datos.py` simula por defecto y preserva
siempre incidencias, usuarios, estado y mapa; `--confirmo` solo crea el
archivo `.tar.gz` tras revisar la lista.

## T45 · Simulacro de aplicación

El simulacro ejercita `AppStore` e `IncidentLog` reales en un directorio local
con Responsables A/B/C. Comprueba rechazo de recogida ajena, aviso, recogida,
duplicados y concurrencia. Para una prueba HTTP completa se puede arrancar
aparte `incident_app_cli --demo`; no debe mezclar tokens ni datos del robot.

## Resultados automáticos

Las pruebas específicas de T38–T45 pasan en PC. La suite completa debe ejecutarse
en la integración final; las mediciones de cámara, ultrasonido, batería, audio,
modelo y suelo siguen pendientes de la Pi real.
