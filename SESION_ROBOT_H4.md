# Sesión con el robot · H4 (guía para la próxima sesión)

> Pruebas nuevas de H4 (mando por móvil, app de incidencias, voz, calibraciones nuevas, simuladores y fases de la búsqueda): [GUIA_PRUEBAS_H4.md](GUIA_PRUEBAS_H4.md). Esta guía sigue siendo la base de patrulla, cámara, odometría y búsqueda.
> **Reto del 17-dic (modo línea):** calibración en la moqueta, sonda, previos e intentos en GUIA §13; guion del turno en [docs/GUION_RETO_17DIC.md](docs/GUION_RETO_17DIC.md). La calibración de 4.2 debe seguir el procedimiento de GUIA §13.2 (parche negro para LÍNEA, papel en 3–4 capas para MARCA).

Guía paso a paso para quien no estuvo en las sesiones anteriores. Va **después** de [SESION_FINAL_H3.md](SESION_FINAL_H3.md) (guía exprés) y de [SESION_ROBOT_H3.md](SESION_ROBOT_H3.md) (guía larga, para cuando algo falla). Seguid el orden. Un comando por paso.

**Novedades desde el 30 nov** (`git log -8`):
- `f823ca9` vigilancia del suelo integrada en la misión (desactivada por defecto).
- `a7a62e8` base de la vigilancia y `scripts/check_camera_servo.sh` (medir los servos de la cámara).
- `0b65ba8` y `473610d` patrulla multi-bahía (`--patrulla N`, `--patrulla-volver`, etc.).
- `3a602a3` odometría y calibración de velocidad. `77b0fe8` velocidad hasta 0,70.

**Cómo marcar:** cambiad `[ ]` por `[x]`. Si un paso falla, copiad el error completo en «Resultado», haced foto y seguid con lo que no dependa de él.

**Placeholders:** `NOMBRE` = quien supervisa. `AAAA-MM-DD` = fecha de la sesión (la misma en todos los comandos).

---

## Reglas que no cambian

- **Supervisor ENCENDIDO tras el banco (regla del 10-dic, sustituye a la del 3-dic).** Antes de cualquier prueba en suelo se pasa GUIA_PRUEBAS_H4.md §11 con las ruedas en el aire; si pasa, el supervisor queda instalado y habilitado, se rearma al empezar cada sesión y las misiones se lanzan **sin** `--sin-supervisor-*`: en los comandos de esta guía **quitad** `--sin-supervisor-confirmado` y `--sin-supervisor-autorizado-por NOMBRE`, pero **dejad el `--`** si detrás quedan opciones de la misión (p. ej. `... --persona NOMBRE --notas "..." -- --patrulla 1 --duracion-s 30`). Esos flags solo se usan si §11 falla (algo gira solo): entonces se desinstala y se trabaja sin supervisor, con el interruptor de la HAT y una persona al lado. Detalle y motivo: GUIA_PRUEBAS_H4.md §13.0. (Decisión anterior, 3-dic, histórica: supervisor desactivado en suelo porque el arreglo del incidente del 30-nov estaba sin validar.)
- Mano en el interruptor de la HAT siempre que haya motores. **Nunca encima de una mesa.** En banco, ruedas en el aire. En moqueta, 200–400 g sobre las ruedas traseras.
- **Terminal de la misión: no escribir nada.** S, P o espacio paran el robot. Entre rondas solo **R** (robot colocado) y **A** (incidencia revisada).
- **Panel:** URL completa con `?clave=…`. Sin la clave da 403. Usadlo en el móvil, en primer plano.
- **Velocidad:** suelo (`--suelo`) a 0,6; modo línea (`--linea`) a 0,30 como máximo.
- **Cámara:** una cosa a la vez. Nada de `infer_image` ni `rpicam-hello` en otra terminal.
- **Secretos:** clave del panel, `datos/sesion.env` y clave de la API no van al grupo, a GitHub ni a capturas (paso 6).
- **Grabar:** móvil en horizontal con robot y panel en el encuadre. Al empezar, decid en voz alta fecha, paso y supervisor. Nombre: `h4_<paso>_<descripcion>.mp4`.

---

## 0. Puesta a punto en la Pi

- [ ] **0.1** Ver los cambios locales de la Pi (solo lectura): `cd ~/UAX-efecto-invernadero && git status --short`. Esperado: `M` solo en `src/robotica/autonomy.py` y `src/robotica/mission_cli.py`. Si sale algo más, avisad antes de seguir.
  Resultado/observaciones: ____
