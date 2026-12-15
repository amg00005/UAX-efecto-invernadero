# Checklist del reto H4: modo línea (una página)

> **14-dic: sin pruebas con las ruedas en el aire.** «Banco» aquí es el nombre de la prueba: se hace en el suelo, con el robot en la pista, ≥ 1,5 m libres delante, velocidad baja, una persona con la mano en el interruptor y otra lista para cogerlo.


El detalle de cada paso está en [GUIA_PRUEBAS_H4.md](GUIA_PRUEBAS_H4.md) §0, §11, §12 y §13. Todo se hace en la Pi, en `~/UAX-efecto-invernadero`.

Hay que rellenar estos valores:
- `NOMBRE`: quien supervisa.
- `PX` y `PY`: los canales de la cámara (pan y tilt).
- `<ajustes>`: los ajustes congelados tras los previos.

## Roles
| Rol | Quién |
|---|---|
| Supervisa y tiene la mano en el interruptor de la HAT (siempre) | ____ |
| Móvil con el panel (INICIO/PARADA), en primer plano | ____ |
| Vídeo (empieza antes de INICIO; anota la hora UTC del primer fotograma) | ____ |
| Terminal de la Pi y notas (intervenciones) | ____ |
| Coloca y retira el bloque | ____ |

## Antes del reto (una vez)
- [ ] **Hora:** `date`. Si está mal: `sudo timedatectl set-ntp false && sudo date -s 'AAAA-MM-DD HH:MM:SS'`.
- [ ] **Código:** `git log --oneline -1` (el congelado) y `git status --short` vacío.
- [ ] **Supervisor actualizado y comprobado en banco.** Instalar, arrancar o reiniciar y validar la revisión activa antes de habilitarla de forma permanente. Ver [guía del martes](sesiones/2026-12-15/GUIA_MARTES.md).
- [ ] **Preparación:** `sh scripts/preparar_sesion.sh --sin-red --persona NOMBRE`. Tiene que salir «Todo listo».
- [ ] **`--servo-verificado` en `SERVO_ARGS`** de `datos/sesion.env` (desde el 13-dic `ensayo_mision.sh --linea` ya no lo pone solo: sin él la misión real NO arranca). Añádelo solo tras repetir `check_steering.sh` con el cableado del 10-dic.
- [ ] **Panel H4+ (14-dic):** PAUSA para el robot sin terminar la misión y REANUDAR sigue; EXAMINAR (robot parado) hace foto + modelo + API; ante un obstáculo examina solo y pregunta SEGUIR (ya retirado) o SORTEAR (solo con `--sortear-obstaculos`); secciones SIN CONEXIÓN, sensores en vivo y progreso. Si el supervisor está bloqueado por encendido o parada normal, el panel deja REARMAR con nombre y casilla de confirmación; si es una anomalía, rearme por terminal.
- [ ] **Varias vistas (opcional, 14-dic):** solo si pasa el banco de GUIA_MARTES («Examen con varias vistas»): `--examen-vistas` en `CAM`, «Fotos: Varias» en el panel, 5 fotos con el robot parado y la cámara vuelve al frente. Si no pasa, no se usa.
- [ ] **Un solo móvil con el mando.** Otra pestaña puede PARAR, pero no INICIO/REANUDAR ni mantener vivo el enlace mientras la del mando late. Si el móvil del mando muere, a los 2 s el robot ya está en pausa y otro móvil (o la misma pestaña recargada) toma el mando con REANUDAR.
- [ ] **Supervisor encendido y rearmado:** `sudo env UAX_RUN_GROUP=admin /usr/local/lib/uax-robot/uax-supervisor.sh --rearmar --confirmado-por NOMBRE`.
- [ ] **Calibraciones** (§13.1): cámara (`check_camera_servo.sh --canal P0/P2`), dirección (`check_steering.sh`), grises con marca (`calibrate_grayscale.sh ... --con-marca`), sonda (`probar_linea.sh`).
- [ ] **L1-L8** (§12) en el suelo (robot en la pista, ≥ 1,5 m libres delante, una persona con la mano en el interruptor y otra lista para cogerlo), a velocidad baja. Cualquier NO PASA = no se sigue con la misión completa.
- [ ] **3 previos** (§13.2). Medir 10 veces `distancia_parada`. Congelar los `<ajustes>`.
- [ ] **2 casos sin Internet** (§13.3) y un caso con la API caída forzada.
- [ ] **Banco de peores casos** (12-dic): `sh scripts/banco_peores_casos.sh` con alguien en el interruptor. Mide batería frente a multímetro, grises con el robot levantado, ruedas bloqueadas con pared a 50/100/140 cm y velocidad real (`tools/medir_velocidad.py`). Sin esto la revisión de seguridad no da la pista por buena.

