# H4 · Sesión del martes 15 con el robot (guía corregida)

Corrige la guía del 13-dic tras revisarla contra los scripts. Cambios: orden supervisor → preparar_sesion,
reinicio y rearme del supervisor, línea completa de `SERVO_ARGS`, cámara en las misiones, `--api` en el
previo 3, ensayo aparte para cronometrar el enlace, modos de `recoger_evidencias.sh` y criterio del panel.

**Listo si:** ensayo simulado 21/21 PASAN en la Pi · banco de seguridad pasa · los 3 previos llegan a la bahía
con la decisión correcta · `resumen_intervalos_panel.py` da PASA.
**Siempre** una persona con la mano en el interruptor de la HAT mientras los motores puedan moverse.
Si un paso no pasa, no se sigue.

Todo en la Pi: `ssh admin@10.150.9.61`, carpeta `~/UAX-efecto-invernadero`.

## 0. Antes de llegar
Batería + cargador · dos móviles cargados (pantalla sin bloqueo, sin ahorro de batería) · multímetro, cinta negra,
papel, caja del obstáculo, residuo · agarre de ruedas (limpiar con alcohol) · libro plano · portátil con `git pull` ·
roles: interruptor, panel, terminal, anotar.

## 1. Código y supervisor (15 min)
1. `git pull`
2. Instalar: `sudo sh scripts/install_services.sh --confirmo --grupo admin`. Arrancar para el banco:
   `sudo systemctl start uax-supervisor` (si ya estaba activo: `sudo systemctl restart uax-supervisor`;
   el instalador no reinicia el que corre). Comprobar `systemctl status uax-mcu-hold uax-supervisor`: los dos `active`.
3. Rearmar: `sudo env UAX_RUN_GROUP=admin /usr/local/lib/uax-robot/uax-supervisor.sh --rearmar --confirmado-por NOMBRE`.
   Banco de parada, ruedas en el aire: `sh scripts/bench_stop_tests.sh --repeticiones 5` → tiene que acabar en
   «PASA». Si dice INCOMPLETO o FALLA, se resuelve en el banco antes de la pista (detalle: [§11 de la guía de pruebas](../../GUIA_PRUEBAS_H4.md#11-supervisor-y-servicios-de-arranque-validación-en-banco-obligatoria-antes-del-suelo)).
4. Si pasa, dejarlo permanente: `sudo sh scripts/install_services.sh --confirmo --grupo admin --habilitar`.
   Comprobar que sigue `active` y rearmar si queda un enclavamiento (comando del paso 3).
5. `sh scripts/preparar_sesion.sh --sin-red --persona NOMBRE` debe indicar «Todo listo». Modelo congelado previsto: v1, SHA `1540eb0e…` (Release `modelo-v1`).

## 2. Ensayo simulado (5 min, sin motores)
`sh scripts/ensayo_simulado.sh` → «RESULTADO: 21 de 21 puntos PASAN.»
Si sale «SALTADA: falta numpy o Pillow», no se está usando el Python de la IA (`UAX_PYTHON` en `datos/sesion.env`).

## 3. Dirección, cámara y grises (25 min, ruedas en el aire)
- `sh scripts/check_steering.sh --ruedas-elevadas --interruptor-hat-accesible --persona NOMBRE` (interactivo).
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
- Robot levantado: para a los ~2 s y dice «No veo el suelo». Solo si los tres grises leen «línea» al levantarlo;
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

## 10. Cierre (10 min)
`sh scripts/recoger_evidencias.sh sistema` y `sh scripts/recoger_evidencias.sh empaquetar`.
Apuntar `git rev-parse --short HEAD`: es la versión congelada para el jueves.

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
