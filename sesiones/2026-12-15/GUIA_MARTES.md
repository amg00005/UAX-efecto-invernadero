# H4 · Sesión del martes 15 con el robot (guía corregida)

> **14-dic: sin pruebas con las ruedas en el aire.** «Banco» aquí es el nombre de la prueba: se hace en el suelo, con el robot en la pista, ≥ 1,5 m libres delante, velocidad baja, una persona con la mano en el interruptor y otra lista para cogerlo.


Corrige la guía del 13-dic tras revisarla contra los scripts. Cambios: orden supervisor → preparar_sesion,
reinicio y rearme del supervisor, línea completa de `SERVO_ARGS`, cámara en las misiones, `--api` en el
previo 3, ensayo aparte para cronometrar el enlace, modos de `recoger_evidencias.sh` y criterio del panel.

**Listo si:** ensayo simulado 43/43 PASAN en la Pi · banco de seguridad pasa · los 3 previos llegan a la bahía
con la decisión correcta · `resumen_intervalos_panel.py` da PASA.
**Siempre** una persona con la mano en el interruptor de la HAT mientras los motores puedan moverse.
Si un paso no pasa, no se sigue.

Todo en la Pi: `ssh admin@10.150.9.61`, carpeta `~/UAX-efecto-invernadero`.

**Si no da tiempo a todo (orden de prioridad):** 1 supervisor y prueba de parada → 2 ensayo simulado 43/43 →
3 calibración (dirección, cámara, grises) → 5 banco de seguridad → 6 referencia de suelo → 8 previos 1-3 →
9c lo nuevo del panel → 4 peores casos → 7 sin Internet → 9b. SORTEAR, varias vistas y arranque sin terminal
son **opcionales**: si no se prueban el martes, el jueves **no se usan** (sin la opción el robot se comporta como siempre).

## 0. Antes de llegar
Batería + cargador · dos móviles cargados (pantalla sin bloqueo, sin ahorro de batería) · multímetro, cinta negra,
papel, caja del obstáculo, residuo · agarre de ruedas (limpiar con alcohol) · libro plano · portátil con `git pull` ·
roles: interruptor, panel, terminal, anotar.

**El agarre de las ruedas se pone ANTES del paso 3** (gomas, silicona autosoldable o goma líquida ya seca): cambia la altura del robot, y con ella lo que leen los grises, el encuadre de la cámara y la velocidad real. Si se cambia después, repetir los pasos 3, 4 (velocidad) y 6.

## 1. Código y supervisor (15 min)
1. `git pull`
2. Instalar: `sudo sh scripts/install_services.sh --confirmo --grupo admin`. Arrancar para el banco:
   `sudo systemctl start uax-supervisor` (si ya estaba activo: `sudo systemctl restart uax-supervisor`;
   el instalador no reinicia el que corre). Comprobar `systemctl status uax-mcu-hold uax-supervisor`: los dos `active`.