## Peores casos: comprobar antes de cada intento
- [ ] **Móvil:** bloqueo de pantalla en «nunca», sin ahorro de batería, No molestar, enchufado, el panel en primer plano. Si la pantalla se apaga o cambias de app, el navegador frena el latido y el robot para (LINK_LOST).
- [ ] **Un solo dispositivo con el panel abierto.** Una pestaña olvidada en el portátil mantiene vivo el latido: la prueba de quitar la wifi del móvil no pararía. Si hace falta, token nuevo: borrar `UAX_PANEL_TOKEN` de `datos/sesion.env` y volver a lanzar `preparar_sesion.sh`.
- [ ] **Si recargas el panel** sigue funcionando en la misma pestaña (el token queda en la pestaña). En otra pestaña, abrir de nuevo la URL.
- [ ] **Terminal en `tmux`** (`tmux new -s reto`): si se corta el SSH, la misión no muere. Volver con `tmux attach -t reto`.
- [ ] **Wifi:** `ip -4 addr` y abrir la URL con esa IP. Plan B probado antes del 17: hotspot del móvil del supervisor (`nmcli`), con el portátil en la misma red.
- [ ] **Batería:** `preparar_sesion.sh` la lee. Por debajo de 7,0 V (3 lecturas seguidas, unos 5 s tras lanzar) la misión **rechaza el INICIO** (voz: «Batería baja. No arranco»). Esperad 5 s tras lanzar antes de pulsar INICIO. Si la HAT no da lectura, no se comprueba: medid con multímetro. `--permitir-bateria-baja` lo salta, solo con la mano en el interruptor.
- [ ] **Nadie camina delante del robot a menos de 1,5 m** (ni quien graba): una persona que avanza al mismo ritmo deja la distancia constante y salta el detector de atasco.
- [ ] **Pista en el suelo** (no en mesa) y sin bandas oscuras de más de 5 cm de ancho cruzando la línea (las tres a la vez en «línea» más de 2 s = bloqueo).
- [ ] **Audio:** `command -v espeak-ng` (voz). La voz dice el motivo si no arranca (supervisor, latido, batería, incidencia).

**Trampas previstas y qué hace el robot (sin tocar nada):**