- [ ] **0.2** Descartar esos cambios locales: `git checkout -- src/robotica/autonomy.py src/robotica/mission_cli.py`
  Resultado/observaciones: ____
- [ ] **0.3** Actualizar el código: `git pull` (si pide passphrase o da `Permission denied`: paso 1.3 de `SESION_ROBOT_H3.md`).
  Resultado/observaciones: ____
- [ ] **0.4** Comprobar el commit (debe ser `f823ca9` o posterior): `git log --oneline -1`
  Resultado/observaciones: ____
- [ ] **0.5** Comprobar la hora: `date`. Si no es hoy: `sudo timedatectl set-ntp true`, esperar 20 s y repetir. Si sigue mal, `preparar_sesion.sh` ofrece ponerla a mano.
  Resultado/observaciones: ____
- [ ] **0.6** Chequeo integral: `sh scripts/preparar_sesion.sh --persona NOMBRE` (contestad `s` a lo que pregunte). Esperado: todo ✔ salvo, como mucho, la API. Cualquier otro ✘, al grupo antes de seguir.
  Resultado/observaciones: ____
- [ ] **0.7** Tests rápidos de lógica (no tocan hardware): `sh scripts/test.sh`. Debe acabar en `OK`.
  Resultado/observaciones: ____

---

## 1. Banco, ruedas en el aire: servos de cámara P0 y P2

**Precondiciones:** robot sobre una caja, ruedas sin tocar el suelo, interruptor de la HAT al alcance, ninguna misión abierta. P1 es la **dirección**: la herramienta lo rechaza.

Secuencia del programa: 0, +5, 0, −5, 0, +10, 0, −10, 0 (tope ±15°), con una pregunta tras cada posición. Respuestas: `a` arriba, `b` abajo, `i` izquierda, `d` derecha, `n` nada, `t` tope (la cámara no se mueve, fuerza el servo o hace ruido: ese sentido se queda en el último ángulo bueno), `r` se movieron las ruedas (aborta), `q` salir. Con `--rango-amplio` se sigue después con ±20 y ±30° (tope duro 35°), necesario para que la vigilancia use tilt −30 y pan ±30; sin él la misión queda limitada a ±10°.

- [ ] **1.1** Crear la carpeta de la sesión: `mkdir -p sesiones/AAAA-MM-DD/registros`
  Resultado/observaciones: ____
- [ ] **1.2** Canal P0: `sh scripts/check_camera_servo.sh --canal P0 --rango-amplio --persona NOMBRE --salida sesiones/AAAA-MM-DD/registros/verificacion_servo_camara.json` (contestad `s` a «ruedas en el aire»). Al final anotad el eje, el signo y el rango del resumen.
  Resultado/observaciones (P0 es pan / tilt; signo; rango): ____
- [ ] **1.3** Canal P2, mismo fichero (cada ejecución añade una entrada): `sh scripts/check_camera_servo.sh --canal P2 --rango-amplio --persona NOMBRE --salida sesiones/AAAA-MM-DD/registros/verificacion_servo_camara.json`
  Resultado/observaciones (P2 es pan / tilt; signo; rango): ____
- [ ] **1.4** Comprobar las dos entradas: `cat sesiones/AAAA-MM-DD/registros/verificacion_servo_camara.json`
  Resultado/observaciones: ____
- [ ] **1.5** (Sin comando) Conclusión: **pan = PX**, **tilt = PY** (P0 o P2, distintos, nunca P1) y el signo positivo de cada uno. Se usa en el 4.6.
  Resultado/observaciones: ____

---

## 2. Banco: lectura de grises (solo lectura, no mueve nada)

Robot en el banco, ruedas en el aire, sujetado con la mano. Los tres sensores deben quedar sobre la superficie de cada paso. Comando para los tres pasos: `sh scripts/read_sensors.sh --gris-izquierdo A0 --gris-central A1 --gris-derecho A2 --cableado-verificado --muestras 10 --intervalo 0.5`

- [ ] **2.1** Sobre una hoja blanca (suelo). Ejecutad el comando.
  Resultado/observaciones (valores de A0, A1, A2): ____
- [ ] **2.2** Sobre la cinta negra (línea). Ejecutad el comando.
  Resultado/observaciones (valores de A0, A1, A2): ____