3. Rearmar: `sudo env UAX_RUN_GROUP=admin /usr/local/lib/uax-robot/uax-supervisor.sh --rearmar --confirmado-por NOMBRE`.
   Prueba de parada en el suelo (robot en la pista, ≥ 1,5 m libres delante, una persona con la mano en el interruptor y otra lista para cogerlo): `sh scripts/bench_stop_tests.sh --repeticiones 5` → tiene que acabar en
   «PASA». Si dice INCOMPLETO o FALLA, se resuelve en el banco antes de la pista (detalle: [§11 de la guía de pruebas](../../GUIA_PRUEBAS_H4.md#11-supervisor-y-servicios-de-arranque-validación-en-banco-obligatoria-antes-del-suelo)).
4. Si pasa, dejarlo permanente: `sudo sh scripts/install_services.sh --confirmo --grupo admin --habilitar`.
   Comprobar que sigue `active` y rearmar si queda un enclavamiento (comando del paso 3).
5. `sh scripts/preparar_sesion.sh --sin-red --persona NOMBRE` debe indicar «Todo listo». Modelo congelado previsto: v1, SHA `1540eb0e…` (Release `modelo-v1`).

## 2. Ensayo simulado (5 min, sin motores)
`sh scripts/ensayo_simulado.sh` → «RESULTADO: 43 de 43 puntos PASAN.» (21 del reto + 18 de lo añadido el 13-14 dic + 2 de la bahía en cruce + 2 de curvas cerradas: pausa, examen, SEGUIR/SORTEAR, vistas, TERMINAR, robot fuera de la cinta, sin Internet, REARMAR)
Si sale «SALTADA: falta numpy o Pillow», no se está usando el Python de la IA (`UAX_PYTHON` en `datos/sesion.env`).

### Bahía con banda NEGRA transversal (modo cruce, 15 dic)
Si la bahía es una cinta negra que cruza la línea (no papel claro), la calibración con `--con-marca` se rechaza
(«la marca no se distingue de la línea»). Entonces:
- Calibrar **sin** marca: `sh scripts/calibrate_grayscale.sh --izquierdo A0 --central A1 --derecho A2 --muestras 20 --cableado-verificado --sobrescribir`
  (cinta estrecha: añadir `--linea-barrido --barrido-s 8`).
- En `datos/sesion.env` (con `nano datos/sesion.env`): `BAHIA_MODO=cruce` y `BAHIA_CONFIRMACION_S=0.1`.
  Simulación: con una banda de 2 cm, 0,1 s llega 5/5; 0,3 s se pasa la bahía 2 de 5 (para por seguridad sin inspeccionar).
  Con 1 cm falla también: mejor cinta de 2-3 cm.
- Sonda en la curva y por la banda: `sh scripts/probar_linea.sh --calibracion calibracion_grises.json --cableado-verificado --registro datos/linea/sonda_cruce.jsonl`
  y `python3 tools/analizar_linea.py datos/linea/sonda_cruce.jsonl`. Debe salir «Tres sensores en LÍNEA a la vez: 1 veces»
  por cada paso por la banda y **ninguna** en la curva; si sale en la curva, usar `--bahia-min-marcha-s` (segundos de marcha hasta la banda).
- El tramo más largo «tres en LÍNEA» que da el análisis debe ser mayor que `BAHIA_CONFIRMACION_S` (p. ej. el doble).
- Previo 1 con la bahía en cruce: tiene que terminar en `STATION_REACHED_CROSS` y `ROUTE_COMPLETED`.
- Arrancar con el robot encima de la banda NO cuenta como bahía (solo vale tras ver la línea normal).

### Curvas cerradas (15 dic)
Activado por defecto: si la línea se sale **por un lado** (error lateral ≥ 0,5), el robot gira **a tope hacia ese lado**
durante el tiempo máximo sin línea (1 s) en vez de mantener el último giro; pasado ese tiempo, sin flags extra, para
igual. Simulación (arco de 75°): radio 20 cm pasa de 0/4 a 4/4 a velocidad 0,3-0,4. **Por debajo de ~20 cm de radio no hay
maniobra posible** (25° de dirección y 9,5 cm entre ejes): si la curva de la pista es más cerrada, hay que abrirla.
- Desactivar: `-- --linea-maniobra-curva 0`. Más prudente (solo si se sale del todo por el lado): `--linea-maniobra-curva 0.7`.
- Frenar más en las curvas: `-- --linea-factor-curva 0.6` (por defecto 0,7; nunca baja de 0,20, la mínima de los motores).
  Ojo: el equipo vio que con poca potencia gira peor; probarlo en el suelo antes de usarlo en el reto.

### Marcha atrás / K-turn (15 dic, unificado en `--linea-marcha-atras`)
Opt-in para curvas ≥ 90° y zigzags cuando la maniobra a tope no basta: asentamiento (0,15 s) → marcha atrás con dirección
opuesta al último lado (Ackermann) → asentamiento → avance con confirmación; máx. 3 ciclos; tope por fase 1,5 s
(`--linea-marcha-atras-s`). Con `--linea-settle-s 0` queda la búsqueda corta. **No** hace falta `--recuperar-linea`.
- Ensayo: `sh scripts/ensayo_mision.sh --linea --previo N --persona NOMBRE -- --linea-marcha-atras`
- Simulación: `sh scripts/simular_mision.sh --linea -- --linea-marcha-atras`
- **Siempre** mano en el interruptor (no hay ultrasonido trasero). Detalle y pruebas: [README](../../README.md#h4-reto-final-con-seguimiento-de-línea), `tests/test_line_recovery_kturn.py`, `tests/test_linea_marcha_atras.py`.

## 3. Dirección, cámara y grises (25 min, en el suelo, robot sobre la pista y mano en el interruptor)
- `sh scripts/check_steering.sh --ruedas-elevadas --interruptor-hat-accesible --persona NOMBRE` (interactivo). Solo mueve el
  servo de dirección, nunca los motores: levantar **solo el morro** con un libro bajo el chasis para que las ruedas delanteras
  giren libres (apoyadas en la moqueta el servo se frena y el centrado sale mal). `--ruedas-elevadas` se refiere a eso.
  Si pasa, **sustituir** `SERVO_ARGS` en `datos/sesion.env` por la línea ENTERA que propone el script
  (`--servo-direccion P1 [--invertir-direccion] --offset-direccion X --servo-verificado`). Sin `--servo-verificado`
  la misión en línea no arranca.
- `sh scripts/check_camera_servo.sh --canal P0 --rango-amplio --persona NOMBRE` y lo mismo con `--canal P2`.
- `sh scripts/calibrate_grayscale.sh --izquierdo A0 --central A1 --derecho A2 --con-marca --linea-barrido --barrido-s 6 --muestras 20 --cableado-verificado --sobrescribir`
- `sh scripts/probar_linea.sh --calibracion calibracion_grises.json --cableado-verificado` moviendo el robot a mano
  por línea, curva y bahía. **Anotar qué leen los grises con el robot levantado** (para el paso 4).

## 4. Banco de peores casos (25 min)
`sh scripts/banco_peores_casos.sh` (no mueve motores; las misiones se lanzan en otra terminal con el comando que muestra).
- Batería: placa vs multímetro, PASA si la diferencia es ≤ 0,2 V.
- Robot levantado (la trampa «lo levantan»; única prueba con el robot en el aire, porque es lo que se prueba): una persona lo
  sujeta con las dos manos ~5 cm sobre la pista, otra en el interruptor, velocidad de la misión.
  Para a los ~2 s y dice «No veo el suelo». Solo si los tres grises leen «línea» al levantarlo;
  si no, a ~1 s dice «He perdido la línea» (también vale: para).
- Ruedas bloqueadas con pared a 50, 100 y 140 cm: para a los ~3,5 s y dice «Estoy atascado» (necesita eco < 150 cm).
- Velocidad real: recta hacia la caja a 120-150 cm (`tools/medir_velocidad.py`).
- Distancia de parada ante la caja: 10 veces, anotar cm.

## 5. Banco de seguridad (15 min)
- PARADA desde el panel en marcha · mano delante · no arranca solo.
- Quitar la wifi del móvil en mitad de la misión → pausa; devolverla → REANUDAR sigue.
- **Tiempo de pérdida de enlace** (ensayo aparte, SIN reanudar):
  `sh scripts/ensayo_mision.sh --ensayo banco-enlace --linea --persona NOMBRE -- --reanudar-tras-enlace 0`,
  quitar la wifi y después `sh scripts/cronometrar_enlace.sh datos/ensayos`. Con REANUDAR sale «Total 0».
  Grabar en vídeo para medir la parada física (el script solo mide la decisión del software).

## 6. Referencia de suelo con la luz de clase (5 min)
Bahía limpia, robot sobre la marca:
`sh scripts/referencia_suelo.sh --pan-pin P0 --tilt-pin P2 --camara-verificada` (mover 1-2 cm entre fotos).
Si sale «umbral … superior a 4.0»: revisar luz, encuadre y objetos y repetir. No subir `--margen`.
PASA: `sh scripts/referencia_suelo.sh --probar --pan-pin P0 --tilt-pin P2 --camara-verificada` → «LIMPIO» con la bahía
vacía y «DISTINTO DEL SUELO → INCIDENCIA» con el residuo.

## 7. IA sin Internet (10 min)
Ajustes de cámara comunes (los mismos que la referencia): `CAM="--camara-suelo --pan-pin P0 --tilt-pin P2 --camara-verificada --referencia-suelo datos/referencia_suelo"`
- `sh scripts/p04_sin_internet.sh --persona NOMBRE --mision -- --ensayo P04L --linea --persona NOMBRE --notas 'suelo limpio sin Internet' -- $CAM`
- Igual con `--ensayo P04R` y `--notas 'residuo sin Internet'`. Anotar a mano qué había de verdad.

## 8. Tres previos (35 min)
- Previo 1 (pista y bahía): `sh scripts/ensayo_mision.sh --linea --previo 1 --persona NOMBRE -- $CAM`
- Previo 2 (obstáculo y reanudación): igual con `--previo 2`.
- Previo 3 (completa con panel y API): `sh scripts/ensayo_mision.sh --linea --api --previo 3 --persona NOMBRE -- $CAM`
  Ensayar el corte solo de Internet desde otra terminal con `sh scripts/red_internet.sh cortar` y la LAN verificada. Cuando aparezca la decisión local, usar `sh scripts/red_internet.sh restaurar`, mantener la misión abierta y cotejar el informe HTTPS de la misma foto. Si la restauración falla, el respaldo se conserva para repetirla. Completar ese ciclo antes de lanzar otro ensayo offline.
Velocidad: la de línea por defecto (0,30); no tocarla. Nunca por encima del 60 %.

Si hay marcas señuelo antes de la bahía, valorar `--bahia-min-marcha-s S` con los datos del previo. Cuenta tiempo con órdenes de avance, sin las esperas, y vuelve a contar al reanudar un tramo tras perder el enlace. Una marca confirmada antes de ese tiempo bloquea con `EARLY_STATION_MARK`. Pasado el umbral, una marca idéntica sigue siendo indistinguible para los grises.

## 9. Panel (durante los previos)
Usar solo la pestaña del móvil de mando para medir la frecuencia. La prueba de pérdida de enlace con un segundo panel se registra aparte. Observar o grabar «Intervalo recibido» durante la marcha. Al acabar:
`python3 tools/resumen_intervalos_panel.py --archivo datos/telemetria/mision_<id>_panel_intervalos.jsonl`
El resumen da PASA si hay muestras archivadas y su intervalo máximo es de hasta 1000 ms. Guardar el máximo, el p95 y las pérdidas. Cotejar con el móvil, porque el resumen solo recoge los lotes que llegaron al fichero. Si la medición quedó incompleta, repetir durante la marcha.

## 9b. Casos añadidos el 14-dic (20 min, banco salvo que se diga)
Lista completa en [CHECKLIST_RETO_LINEA.md](../../CHECKLIST_RETO_LINEA.md) («Casos añadidos el 14-dic»). Hoy se comprueba y se anota:
- `systemctl is-active uax-h4` → `inactive` (modo terminal en `tmux`). Con `uax-h4` activo, `ensayo_mision.sh` y `preparar_sesion.sh` fallan con un mensaje claro.
- `sudo iw dev wlan0 set power_save off` y `iw dev wlan0 get power_save` → `Power save: off` (repetir tras cada arranque).
- Hotspot de reserva con un móvil distinto del del panel; en el móvil del panel no se abre la cámara.
- Eco del ultrasonido: pared o caja a menos de 3 m delante en cada tramo de la pista (Sensores en vivo del panel).
- Batería ≥ 7,6 V. Duración de marcha ≈ 2× el tiempo medido salida→bahía (tope 60 s). Marca de bahía ≥ 2·v·0,3 s + 5 cm con la v medida.
- Panel: TERMINAR aparece solo con la misión terminada y cierra guardando evidencias; un INICIO tras el final se rechaza con `MISSION_ENDED`; INICIO con el robot fuera de la cinta se rechaza con `NO_LINE_UNDER_ROBOT`. Avisos de «PRUEBA PREVIA DE LA API FALLÓ» y «HORA DE LA PI DESAJUSTADA» (> 60 s).
- En el suelo (robot en la pista, ≥ 1,5 m libres delante, una persona con la mano en el interruptor y otra lista para cogerlo), a la velocidad de la misión: `pkill -9 -f mission_cli` con el supervisor activo (debe cortar y enclavar; anotar cuántos cm avanza hasta parar) y `vcgencmd get_throttled`. El apagado brusco de la Pi NO se ensaya (en el suelo el robot seguiría con el último PWM): esa barrera es el interruptor antes y después (`throttled=0x0` esperado). Anotar lo observado; no dar por bueno lo que no se vea.
- Recuperación sin portátil: SSH desde un móvil distinto del del panel y `tmux attach -t reto`.

## 9c. Lo nuevo del panel con el robot de verdad (20 min, en el suelo)
Robot en la pista, ≥ 1,5 m libres delante, una persona con la mano en el interruptor y otra lista para cogerlo.
Hasta ahora esto **solo se ha probado en simulación** (ensayo simulado, puntos 22-39): aquí se comprueba en el robot.
Lanzar como el previo 2 (`sh scripts/ensayo_mision.sh --linea --previo 2 --persona NOMBRE -- $CAM`) y anotar PASA/FALLA:
1. **PAUSA en marcha:** las ruedas paran al instante, voz «En pausa», el supervisor NO enclava (no hace falta rearmar).
   **REANUDAR:** «Reanudo la marcha» y vuelve a seguir la línea. Ojo: REANUDAR se acepta si la última lectura en marcha
   veía la línea, aunque después se mueva el robot fuera de la cinta; en ese caso debe parar a ~1 s con «He perdido la línea».
   Un INICIO (no REANUDAR) fuera de la cinta sí se rechaza con `NO_LINE_UNDER_ROBOT`.
2. **PARADA durante la PAUSA:** termina la misión y el supervisor enclava (luego rearmar por terminal).
3. **EXAMINAR:** en marcha se rechaza; parado o en pausa hace la foto con las ruedas quietas y sale LIMPIO/INCIDENCIA en el panel.
4. **Obstáculo → examen → SEGUIR:** al parar ante la caja hace la foto sola (ruedas quietas aunque se quite la caja
   durante la foto), pregunta SEGUIR/SORTEAR; SEGUIR solo quita la pregunta: el robot sigue parado hasta retirar la caja.
5. **Sin conexión (con `--api`, previo 3):** `sh scripts/red_internet.sh cortar` → el panel pasa a «SIN INTERNET» en ≤ ~10 s
   y la decisión local sigue; `restaurar` → vuelve a OK. Si quedan envíos pendientes, la siguiente misión con API los reenvía
   (`datos/api_pendiente/` se vacía).
6. **Sensores en vivo:** distancia y grises cambian al mover la mano / el robot, con el panel a ≤ 1 s.
7. **TERMINAR** al final: guarda evidencias; un INICIO después → `MISSION_ENDED`.
Si un punto falla, se anota y esa función **no se usa** el jueves (salvo PAUSA/PARADA: si fallan, no se sigue).

## 10. Cierre (10 min)
`sh scripts/recoger_evidencias.sh sistema` y `sh scripts/recoger_evidencias.sh empaquetar` (los dos guardan el journal de `uax-supervisor`, `uax-mcu-hold` y `uax-h4` y `journalctl --list-boots`). Sin portátil, a un USB: `sh scripts/recoger_evidencias.sh empaquetar --salida /media/<usuario>/<USB>` y `sync`.
Apuntar `git rev-parse --short HEAD`: es la versión congelada para el jueves. Marcarla con `git tag -a reto-17dic -m "versión congelada del reto"`; el jueves no se hace `git pull`.

## Qué anotar
SHA congelado · ensayo simulado (`datos/ensayos/ensayo_simulado_<fecha>.txt`) · batería, levantado, atasco,
velocidad, distancia de parada (`datos/banco/peores_casos_<fecha>.md`) · tiempo de enlace (software y vídeo) ·
panel (p95 y máximo) · cada previo (`datos/ensayos/ensayo_previoN_*.log`) · casos sin Internet (verdad vs robot).

## Decisiones antes del jueves
Acceso del profesor al repo privado · agarre de las ruedas · PARADA y enlace dentro de un intento o aparte ·
roles del jueves · velocidad como está.

Recordatorio: el interruptor de la HAT es la única parada que no depende del software. Un objeto bajo sin eco
no se detecta.

## Arranque sin terminal y URL fija
**Arranque al encender (opcional, deshabilitado por defecto).** `uax-h4.service` lanza la misión en modo línea y la deja esperando INICIO desde el panel; nada se mueve solo. Reutiliza `datos/sesion.env` (SERVO_ARGS con `--servo-verificado`, BOTON_ARGS, CAMARA_ARGS, UAX_PYTHON, PUERTO_PANEL, token y claves de la API) y `calibracion_grises.json`; usa `datos/referencia_suelo` si existe y `--api-externa` si hay proveedor, modelo y clave. Cada arranque deja `datos/ensayos/ensayo_h4auto_<fecha>.log`.
- Revisar el comando sin lanzar nada: `sh scripts/arranque_h4.sh --simular`
- Instalar: `sudo sh scripts/install_services.sh --confirmo --arranque-h4` (edita `User=` y las rutas de `/etc/systemd/system/uax-h4.service` si hace falta). Habilitar: añadir `--habilitar-h4`; esto deshabilita `uax-mision.service` (no pueden convivir: `Conflicts=`).
- Tras cada misión terminada con éxito vuelve a «esperando». Si sale con error, PARADA o el watchdog la mata, no se relanza y el supervisor enclava.
- Tras encender, el supervisor queda enclavado (BOOT). En el panel aparece REARMAR: escribe tu nombre (2-40 letras ASCII, tildes, espacio o guion) y marca la casilla obligatoria «Zona despejada, interruptor de la HAT accesible y persona supervisando». **Ese es el paso de confirmación humana del arranque automático**: el lanzador pasa las banderas de seguridad física, pero sin casilla y nombre el panel responde 400 `CONFIRMATION_REQUIRED` y nada se libera. El supervisor registra «confirmado por NOMBRE desde el panel». Misión viva (`control.hb` fresco). Petición de más de 10 s: se ignora.
- El panel solo puede liberar el latch `BOOT` y `PARADA_CONFIRMADA:*` (salvo `BOTON_USR`), y solo si no existe `ctl/armed`. Cualquier otro bloqueo (`CONTROL_SIN_LATIDO`, `PANEL_SIN_LATIDO`, `ARMED_ANOMALO`, `CONTROL_EXIT`, `BOTON_USR`...) se rechaza (`LATCH_NEEDS_CLI`/`MISSION_ARMED`, queda en el log) y exige por terminal `sudo /usr/local/lib/uax-robot/uax-supervisor.sh --rearmar --confirmado-por NOMBRE`.

**URL fija.** `sh scripts/url_fija.sh --confirmo [--hostname uax-robot]` fija el nombre de la Pi (solo con `--hostname`), comprueba `avahi-daemon` y muestra `http://uax-robot.local:8080/?clave=…` con QR (si hay `qrencode`) únicamente en una terminal; en un pipe o log no imprime la clave. No cambia la configuración de red. El token de `datos/sesion.env` es persistente: la URL y el QR valen entre arranques.
- Limitaciones: algunos Android no resuelven `.local` (mDNS) y hay redes (colegio, hotspots, aislamiento de clientes) que bloquean multicast.
- Alternativa: reservar una IP fija para la Pi en el router (reserva DHCP por MAC) y abrir `http://IP:8080/?clave=…` con el mismo token; el QR de `ensayo_mision.sh` ya usa la IP.

## Sorteo del obstáculo (`--sortear-obstaculos`): banco y pista
Sin ensayar no se usa en el reto: por defecto SORTEAR está desactivado y SEGUIR (retirar el bloque) es lo seguro. La maniobra es temporizada (SALIDA arco, PARALELO recto, VUELTA arco buscando la línea con los grises), solo hacia delante y por el MISMO bucle: PARADA, PAUSA, pérdida de enlace y ultrasonido la cortan al instante.
1. **Primera prueba en el suelo (robot en la pista, ≥ 1,5 m libres delante, una persona con la mano en el interruptor y otra lista para cogerlo).** Lanzar con `--sortear-obstaculos` y un obstáculo delante: tras el examen el panel pregunta SEGUIR/SORTEAR. Pulsar SORTEAR y comprobar la dirección (SALIDA hacia el lado elegido, recto, VUELTA al lado contrario; voz «Sorteo el obstáculo»), velocidad ≤ 0,25, y que PARADA/PAUSA paran las ruedas al instante. Si la VUELTA no cruza la cinta debe acabar en `AVOID_LINE_NOT_FOUND` («No encuentro la línea. Me paro») a los ~5 s con los tiempos por defecto. Tapar el ultrasonido con la mano en la maniobra: `AVOID_BLOCKED` («Algo delante. Me paro»).
2. **Pista, mano en el interruptor (siempre).** Previo con el bloque real, sobre la línea y con sitio libre al lado. Empezar con `--sortear-lado` del lado con más espacio, `--sortear-giro-grados 25` y `--sortear-tiempos 1.0,1.2,3.0`; con el bloque estrecho puede bastar, con uno ancho subir SALIDA (≤ 3 s) y VUELTA_MAX, cambiando UN valor por previo. Anotar: distancia al bloque en la salida, si lo roza, dónde cruza la cinta y si vuelve a seguir la línea («Línea encontrada. Sigo»). Si tras la VUELTA no ve la línea, parar y recolocar a mano.
3. Anotar los valores que funcionan (lado, giro, tiempos) en `datos/ensayos/` junto al previo; el sello de ajustes del arranque los registra (`sortear_lado`, `sortear_giro_grados`, `sortear_tiempos_s`). Una PAUSA durante la maniobra la corta; al REANUDAR sigue un tramo de línea nuevo (si el bloque sigue delante, vuelve a examinar y preguntar con el robot parado).
4. **Medir antes de calibrar:** la velocidad real a 0,25 (`python3 tools/medir_velocidad.py`, ruedas en suelo, sin inventar el valor): de ella dependen `ENTRY_MARGIN_CM` (7 cm, solo en la SALIDA) y el tope de 0,25 de la maniobra. En PARALELO y VUELTA cualquier objeto a < `stop_cm` bloquea sin margen.
5. **PAUSA a mitad de maniobra, en el suelo (robot en la pista, ≥ 1,5 m libres delante, una persona con la mano en el interruptor y otra lista para cogerlo):** SORTEAR, pulsar PAUSA durante la SALIDA o el PARALELO, comprobar que las ruedas paran, pulsar REANUDAR y comprobar que el tramo siguiente es de línea: si no ve la línea debe acabar PARADO (línea perdida) y, si el obstáculo sigue delante, volver a preguntar SEGUIR/SORTEAR con el robot parado. Nunca debe repetir la maniobra solo. Una orden SORTEAR vieja o duplicada se rechaza (`AVOID_STALE_PROMPT`): el panel envía el id de la pregunta vigente.


## Examen con varias vistas (`--examen-vistas`): prueba en el suelo
Opcional y apagado por defecto. Exige `--camara-suelo` (en `CAM`) y `--vigilancia-camara off`. Con la opción, el panel muestra «Fotos: Frente | Varias» (solo el mando lo cambia; empieza en Frente). En Varias, cada examen (obstáculo, EXAMINAR y uno extra tras la bahía, `BAHIA_VISTAS`) hace 5 fotos con el robot PARADO moviendo solo la cámara: FRENTE, IZQUIERDA, DERECHA, ARRIBA, ABAJO; modelo local en todas (la referencia de suelo solo vale en FRENTE) y API en FRENTE + la más sospechosa (`--vistas-api todas` para las 5). Carrusel por examen en el panel. Al acabar la cámara vuelve SIEMPRE al frente antes de que el robot pueda moverse; si no puede, parada `CAMERA_RETURN_FAILED`.
1. **En el suelo (robot en la pista, ≥ 1,5 m libres delante, una persona con la mano en el interruptor y otra lista para cogerlo).** `CAM="$CAM --examen-vistas"`. Pulsar «Fotos: Varias» y EXAMINAR: comprobar que IZQUIERDA es la izquierda del robot, sin topes ni tirones, que vuelve al frente y que las ruedas NO giran en ningún momento. Voz «Examino en varias direcciones» / «Examen terminado. Cámara al frente».
2. **PARADA, PAUSA y corte de wifi en la 2.ª vista:** las ruedas siguen quietas y la cámara vuelve al frente.
3. **Tiempo real** del barrido con el modelo real (anotar, n ≥ 5; el plazo es 45 s). Si pasa de ~15 s, no usarlo ante obstáculos en el reto.
4. Si algo falla (errores I2C, fotos `VIEW_ERROR`, la cámara no vuelve), **no se usa**: el panel sin la opción queda como siempre.