| Trampa | Respuesta |
|---|---|
| Mano o bloque delante (≤ 25 cm) | Para («Obstáculo delante. Me paro»). Sigue tras 2 s de vía libre («Camino libre. Sigo») |
| Mano ya puesta antes de INICIO | No arranca hasta tener 2 s de vía libre |
| Levantar el robot, sombra o suelo oscuro (los 3 grises ven «línea») | A los 2 s (las lecturas inválidas sueltas no reinician la cuenta), parada `ALL_LINE_TIMEOUT` («No veo el suelo. Me paro»). Si al levantarlo los grises NO dan «línea», ver la fila del atasco. Con `--precipicio-grises parar` también para por caída, si la calibración deja margen. **POR MEDIR en banco**: qué leen los grises levantado |
| Ruedas bloqueadas, empujando algo o levantado ante una pared (< 150 cm) | Parada `STALL_DETECTED` a los ~3,5 s con eco (los -1 sueltos de hasta 0,6 s no reinician la cuenta) («Estoy atascado. Me paro»). Con el fondo a más de 150 cm o sin eco **no lo detecta**. `--atasco-s 0` lo desactiva |
| Quitar la wifi/Internet del móvil o cerrar el panel | Para en 0,5 s y queda en **pausa de enlace**, desarmado («Se perdió el enlace con el móvil. Cuando vuelva, pulsad INICIO para seguir»). Al volver la wifi, **la misma pestaña se reconecta sola**; tras 1 s de latido estable el botón dice **REANUDAR** y sigue la misma ronda («Enlace recuperado. Sigo»). Sin sudo ni terminal. Hasta 3 veces por ronda (`--reanudar-tras-enlace N`; 0 = como antes). PARADA durante la pausa termina la misión |
| INICIO dos veces, o PARADA y luego INICIO | Rechazado; hay que rearmar y relanzar |
| Curva cerrada, hueco o empujón | Sin flags: bloqueo por línea perdida («He perdido la línea. Me paro»). Con `--linea-marcha-atras` (opt-in): K-turn (asentamiento → atrás Ackermann → asentamiento → avance), hasta 3 ciclos; si falla → `LINE_REVERSE_EXHAUSTED`. **Mano en el interruptor** (no hay ultrasonido trasero) |
| Papel blanco en otro sitio | Lo toma por la bahía: inspecciona ahí (seguro, pero falla la misión) |
| Rampa de subida | La ve como obstáculo y espera (`--max-espera-obstaculo-s 30` acorta la espera) |
| Objeto bajo que el ultrasonido no ve, o mano en ángulo sin eco | **No lo detecta:** PARADA o interruptor |

## Casos añadidos el 14-dic (comprobar antes de cada sesión con el robot)
- [ ] **Modo terminal:** `systemctl is-active uax-h4` → `inactive` (si no: `sudo systemctl disable --now uax-h4`). `ensayo_mision.sh` y `preparar_sesion.sh` fallan con mensaje claro si está activo. La misión, en `tmux`.
- [ ] **Ahorro de energía de la wifi apagado:** `sudo iw dev wlan0 set power_save off` y comprobar `iw dev wlan0 get power_save` → `Power save: off`. No persiste tras reiniciar: repetirlo después de cada arranque.
- [ ] **Hotspot de reserva con un móvil DISTINTO del del panel** (el del panel no debe salir del navegador ni compartir datos a la vez).
- [ ] **No abrir la cámara del móvil del panel** (ni fotos ni vídeo): el navegador pasa a segundo plano y el robot para por enlace. El vídeo, con otro móvil.
- [ ] **Eco del ultrasonido en cada tramo:** delante del robot tiene que haber pared o caja a menos de 3 m en toda la pista (sin eco no hay parada por obstáculo ni detector de atasco). Comprobar con «Sensores en vivo» del panel (distancia con valor, no «sin valor») moviendo el robot a mano por cada tramo.
- [ ] **Batería ≥ 7,6 V** antes de cada intento (`preparar_sesion.sh` la lee; si no, multímetro).
- [ ] **Duración de marcha ≈ 2× lo medido:** con el tiempo real de salida a bahía de los previos (T s), `DURACION_LINEA_S` ≈ 2·T (tope 60 en modo línea). Sin medir, se deja 60.
- [ ] **Largo de la marca de bahía ≥ 2·v·0,3 s + 5 cm**, con v = velocidad real medida en cm/s (`tools/medir_velocidad.py`); p. ej. con v medida de X cm/s, 0,6·X + 5 cm. Sin v medida, no dar el tamaño por bueno.
- [ ] **Versión congelada con tag:** `git tag -a reto-17dic -m "versión congelada del reto"` el último día de ensayo y anotar `git rev-parse --short HEAD`. **El 17 no se hace `git pull`**; comprobar `git describe --tags` → `reto-17dic`.
- [ ] **Hora:** si el panel muestra «HORA DE LA PI DESAJUSTADA» (> 60 s con el móvil), poner la hora antes de lanzar.
- [ ] **API:** si el panel muestra «PRUEBA PREVIA DE LA API FALLÓ», revisar clave/cuota/red (`sh scripts/prueba_api.sh`); la misión sigue con la decisión local.
- [ ] **Entre intentos:** TERMINAR en el panel (aparece solo con la misión terminada; pide confirmación; cierra y guarda evidencias como Ctrl+C, sin mover nada). Pérdida de enlace: **esperar y REANUDAR**, no Ctrl+C.
- [ ] **Ensayos en el suelo (robot en la pista, ≥ 1,5 m libres delante, una persona con la mano en el interruptor y otra lista para cogerlo); anotar lo observado sin suponer:** (1) el apagado brusco de la Pi NO se ensaya: si la Pi se cuelga en marcha, interruptor; (2) `kill -9` de la misión con el supervisor activo (`pkill -9 -f mission_cli` desde otra terminal): el supervisor debe cortar y enclavar; (3) `vcgencmd get_throttled` antes y después de una misión (`throttled=0x0` = sin bajada de tensión ni temperatura; otro valor, anotarlo y revisar fuente y batería).