- [ ] **2.3** Sin nada debajo (borde de la mesa o sensores sobre el vacío). Es el **hueco**. Ejecutad el comando.
  Resultado/observaciones (valores de A0, A1, A2): ____
- [ ] **2.4** (Sin comando) Criterio del programa: el umbral de hueco por canal es `max(mínimo del suelo × 0,5; 80)`. El hueco debe quedar **por debajo** del umbral en los tres canales, y suelo y línea **por encima**. Si no se cumple, no uséis `--precipicio-grises`.
  Resultado/observaciones: ____

---

## 3. Simulador en el portátil (sin robot)

Antes: `git pull` en el portátil. Desde la carpeta del repo, en Git Bash. El script imprime la URL del panel: abridla en el móvil (misma Wi-Fi). Ctrl+C para salir.

- [ ] **3.1** Patrulla de 3 bahías y vuelta a la salida: `sh scripts/simular_mision.sh --linea --patrulla 3 --patrulla-volver --rondas 1`. Esperado: bahías 1, 2 y 3, vuelta a la salida, patrulla COMPLETA.
  Resultado/observaciones: ____
- [ ] **3.2** Hueco con precipicio en parar: `sh scripts/simular_mision.sh --linea --sim-hueco-cm 40 --precipicio-grises parar --rondas 1`. Esperado: PARADA enclavada por `CLIFF_DETECTED`.
  Resultado/observaciones: ____
- [ ] **3.3** Residuo en la ruta con vigilancia en observar: `sh scripts/simular_mision.sh --linea --patrulla 2 --patrulla-pausa-s 1 --vigilancia-camara observar --sim-residuo-ruta-cm 20 --rondas 1`. Esperado: aparece `RESIDUE_EN_RUTA` (tramo y segundos), la misión sigue y la patrulla termina COMPLETA.
  Resultado/observaciones: ____
- [ ] **3.4** (Opcional) El hueco de 3.2 con `--precipicio-grises avisar` en lugar de `parar`. Esperado: aviso con velocidad ×0,6, sin parada.
  Resultado/observaciones: ____

---

## 4. Suelo: pista, calibración y pruebas por pasos

- [ ] **4.0** (Sin comando) Preparar: línea negra recta con la curva que se acuerde; **3 marcas de bahía** (cinta o folio blanco, transversales, **de al menos 15 cm en el sentido de la marcha**, con los tres sensores pasando sobre cada una); marca de salida (frontal del robot); caja o pared al fondo **a menos de 4 m**; zona despejada, sin personas; mano en el interruptor de la HAT.
  Resultado/observaciones: ____
- [ ] **4.1** Ver la dirección y el botón (sin mostrar la clave): `grep -E '^(SERVO_ARGS|BOTON_ARGS)=' datos/sesion.env`. `SERVO_ARGS` debe llevar la dirección del paso 4.2.4 de H3. `BOTON_ARGS` no puede estar vacío (si lo está: `sudo pinctrl set 25 ip pu` y repetir el 0.6).
  Resultado/observaciones: ____
- [ ] **4.2** Calibrar sobre SUELO, LÍNEA y MARCA (20 lecturas por superficie): `sh scripts/calibrate_grayscale.sh --izquierdo A0 --central A1 --derecho A2 --con-marca --muestras 20 --cableado-verificado --sobrescribir`. Sin marca calibrada, la patrulla no arranca.
  Resultado/observaciones: ____

**Antes de cada prueba de los pasos 4.3 a 4.8:** robot en la salida; panel con la URL completa en el móvil; INICIO solo cuando diga CONECTADO. Al acabar, Ctrl+C **una vez**. En cada lanzamiento, confirmad con `s` en la lista de comprobación.

- [ ] **4.3** Patrulla de 1 bahía: `sh scripts/ensayo_mision.sh --ensayo pat1-1 --linea --persona NOMBRE --notas "patrulla 1 bahia" --sin-supervisor-confirmado -- --sin-supervisor-autorizado-por NOMBRE --patrulla 1 --duracion-s 30`. Esperado: sigue la línea, para en la bahía, inspecciona y da OK o INCIDENCIA.
  Resultado/observaciones: ____