## Imprevistos del aula (14-dic, revisión de Amaia)
- [ ] **Otros robots cerca:** otro PiCar-X con el ultrasonido encendido usa la misma frecuencia y puede dar paradas fantasma u obstáculos que no se ven. No coincidir con otro grupo en la pista; si pasa, anotarlo y repetir.
- [ ] **Marca de bahía fija:** el papel se arrastra o se arruga al pasar el robot. Pegarlo con celo por los bordes, sin tapar el centro, y llevar marcas de repuesto ya dobladas (3-4 capas).
- [ ] **Cinta mate:** la cinta brillante refleja la luz del techo y los grises la ven más clara. Comprobar con la sonda bajo la luz del aula; si cambia mucho entre tramos, cambiar la cinta.
- [ ] **Juntas y dos tonos de moqueta:** pasar la sonda por cada junta y cada cambio de tono del recorrido; calibrar el suelo en el tono dominante.
- [ ] **Pelusas:** limpiar las ruedas entre intentos (pierden agarre tras varias pasadas por la moqueta).
- [ ] **Móvil del panel en «No molestar»:** una llamada o un aviso a pantalla completa saca el navegador a segundo plano y el robot se pausa.
- [ ] **Hotspot de reserva guardado en la Pi el martes:** la Pi solo se conecta a redes que ya conoce; sin dejarlo configurado antes, el jueves no sirve.
- [ ] **Temperatura de la Pi** antes de cada intento: `vcgencmd measure_temp` (y `vcgencmd get_throttled` → `0x0`). Si pasa de ~75 °C, dejarla enfriar con la tapa abierta.
- [ ] **Entre el intento 1 y el 2:** si cambia la luz (sol, persianas) repetir la referencia de suelo; revisar batería (≥ 7,6 V); rearmar si hubo PARADA; TERMINAR antes del siguiente. Cronometrar el martes cuánto se tarda en reiniciar.
- [ ] **Decisión final con bahía limpia:** `referencia_suelo.sh --probar` solo mira el suelo; un residuo del modelo con confianza ≥ 0,90 se mantiene como INCIDENCIA. El caso P04L (bahía limpia sin Internet) es el que confirma que la decisión final sale OK.
- [ ] **Agarre puesto antes de calibrar** (cambia la altura del robot): si se cambia después, repetir grises, velocidad y referencia de suelo.

## Referencia de suelo limpio (justo antes de los intentos, 2 min)
El modelo v1 ha dado INCIDENCIA en suelo limpio. La referencia complementa el modelo. Un residuo con confianza ≥0,90 conserva INCIDENCIA y los fallos de inferencia o de puntuación impiden confirmar suelo limpio.
- [ ] Bahía **limpia**, robot parado sobre la marca, misma luz que en el intento, nadie en el encuadre.
- [ ] `sh scripts/referencia_suelo.sh --pan-pin PX --tilt-pin PY --camara-verificada` (mismo `--tilt-suelo` que en la misión si lo cambiasteis). Entre foto y foto mover el robot 1-2 cm o girarlo un poco. Debe acabar en «Referencia guardada».
- [ ] Comprobar: poner un residuo en la bahía y `sh scripts/referencia_suelo.sh --probar --pan-pin PX --tilt-pin PY --camara-verificada` → INCIDENCIA; quitarlo y repetir → OK. Si la luz cambia mucho (sol, persianas), repetir la referencia.
- [ ] En cada intento añadir `--referencia-suelo datos/referencia_suelo` a los `<ajustes>`.
- No detecta un objeto liso del mismo color que el suelo. Más luz de la de la referencia (+20 %) puede dar INCIDENCIA (lado seguro).

## Cada intento (1 y 2)
1. Robot en la salida y bloque a más de 60 cm. La pista tiene que estar despejada y nadie al alcance de las ruedas.
2. Empezar a grabar el vídeo y anotar la hora UTC.
3. En la Pi:
   `sh scripts/ensayo_mision.sh --intento N --linea --api --persona NOMBRE --intervenciones 0 -- --camara-suelo --pan-pin PX --tilt-pin PY --camara-verificada <ajustes>`
4. Escribir `s` para confirmar. Después pulsar INICIO en el móvil.
5. Retirar el bloque cuando el robot esté esperando. Tiene que reanudar solo tras unos 2 s con la vía libre.
6. Bahía: el robot captura y decide con los motores parados. Para el caso offline, mantener el panel en la LAN. Restaurar Internet desde la segunda terminal y dejar abierta la misión hasta comprobar el informe de la misma foto.
7. Cerrar con normalidad o con Ctrl+C. Nunca con `kill`, porque entonces no se genera el informe.
8. Si alguien toca el robot, anotarlo en `--intervenciones` (vuelve a lanzar con el número correcto si hace falta repetir).

**Si algo va mal:** pulsar PARADA en el móvil. Si no para, interruptor de la HAT. El robot queda enclavado y hay que rearmar antes del siguiente intento.

## Al terminar
- [ ] `python3 tools/resumen_intervalos_panel.py --archivo datos/telemetria/mision_<id>_panel_intervalos.jsonl` (≤ 1 s: PASA)
- [ ] `python3 tools/linea_tiempo.py --log datos/ensayos/ensayo_intentoN_*.log --resumen datos/misiones/<id>/eventos.json --inicio-video HH:MM:SS --salida linea_N.md`
- [ ] `python3 tools/extraer_api.py --registro datos/informes_api.jsonl --mision ID --evidencia-h4 --salida datos/api-ID.md` (sustituir ID por la misión del turno). Con una imagen válida por intento, usar `--n 1` para cada ID y cotejar que son fotos distintas.
- [ ] Abrir `datos/misiones/ID/informe.html` junto con el resumen de intervalos y el vídeo de parada. Conservar también los fallos y los resultados incompletos.
- [ ] `python3 tools/comparar_ensayos.py --archivo datos/ensayos.csv --mediciones mediciones_AAAA-MM-DD.csv --ensayos intento1,intento2 --salida comparacion.md`
- [ ] `sh scripts/recoger_evidencias.sh sistema` y `PI_HOST=admin@<IP> sh scripts/recoger_evidencias.sh empaquetar`. Luego hacer el `scp` que imprime al PC. Ambos guardan el journal de `uax-supervisor`, `uax-mcu-hold` y `uax-h4` y `journalctl --list-boots`. Sin PC: `sh scripts/recoger_evidencias.sh empaquetar --salida /media/<usuario>/<USB>` y `sync` antes de quitar el USB.
- [ ] Pasar al repo de clase **solo lo medido**: `docs/hitos/H4.md`, `docs/pruebas.md` y `docs/ia.md`.