- [ ] **4.4** Patrulla de 3 bahías: `sh scripts/ensayo_mision.sh --ensayo pat3-1 --linea --persona NOMBRE --notas "patrulla 3 bahias" --sin-supervisor-confirmado -- --sin-supervisor-autorizado-por NOMBRE --patrulla 3 --duracion-s 30`. Esperado: bahías 1, 2 y 3 en orden; se para en la última.
  Resultado/observaciones: ____
- [ ] **4.5** Patrulla de 3 bahías y vuelta: `sh scripts/ensayo_mision.sh --ensayo pat3v-1 --linea --persona NOMBRE --notas "patrulla 3 y volver" --sin-supervisor-confirmado -- --sin-supervisor-autorizado-por NOMBRE --patrulla 3 --patrulla-volver --duracion-s 30`. Esperado: tras la 3.ª bahía sigue la línea hasta la marca de salida y se para.
  Resultado/observaciones: ____
- [ ] **4.6** Vigilancia de cámara en observar. Cambiad `PX` y `PY` por lo del 1.5 (si no, el programa no arranca): `sh scripts/ensayo_mision.sh --ensayo vig-obs-1 --linea --persona NOMBRE --notas "vigilancia observar" --sin-supervisor-confirmado -- --sin-supervisor-autorizado-por NOMBRE --patrulla 3 --patrulla-volver --duracion-s 30 --vigilancia-camara observar --pan-pin PX --tilt-pin PY --camara-verificada --verificacion-camara sesiones/AAAA-MM-DD/registros/verificacion_servo_camara.json`. Esperado: solo registra, no frena.
  Resultado/observaciones: ____
- [ ] **4.7** Vigilancia en avisar: el mismo comando de 4.6 con `--ensayo vig-avi-1`, `--notas "vigilancia avisar"` y `--vigilancia-camara avisar`. Esperado: avisa y baja a ×0,6; no para.
  Resultado/observaciones: ____
- [ ] **4.8a** Precipicio en avisar, **solo con el tablón de protección colocado** (acordado con Lorenzo), mano en el interruptor y nadie en la pista: `sh scripts/ensayo_mision.sh --ensayo prec-avi-1 --linea --persona NOMBRE --notas "precipicio avisar, tablon" --sin-supervisor-confirmado -- --sin-supervisor-autorizado-por NOMBRE --patrulla 1 --duracion-s 30 --precipicio-grises avisar`
  Resultado/observaciones: ____
- [ ] **4.8b** Precipicio en parar, solo si 4.8a fue bien: `sh scripts/ensayo_mision.sh --ensayo prec-par-1 --linea --persona NOMBRE --notas "precipicio parar, tablon" --sin-supervisor-confirmado -- --sin-supervisor-autorizado-por NOMBRE --patrulla 1 --duracion-s 30 --precipicio-grises parar`. Esperado: con los tres sensores en el hueco, PARADA enclavada (`CLIFF_DETECTED`).
  Resultado/observaciones: ____

---

## 5. Seguridad de la patrulla (pruebas de parada)

Cada prueba empieza con el robot en la salida. Si queda una parada enclavada: Ctrl+C en la terminal, `sh scripts/preparar_sesion.sh --persona NOMBRE` (ofrece rearmar; no funciona con una misión abierta) y volver a lanzar.

- [ ] **5.1** PARADA en tramo: `sh scripts/ensayo_mision.sh --ensayo seg1-1 --linea --persona NOMBRE --notas "PARADA en tramo" --sin-supervisor-confirmado -- --sin-supervisor-autorizado-por NOMBRE --patrulla 3 --patrulla-volver --patrulla-pausa-s 5 --duracion-s 30`. Con el robot en marcha, PARADA en el panel. Esperado: para y **no reanuda sola**. Anotad el tiempo del vídeo.
  Resultado/observaciones: ____
- [ ] **5.2** PARADA en inspección: `sh scripts/ensayo_mision.sh --ensayo seg2-1 --linea --persona NOMBRE --notas "PARADA en inspeccion" --sin-supervisor-confirmado -- --sin-supervisor-autorizado-por NOMBRE --patrulla 2 --patrulla-volver --duracion-s 30`. PARADA durante INSPECCIÓN (las 3 fotos). Esperado: al terminar no avanza.
  Resultado/observaciones: ____