## Plan B
| Problema | Qué hacer |
|---|---|
| No llega a la bahía en 60 s (60 s es el máximo del código) | retirar el bloque antes, bajar `--via-libre-s` (p. ej. 1.0) o subir `--linea-velocidad` hasta 0,30, solo con lo probado en los previos |
| Pierde la línea en la curva | bajar `--linea-velocidad` (0,20) o subir `--linea-kp`, según lo probado en los previos. Si la curva es ≥ 90° / zigzag y en previos falló el bloqueo: probar `-- --linea-marcha-atras` (settle 0,15 s por defecto; `--linea-settle-s 0` = búsqueda corta). Validar en suelo con interruptor antes del reto; ver README «Marcha atrás / K-turn» y `tests/test_line_recovery_kturn.py` |
| No hay Internet | La decisión local sigue funcionando. Mantener la misión abierta y usar `red_internet.sh estado` para comprobar rutas. Tras restaurar, comprobar que llega una respuesta HTTPS real. El reintento cubre red, timeout, 429 y 5xx dentro de su ventana. |
| El supervisor falla en §11 | Conservar el registro, diagnosticar en banco y repetir antes de ir a pista. Si persiste, avisar al docente. Último recurso, solo con su visto bueno: desinstalar (GUIA §11 «Revertir») y trabajar con `--sin-supervisor-autorizado-por NOMBRE` y la mano en el interruptor |
| La voz dice «No arranco. Rearmad el supervisor» | Rearmar (comando de arriba) y volver a pulsar INICIO |
| La cinta es tan ancha que los 3 grises la ven en recta y salta `ALL_LINE_TIMEOUT` | `--linea-tres-max-s 4`, comprobado en la sonda (§13.3) |
| Salta `STALL_DETECTED` sin estar atascado | Revisar eco, agarre y avance en el previo. Ajuste rápido: `--atasco-s 4`, o `--atasco-s 0` para desactivarlo (validarlo en un previo). La voz dice «Estoy atascado» |
| Aparece `EARLY_STATION_MARK` | Se confirmó una marca antes del mínimo de marcha. Revisar la pista y la calibración. El filtro `--bahia-min-marcha-s S` es opcional, se calibra en los previos y bloquea sin inspeccionar; la voz dice «Marca de bahía demasiado pronto». |
| El sorteo (`--sortear-obstaculos`, botón SORTEAR) no rodea el bloque o falla | **Solo con el robot ya probado en banco; nunca en la prueba sin ensayarlo.** Calibrar en un previo con el bloque real y la mano en el interruptor: `--sortear-lado` (izquierda/derecha según el espacio libre), `--sortear-giro-grados` (10-35; el servo recorta a 25) y `--sortear-tiempos SALIDA,PARALELO,VUELTA_MAX` (defecto 1.0,1.2,3.0 s; suma ≤ 8). `ENTRY_MARGIN_CM` (7 cm) y la velocidad tope 0,25 son estimaciones: dependen de la velocidad REAL a 0,25, a medir en banco con `tools/medir_velocidad.py` (no hay valor medido aún). Con ~6 cm/s los defectos NO rodean un bloque ancho: subir SALIDA (hasta 3) y VUELTA_MAX, y dejar sitio al lado. `AVOID_BLOCKED` («Algo delante. Me paro»): algo a < `stop_cm` durante la maniobra o ultrasonido inválido > 0,3 s; alargar SALIDA o cambiar de lado. `AVOID_LINE_NOT_FOUND` («No encuentro la línea. Me paro»): la vuelta no cruzó la cinta; subir VUELTA_MAX o ajustar giro/lado. En ambos casos la misión termina parada: recolocar a mano y rearmar. Si no se calibra, no usar SORTEAR: SEGUIR (retirar el bloque) es lo seguro |
| `DISK_FULL` al lanzar (menos de 100 MiB libres) | Empaquetar evidencias, copiarlas y borrar capturas antiguas; relanzar |
| INICIO rechazado `NO_LINE_UNDER_ROBOT` | Colocar el robot centrado sobre la cinta y pulsar otra vez |
| INICIO rechazado `MISSION_ENDED` | La misión ya terminó: TERMINAR en el panel (o Ctrl+C) y lanzar el siguiente intento |
| Se corta el SSH y no hay portátil | Desde un móvil distinto del del panel con un cliente SSH: `ssh admin@<IP>` y `tmux attach -t reto` |
| El panel no carga en el móvil | El móvil tiene que estar en la misma red que la Pi. Usar la URL que imprime `ensayo_mision.sh` (no compartirla fuera del equipo) |