- [ ] **5.3** PARADA en cuenta atrás: `sh scripts/ensayo_mision.sh --ensayo seg3-1 --linea --persona NOMBRE --notas "PARADA en cuenta atras" --sin-supervisor-confirmado -- --sin-supervisor-autorizado-por NOMBRE --patrulla 2 --patrulla-pausa-s 10 --duracion-s 30`. PARADA durante «REANUDA EN N s». Esperado: la cuenta se detiene y el robot no sigue.
  Resultado/observaciones: ____
- [ ] **5.4** Corte de Wi-Fi durante la inspección: `sh scripts/ensayo_mision.sh --ensayo seg4-1 --linea --persona NOMBRE --notas "corte Wi-Fi en inspeccion" --sin-supervisor-confirmado -- --sin-supervisor-autorizado-por NOMBRE --patrulla 2 --patrulla-volver --patrulla-pausa-s 3 --duracion-s 30`. Durante INSPECCIÓN, poned el móvil en **modo avión** 15 s y quitadlo. Comprobad que la IP del móvil empieza igual que la del portátil. Esperado: ENLACE PERDIDO y el robot queda **parado aunque el enlace vuelva**.
  Resultado/observaciones: ____
- [ ] **5.5** Reconocimiento de incidencia (ack): poned una lata delante de la bahía 1 para forzar INCIDENCIA. `sh scripts/ensayo_mision.sh --ensayo ack-1 --linea --persona NOMBRE --notas "esperar ack" --sin-supervisor-confirmado -- --sin-supervisor-autorizado-por NOMBRE --patrulla 3 --patrulla-volver --patrulla-esperar-ack --duracion-s 30`. Esperado: ante la INCIDENCIA espera. Pulsad «Incidencia revisada» (o **A** en la terminal): **no** debe moverse hasta un INICIO nuevo.
  Resultado/observaciones: ____

---

## 6. Qué guardar, qué no subir, cómo apagar

- [ ] **6.1** Buscar claves en los registros: `grep -rl "clave=" datos/ sesiones/ 2>/dev/null`. Los logs de ensayo guardan la URL del panel con `?clave=` y el empaquetador solo filtra `UAX_PANEL_TOKEN=` y `UAX_API_KEY=`. Si sale algún fichero: `sed -i 's/clave=[^ ]*/clave=REDACTADA/g' datos/ensayos/*.log`. Si una clave ha salido de la Pi, cambiadla.
  Resultado/observaciones: ____
- [ ] **6.2** Resumen de mediciones y tabla: `sh scripts/mediciones.sh resumen` y `python3 tools/resumen_ensayos.py tabla > datos/tabla_ensayos_h4.md`. Anotad solo lo medido con cinta o vídeo, con `sh scripts/mediciones.sh anotar --ensayo latencia_parada_movil --persona NOMBRE --valor MS_MEDIDOS --notas "5.1"` (poned el valor real, no uséis ejemplos).
  Resultado/observaciones: ____
- [ ] **6.3** Empaquetar: `sh scripts/recoger_evidencias.sh empaquetar --nombre sesion-h4`. Incluye `datos/`, `mediciones_*.csv`, `calibracion_grises.json`, los `bench_stop_*.txt` y `capturas/mision`. **No incluye** `sesiones/AAAA-MM-DD/` (va aparte) ni `models/*.tflite`; excluye los ficheros con claves. Anotad la ruta que imprime.
  Resultado/observaciones (ruta del paquete): ____
- [ ] **6.4** En el **portátil**, copiar el paquete con el `scp` que imprimió el paso 6.3.
  Resultado/observaciones: ____
- [ ] **6.5** En el **portátil**, copiar la carpeta de la sesión: `scp -r admin@raspberrypi.local:UAX-efecto-invernadero/sesiones/AAAA-MM-DD .`
  Resultado/observaciones: ____
- [ ] **6.6** **No subir** a Drive, GitHub ni al grupo: `datos/sesion.env`, cualquier URL con `?clave=`, la clave de la API ni capturas donde se vea la URL del panel. **Sí subir:** el `.tar.gz`, `sesiones/AAAA-MM-DD`, los vídeos (`h4_<paso>_…`) y las capturas sin URL.
  Resultado/observaciones: ____
- [ ] **6.7** Apagar: `sudo poweroff`. Esperad a que se apague el LED verde y después apagad el interruptor de la HAT.
  Resultado/observaciones: ____

---

## Si algo falla

| Problema | Qué hacer |
| --- | --- |
| `git pull` pide passphrase | Paso 1.3 de `SESION_ROBOT_H3.md` |
| `check_camera_servo.sh` rechaza el canal | Es P1, la dirección: usad P0 o P2 |
| `calibrate_grayscale.sh` no distingue suelo, línea o marca | Otra cinta o superficie, y repetir el 4.2 |
| `ensayo_mision.sh` pide `SERVO_ARGS` o `calibracion_grises.json` | Repetir 4.1 y 4.2 |
| `--pan-pin` o `--tilt-pin` no válidos | Sustituid `PX`/`PY` por P0 o P2 (paso 1.5) |
| `CAMERA_PINS_REQUIRE_CAMERA_VERIFIED` | Falta `--camara-verificada` o un pin |
| La patrulla no arranca o para en la primera marca | Marcas de 15 cm o más en el sentido de la marcha, y calibración con marca |
| `PUERTO 8080 OCUPADO` | `pkill -f mission_cli` y repetir |
| INICIO desactivado en el panel | Mirad el motivo junto al botón (segundo plano, enlace caído o parada enclavada) |
| Las ruedas no paran con nada, o se mueven sin INICIO | Interruptor de la HAT. No sigáis con ese bloque y avisad a Lorenzo |

---

## 7. Modo búsqueda autónoma

Un solo comando: el robot explora buscando basura, esquiva obstáculos sin quedarse pillado, tolera fallos del ultrasonido apoyándose en la cámara, ante un residuo para y dice «Inspeccionando», decide con el modelo local **y** la API, crea la incidencia (foto, informe, ubicación, zona, responsables), dice «Basura encontrada: X», espera el «aviso recibido» de la app (máximo 60 s) y sigue. Habla en cada evento. Todo pasa por el StopArbiter y el supervisor igual que la misión. La API **solo puede añadir** parada o esquiva: nunca desbloquea un obstáculo, un precipicio ni una parada.

Código: `search_runner.py` (bucle), `search_inspect.py` (foto + modelo + juez en un hilo), `search_vision.py`, `search_state.py` (`robot_estado.json`), `search_hardware.py`, `search_cli.py`, `search_sim.py` + `search_sim_ai.py` (simulador). También sirve `sh scripts/mission.sh --modo busqueda ...` (solo enruta a `search_cli`).

**Convención del mapa (la de la app):** x hacia delante al arrancar, **y positiva a la derecha**, rumbo en grados **en sentido horario** (0 = +x). La odometría usa la convención matemática y se convierte en un solo sitio (`search_state.map_pose`). El origen es el punto de salida; es el mismo de `config/zonas.json`. Las posiciones son **estimadas** (sin encoders: la deriva crece con el recorrido).

### 7.1 Preparar la app de incidencias (una vez)

- [ ] Crear los usuarios (el token sale una sola vez, guardadlo): `PYTHONPATH=src python3 -m robotica.app_users nuevo --usuario R1` (repetid con R2 y R3, que son los responsables de `config/zonas.example.json`, y con OPERADOR, que es un usuario fijo del código y no está en las zonas; copiad a `config/zonas.json` solo si cambiáis zonas; alias, nunca nombres reales).
- [ ] Arrancar la app (otro proceso, puerto 8091): `sh scripts/app_incidencias.sh --host 0.0.0.0` (sin `--host` solo escucha en la propia Pi y los móviles no entran) y abrir `http://<IP>:8091/?clave=<token>`.

### 7.2 Simulador en el PC (sin robot)

- [ ] Prueba rápida, voz en el registro: `sh scripts/busqueda.sh --simulado --sim-acelerar 4 --busqueda-max-s 120`. Los datos van a una carpeta temporal que imprime el log.
- [ ] Para verlo en la app: `sh scripts/busqueda.sh --simulado --datos-dir datos --sim-acelerar 2` y la app en otra terminal. En el simulador una «persona de la app» marca el aviso a los 6 s (`--sim-aviso-s`); con `--sim-sin-aviso` nadie lo marca (comprobad que vence a `--busqueda-aviso-max-s` y sigue). `--sim-api-caida` simula la API caída; `--sin-api` la desactiva.
- [ ] Parar con Ctrl+C: debe decir «Parada» y terminar sin ejecutar nada más.
- [ ] Suite automática: `python -I -S -B -c "import sys,unittest;sys.path.insert(0,'src');unittest.main(module=None,argv=['x','discover','-s','tests','-t','tests','-p','test_e2e_busqueda.py'])"` (reloj falso, unos 6 s).

### 7.3 Banco, ruedas en el aire (el robot NO toca el suelo)

Requisitos ya hechos en bloques anteriores: dirección medida (1.x), servos de cámara verificados, calibración de grises si queréis precipicio. Supervisor: según «Reglas que no cambian» (encendido si GUIA §11 pasó).

- [ ] Comando (sustituid PX/PY por los pines verificados; añadid `--sin-supervisor-autorizado-por NOMBRE` **solo si el supervisor no está instalado** (GUIA §11 no pasó), porque sin supervisor listo no arranca):
  `sh scripts/busqueda.sh --ultrasonido D2:D3 --modelo-dir models/actual --servo-verificado --pan-pin PX --tilt-pin PY --camara-verificada --calibracion-grises calibracion_grises.json --velocidad 0.3 --busqueda-max-s 60 --cableado-verificado --zona-despejada-confirmada --interruptor-hat-accesible --avance-fisico-supervisado`
- [ ] Observar: las ruedas giran hacia delante; al acercar la mano al ultrasonido paran y hacen una maniobra (marcha atrás con la dirección contraria y giro); la dirección gira hacia el lado correcto (negativo = izquierda); la cámara barre poco (±8°); acercar una lata a la cámara dispara «Inspeccionando» y la incidencia aparece en la app con foto.
- [ ] Tapar el ultrasonido con un trapo: el robot **no** debe pararse en seco; debe ir más lento apoyándose en la cámara.
- [ ] Probar PARADA: ESPACIO y Ctrl+C paran las ruedas en menos de un ciclo (~50 ms) y dicen «Parada». (La parada por pérdida del supervisor solo se prueba en GUIA §11, con el supervisor instalado.)

### 7.4 Suelo a 0.4, y después a 0.6

- [ ] Zona despejada de 2 x 2 m con paredes de cartón o cajas altas, un obstáculo bajo (<10 cm) y 2-3 residuos. Suelo a 0.4: mismo comando con `--velocidad 0.4 --busqueda-max-s 120`.
- [ ] Si no hay sorpresas (anotad cada una): `--velocidad 0.6` (tope) y `--busqueda-max-s 300`.
- [ ] Observar y anotar: ¿se queda pillado? (cuántas veces dice «Estoy atascado»); ¿roza paredes u obstáculos bajos?; ¿llega a pararse sin motivo?; ¿la ubicación de las incidencias en el mapa coincide con la real (cinta métrica)?; ¿la foto es útil?; ¿cuánto tarda la inspección (modelo + API)?; ¿el aviso recibido en la app reanuda la marcha?; ¿qué ocurre con la API caída (quitad el Wi-Fi)? Esperado: «Sin respuesta de la API», decide el modelo local y la incidencia dice `LOCAL`.
  Resultado/observaciones (poned lo medido, no ejemplos): ____

### 7.5 Opciones útiles y límites

| Opción | Efecto |
| --- | --- |
| `--busqueda-max-s` | Tiempo máximo explorando (300 s por defecto); la espera de aviso no cuenta |
| `--busqueda-aviso-max-s 60` | Espera máxima del aviso; vence y sigue buscando |
| `--busqueda-sin-esperar-aviso` | No espera el aviso |
| `--velocidad` | 0,5 por defecto, tope 0,6; la marcha atrás va como mucho al 0,35 |
| `--voz auto\|robot_hat\|espeak\|log\|off` | Voz (el altavoz de la HAT está por verificar en el robot real) |
| `--zonas`, `--sin-api` | Fichero de zonas; sin API externa |
| `--panel --esperar-inicio` | Opcional: INICIO, PARADA y latido desde el panel web (necesita `UAX_PANEL_TOKEN`); **la página del panel no se ha adaptado a este modo** |

Límites conocidos: la odometría integra la marcha atrás, pero sigue siendo una estimación sin encoders; la calibración de velocidad se lee de `datos/velocidad_robot.txt` o `./velocidad_robot.txt`, como en la misión; no hay sensor trasero (la marcha atrás es a ciegas, ≤2 tramos de 1 s por esquiva más uno de reintento); el ultrasonido no ve obstáculos bajos ni laterales; los residuos ya inspeccionados se ignoran en un radio de 70 cm; como mucho 6 incidencias por minuto y ninguna a menos de 40 cm de otra de la misma ejecución.
