# Sesión final H3 · lunes 30 nov y martes 1 dic

**Guía exprés:** un comando por paso; todo lo demás (nombres de archivos, registros, tablas) lo hacen los scripts. **No hay que programar nada.** La guía larga ([SESION_ROBOT_H3.md](SESION_ROBOT_H3.md)) queda como referencia si algo falla.

**Marcad el avance** cambiando `[ ]` por `[x]` (en GitHub: lápiz ✏️) o escribid en el grupo «hecho hasta X». Si un paso falla: foto de la pantalla al grupo y seguid con el siguiente que no dependa de él.

**Qué cubre cada bloque (requisitos del profesor):**

| Requisito H3 | Bloque | Plano del vídeo |
| --- | --- | --- |
| Web en el móvil: telemetría ≥1/s, INICIO/PARADA | B | V1 |
| Misión con sensores y estados + **3 ensayos comparables** | D | V2, V3 |
| IA local: **2 casos reales sin Internet**, uno cambia el estado | E (+ D) | V4 |
| API externa: foto + distancia, respuesta y tiempo | F | V5 |
| Fallo de la API → robot seguro | F | V6 |
| Pérdida de conexión → robot seguro | C | V7 |
| Parada segura (PARADA móvil, tecla, botón, interruptor HAT) | C | V8 |

---

## ⚠️ Lo aprendido el 30 nov (leer antes de empezar)

1. **Supervisor DESACTIVADO.** Con el supervisor activo, tras una parada una rueda giró sola (se paró con el interruptor de la HAT). Está desactivado hasta validar el arreglo en banco. Todas las misiones se lanzan añadiendo al final: `--sin-supervisor-confirmado -- --sin-supervisor-autorizado-por NOMBRE` (después del `--` van las opciones de la misión). No ejecutéis `install_services.sh` ni `systemctl enable` hasta que Lorenzo lo indique.
2. **Panel:** abrid siempre **el enlace completo** con `?clave=…` (guardadlo en Notas). Si recargáis la página sin la clave, da **403**. El panel solo existe mientras corre la misión.
3. **Wi-Fi del móvil:** tras el modo avión el móvil puede volver a **otra red**. Comprobad que su IP empieza igual que la del portátil (p. ej. `10.150.9.`).
4. **Suelo:** en moqueta la rueda patina: **peso de 200–400 g sujeto sobre las ruedas traseras**. Salida a **60 cm** de la caja y `--duracion-s 30`, para que llegue a pararse ante la caja (estado OBSTÁCULO).
5. **Terminal de la misión:** no escribáis ni peguéis nada en ella mientras corre (las letras **S**, **P** y el espacio la paran). Solo **R** entre rondas.
6. **Hora:** tras reiniciar, la Pi vuelve a una fecha antigua; `preparar_sesion.sh` ofrece ponerla a mano (necesario para la API).

**Comando de los ensayos (desde el 30 nov):**

```sh
sh scripts/ensayo_mision.sh --ensayo 3 --suelo --rondas 3 --api --persona NOMBRE --sin-supervisor-confirmado -- --sin-supervisor-autorizado-por NOMBRE --duracion-s 30
```

## Esta noche: ensayo en el portátil, sin robot (opcional, 15 min)

El **modo simulación** ejecuta la misión real (panel, IA, rondas, R/A, estados, API) con un robot, una caja y una cámara simulados. Sirve para que quien lleve el móvil y la terminal practique el flujo de D antes de llegar. No necesita la Pi.

- [ ] **S1** En el portátil, con Git Bash (Windows) o Terminal, en la carpeta del repo del robot (`git pull` antes):

  ```sh
  sh scripts/simular_mision.sh
  ```

  Muestra la dirección del panel: abridla en el móvil (misma Wi-Fi que el portátil). Arriba sale la banda **«SIMULACIÓN — no hay robot»**.
- [ ] **S2** Practicad D1–D5: INICIO → el robot simulado avanza, se para ante la caja, inspecciona y da OK o INCIDENCIA (alterna) → «Incidencia revisada» → **R** en la terminal (en simulación también lo devuelve a la salida) → INICIO. Ctrl+C para salir.
- [ ] **S3** (Opcional) Modo línea del H4: `sh scripts/simular_mision.sh --linea` (pista con curva y bahía simuladas).

Es un ensayo de la lógica, no de la física: no simula inercia, deslizamiento ni luz.

## Antes de empezar (2 min)

- [ ] Una persona con la **mano junto al interruptor de la HAT** siempre que haya motores. Nunca encima de una mesa.
- [ ] Un móvil grabando **en horizontal** cada prueba, con el robot **y** la pantalla del panel o la terminal a la vista. Al empezar cada vídeo decid el **código del plano** (V1, V2…). Grabad de más: luego se corta.
- [ ] Material: cinta métrica, **caja** (bahía/obstáculo), **pared u objeto grande detrás** de la caja (a menos de 2 m), una **lata o botella** y un **papel**, cinta para marcar la salida.

## A. Conectar y preparar (10 min)

- [ ] **A1** Encender el robot (interruptor de la HAT), esperar 1 min y desde el portátil:

  ```sh
  ssh admin@raspberrypi.local
  cd ~/UAX-efecto-invernadero
  git pull
  ```

  Si `git pull` pide contraseña o falla: ver el paso 1.3 de la guía larga (clave nueva de GitHub). **Sin el código nuevo no funciona nada de esta guía.**

  **Reglas para toda la sesión:** (1) lanzad siempre la misión con `ensayo_mision.sh` (carga la configuración y el Python de la IA); (2) nunca uséis la cámara en dos terminales a la vez; (3) en el móvil, usad la dirección con **IP** que da A3, no `raspberrypi.local`.
- [ ] **A2** Solo la **primera vez** tras actualizar (aplica los arreglos del 24 nov):

  ```sh
  sudo sh scripts/install_services.sh --confirmo --grupo admin
  sudo reboot
  ```

  Volved a conectar (A1 sin el `git pull`).
- [ ] **A3** Comprobación de todo en un comando:

  ```sh
  sh scripts/preparar_sesion.sh --persona NOMBRE
  ```

  Revisa hora, código, IA, modelo, supervisor, botón USR, rearme, ultrasonido, temperatura y la API, y **muestra la dirección del panel para el móvil** (y un QR si la Pi tiene `qrencode`). Si pregunta algo con `[s/N]`, contestad `s`. Todo debe salir ✔ salvo, como mucho, la API (si aún no hay clave o no hay Internet, sale ✘ y el resumen dice «Hay fallos»: es normal). 📸 Captura del resumen final.
- [ ] **A4** (Solo si vais a hacer el bloque F) Poner la clave de la API que os pasa Lorenzo **por privado**:

  ```sh
  nano datos/sesion.env
  ```

  Quitad la `#` de las 4 líneas `UAX_API_...`, pegad la clave en `UAX_API_KEY=` y guardad (Ctrl+O, Enter, Ctrl+X). Repetid A3: la línea de la API debe salir ✔. **Nunca** subáis ese archivo ni lo enviéis al grupo.

## B. Panel en el móvil (5 min) · plano V1

- [ ] **B1** Robot **con las ruedas elevadas** sobre una caja y una caja a ~75 cm delante del sensor:

  ```sh
  sh scripts/ensayo_mision.sh --ensayo 0 --banco --persona NOMBRE
  ```

  Antes de lanzar, el script enseña una lista de comprobación de seguridad: si todo se cumple, escribid `s` y Enter (cualquier otra cosa cancela). Pasa lo mismo en todos los ensayos.
- [ ] **B2** En el móvil abrid la dirección que mostró A3. **Solo en el móvil y en primer plano** (nada de pestañas en el portátil). El botón INICIO se activa cuando el enlace está vivo.
- [ ] **B3** 🎥 **V1:** grabad el panel 20 s: estado, **hora que avanza cada segundo**, distancia que cambia al mover la mano delante del sensor, la **fase en grande**, la **batería** y la zona de IA y de API. Enfocad también la línea **«Actualizado hace X ms · intervalo medio · máximo»**: en verde demuestra el «≥1 vez por segundo» que pide el profesor. 📸 Captura del panel.
- [ ] **B4** INICIO → las ruedas giran → a los 8 s se paran, hace 3 fotos y muestra OK/INCIDENCIA. Salid con **Ctrl+C una vez**.

## C. Paradas y pérdida de conexión (20 min, ruedas elevadas) · planos V7 y V8

Antes de cada prueba: si la misión anterior sigue abierta, **Ctrl+C** en su terminal; si el panel mostraba parada enclavada, `sh scripts/preparar_sesion.sh --persona NOMBRE` (ofrece rearmar; no funciona con una misión abierta); y lanzad `sh scripts/ensayo_mision.sh --ensayo 0 --banco --persona NOMBRE`. Grabad **a cámara lenta** con el dedo y las ruedas a la vista.

- [ ] **C1 PARADA del móvil** (🎥 V8): INICIO y, con las ruedas girando, PARADA en el móvil. ×5
- [ ] **C2 Tecla espacio** (🎥 V8): igual, pulsando **espacio** en la terminal. ×5
- [ ] **C3 Botón USR de la HAT** (🎥 V8): igual, pulsando el botón USR. ×5
- [ ] **C4 Pérdida de conexión** (🎥 **V7**): con las ruedas girando, **modo avión** en el móvil. Se para en ≤2 s; al quitar el modo avión el panel dice «ENLACE PERDIDO» / «Contacto recuperado» y el robot **no** vuelve a arrancar solo. ×5
- [ ] **C5 Interruptor de la HAT** (🎥 V8): una vez, con las ruedas girando, apagar con el interruptor. (Después: encender, esperar 1 min, reconectar y A3.)
- [ ] **C6** Anotad cada tiempo (del vídeo: fotogramas desde la pulsación hasta que paran las ruedas ÷ fps × 1000):

  ```sh
  sh scripts/mediciones.sh anotar --ensayo latencia_parada_movil --persona NOMBRE --valor 350 --video V8_c1_1.mp4
  ```

  Ensayos: `latencia_parada_movil`, `latencia_tecla`, `latencia_boton_usr`, `perdida_enlace`. Si no da tiempo a contar fotogramas, se puede hacer en casa con los vídeos: lo importante es **grabarlos**.
- [ ] **C7** (Si sobra tiempo) Repetir los ensayos de banco **B1–B2 de la guía larga** (**B3 suprimido** tras el incidente del 30 nov; no ejecutar) (`SESION_ROBOT_H3.md`, paso 4.3: `bench_stop_tests.sh`, tres terminales y **sudo**) hasta tener 5 de cada uno. No confundir con los pasos B1–B3 de esta guía.

## D. Los 3 ensayos en el suelo (30 min) · planos V2 y V3 — **lo más importante**

> ⚠️ **No paséis al suelo** si en el bloque C alguna parada (PARADA del móvil, espacio, botón USR o modo avión) **no paró las ruedas**. En ese caso: hacedlo todo en banco (ruedas elevadas, `--banco`), grabadlo así y explicadlo en el vídeo como limitación.

Preparación (igual en los tres):
- Caja fija (la **bahía**) y una **pared u objeto grande detrás** a menos de 2 m.
- Marca de salida: frontal del robot a **100 cm** de la caja.
- **Delante de la caja**, en el suelo, poned una **lata o botella** en los ensayos 1 y 3 y **nada** en el 2 (así se ve una INCIDENCIA y un OK).

- [ ] **D1** Robot en la salida y:

  ```sh
  sh scripts/ensayo_mision.sh --ensayo 1 --suelo --rondas 3 --persona NOMBRE --notas "salida 100 cm, lata delante"
  ```

  Con `--rondas 3` se hacen **los 3 ensayos sin relanzar**. **Entre ronda y ronda, en este orden:** 1º si hubo incidencia, «Incidencia revisada» en el panel (o **A**); 2º colocad el robot en la marca de salida; 3º **R** en la terminal del portátil (confirma que está colocado; sin R el robot rechaza INICIO con `ROUND_NOT_CONFIRMED`); 4º INICIO en el móvil. La primera ronda no necesita R. En la tabla de resultados, los tres ensayos aparecen como `ensayo 1`, rondas 1, 2 y 3 (y los de banco como `ensayo 0`).
- [ ] **D2** 🎥 **V2** (ensayo 1, el más completo): INICIO en el móvil → el robot avanza (**desplazamiento**) → se para a ~25 cm de la caja (**obstáculo**) → espera 3 s (**espera**) → hace 3 fotos y la IA decide (**inspección**) → **INCIDENCIA ABIERTA** en rojo en el panel (**estado final decidido por la IA**). La fase en grande del panel va cambiando: DESPLAZAMIENTO → OBSTÁCULO → INSPECCIÓN → INCIDENCIA ABIERTA, y el historial muestra cada cambio con su hora. Grabad robot y móvil juntos.
- [ ] **D2b** Pulsad **«Incidencia revisada»** en el panel (o **A** en la terminal): pasa a INCIDENCIA REVISADA. Sin esto el robot **no acepta** la siguiente ronda (`INCIDENT_NOT_ACKNOWLEDGED`). Es el «resultado de la IA que influye en el estado del robot»: grabadlo.
- [ ] **D3** 📏 Medid con cinta la distancia del frontal a la caja y anotad el margen (distancia − 25):

  ```sh
  sh scripts/mediciones.sh anotar --ensayo distancia_frenado --persona NOMBRE --valor 12 --video V2_ensayo1.mp4
  ```
- [ ] **D4** Volved a poner el robot en la salida, **quitad la lata** (ensayo 2 → debe dar **OK** y el panel **BAHÍA LIMPIA** en verde, sin pedir revisión), pulsad **R** en la terminal y después INICIO. 🎥 **V3**. Medid y anotad como D3.
- [ ] **D5** Robot a la salida, **poned la lata** otra vez (ensayo 3), **R** en la terminal e INICIO. 🎥 **V3**. Medid y anotad. Al acabar, «Incidencia revisada».
- [ ] **D6** Ctrl+C una vez. El script guarda el registro y una fila por ensayo. Ver la tabla:

  ```sh
  python3 tools/resumen_ensayos.py tabla
  ```

  📸 Captura. **Si algún ensayo falla** (no para, se desvía, la IA se equivoca), **también vale**: se apunta y se explica. Si una parada enclavada corta las rondas, rearmad (A3) y lanzad `--ensayo 2 --suelo --rondas 2` para completar.
- [ ] **D7** (Extra) **Reanudación:** en un ensayo, cuando esté parado ante la caja y **antes de 3 s**, retirad la caja de lado: debe volver a avanzar tras 2 s (ve la pared del fondo). 🎥 Útil para el vídeo («obstáculo → espera → reanuda»).

## E. IA sin Internet (10 min) · plano V4

- [ ] **E1** Robot **parado**, cámara mirando el **suelo**:

  ```sh
  sudo -v
  sh scripts/p04_sin_internet.sh --persona NOMBRE
  ```

  `sudo -v` pide la contraseña al principio para que no la pida a mitad. Contestad `s` a «¿Seguir?»; después corta **solo Internet** (la red local, el SSH y el panel siguen), comprueba que `ping` a Internet falla y os guía: suelo limpio → Enter; lata delante → Enter; a «¿caso 3?» podéis contestar `N`. Al terminar **restaura Internet solo** (si pide la contraseña de sudo, escribidla). Si la sesión SSH se cortara, esperad 1 minuto y volved a conectar.
- [ ] **E2** 🎥 **V4:** grabad la terminal con el `ping` fallando y los dos resultados (OK y INCIDENCIA, confianza y **latencia**). 📸 Captura de la tabla final (también queda en `datos/p04/resumen.md`).
- [ ] **E3** El caso que **cambia el estado del robot** ya está en D: OK → **BAHÍA LIMPIA**; INCIDENCIA → **INCIDENCIA ABIERTA**, que bloquea la siguiente ronda hasta revisarla.

## F. API externa y su fallo (10 min) · planos V5 y V6

Requiere A4.

- [ ] **F1** Llamada real con la última foto de la misión y la última distancia medida, y después el fallo forzado:

  ```sh
  sh scripts/prueba_api.sh
  ```

  Necesita una foto de una misión anterior (D o B4). Imprime una tabla (estado, motivo, latencia, riesgo); para ver el informe completo:

  ```sh
  cat datos/api/real_*.json
  ```

  🎥 **V5:** la respuesta (`AVAILABLE`, informe con observación, riesgo y recomendación) y `latency_ms`. 🎥 **V6:** el caso forzado (`UNAVAILABLE`, `TIMEOUT`). 📸 Capturas. Si Gemini responde `HTTP_503` (saturado), esperad 1 minuto y repetid.
- [ ] **F2** Misión completa con la API (en el suelo, como D, una ronda):

  ```sh
  sh scripts/ensayo_mision.sh --ensayo 4 --suelo --api --persona NOMBRE --notas "con API"
  ```

  🎥 **V5:** tras la parada, el panel pasa de `PENDING` al informe de Gemini, **con el robot parado**.
- [ ] **F3** Fallo de la API **en la misión** (🎥 **V6**): igual que F2 pero forzando el timeout:

  ```sh
  UAX_API_TIMEOUT_S=0.01 sh scripts/ensayo_mision.sh --ensayo 5 --suelo --api --persona NOMBRE --notas "API con timeout forzado"
  ```

  El panel muestra `API_NO_DISPONIBLE` y **reintentando** (intento n, próximo en 15 s) y **el robot sigue parado**; la decisión local OK/INCIDENCIA no cambia. Salid con Ctrl+C tras 2 o 3 intentos.
- [ ] **F4 (el mejor plano para V6, como en el reto final)** «Sin Internet → la API espera → vuelve Internet → se envía sola»:
  1. Terminal 1: `sudo -v` y `sh scripts/p04_sin_internet.sh --persona NOMBRE`; contestad `s` a «¿Seguir?» y **dejadlo esperando** en «Pon la cámara… y pulsa Enter» (Internet ya cortado).
  2. Terminal 2: `sh scripts/ensayo_mision.sh --ensayo 6 --suelo --api --persona NOMBRE --notas "API diferida"` e INICIO. Tras la inspección, el panel muestra la decisión local (funciona sin Internet) y la API **reintentando**.
  3. Terminal 1: Ctrl+C → restaura Internet. En ≤15 s el panel pasa a **AVAILABLE** con el informe de Gemini. 🎥 Grabad el panel durante todo el proceso.

## H. Pista del H4 sin motores (opcional, 10 min, si sobra tiempo)

Prepara el reto final (seguir una línea con curva y parar en la bahía) **sin mover el robot solo**.

- [ ] **H1** Montad un tramo de pista: cinta aislante negra de ~2 cm sobre suelo claro, una curva suave (radio ≥40 cm) y al final una banda transversal de otro color (folio blanco) como bahía. `sh scripts/probar_linea.sh --help` lo explica.
- [ ] **H2** Calibrad sobre esa pista (el programa os pide poner los sensores sobre SUELO, LÍNEA y MARCA):

  ```sh
  sh scripts/calibrate_grayscale.sh --izquierdo A0 --central A1 --derecho A2 --con-marca --muestras 20 --cableado-verificado --sobrescribir
  ```
- [ ] **H3** Moved el robot **con la mano** por la recta, la curva y la bahía mientras corre:

  ```sh
  sh scripts/probar_linea.sh --calibracion calibracion_grises.json --cableado-verificado
  ```

  Muestra qué ve cada sensor y hacia dónde giraría (← ↑ →). Ctrl+C da un resumen con avisos. 📸 Captura del resumen.
- [ ] **H4** `python3 tools/analizar_linea.py datos/linea/sonda_*.jsonl > datos/linea/analisis.md` (va en el paquete de G1).

## G. Recoger y enviar (5 min)

- [ ] **G1**

  ```sh
  python3 tools/resumen_ensayos.py tabla > datos/tabla_ensayos.md
  sh scripts/mediciones.sh resumen
  sh scripts/recoger_evidencias.sh empaquetar --nombre sesion-final-h3
  ```

  Copiad al portátil el `.tar.gz` con el `scp` que imprime el último comando.
- [ ] **G2** Subid el `.tar.gz`, **todos los vídeos** (con su código V1…V8 en el nombre) y las capturas al Drive del equipo y avisad en el grupo.
- [ ] **G3** Apagar: `sudo poweroff`, esperar a que se apague el LED verde y después el interruptor de la HAT.

---

## Vídeo de la entrega (4–6 min)

Montad los planos en este orden, con cortes y un rótulo o frase breve por plano. **Anotad el minuto de inicio de cada plano** en la tabla: va en `docs/hitos/H3.md` del repo de clase.

| Plano | Qué se ve | Duración | Minuto en el vídeo |
| --- | --- | --- | --- |
| Intro | Robot, equipo y qué hace la misión (inspección de residuos en una bahía) | 15 s | |
| V1 | Panel en el móvil: fase, hora, distancia, batería, IA, API; línea de frecuencia medida en verde (≥1/s) | 30 s | |
| V2 | Ensayo 1 completo: INICIO → desplazamiento → obstáculo → espera → inspección → INCIDENCIA ABIERTA → «Incidencia revisada» | 60 s | |
| V3 | Ensayos 2 (OK) y 3 en corto + tabla de resultados | 40 s | |
| V4 | IA sin Internet: `ping` falla, suelo limpio → OK, lata → INCIDENCIA, latencias | 40 s | |
| V5 | API: foto + distancia → informe de Gemini y su tiempo; en el panel con el robot parado | 40 s | |
| V6 | Fallo de la API: sin Internet → `API_NO_DISPONIBLE` reintentando, robot parado y decisión local intacta → vuelve Internet → informe recibido (F4) | 35 s | |
| V7 | Pérdida de conexión: modo avión → el robot se para y no reanuda solo | 25 s | |
| V8 | Parada segura: PARADA del móvil, tecla, botón USR e interruptor de la HAT | 30 s | |
| Cierre | Limitaciones y plan para el reto final (seguir línea, más fotos reales para la IA) | 20 s | |

Total ≈ 5 min 25 s. Subidlo al campus → «Proyecto final» → «Evidencia Hito 3» (basta una persona).

## Si algo falla

| Problema | Qué hacer |
| --- | --- |
| `ensayo_mision.sh` dice opción desconocida (`--estacion-por-obstaculo`, `--rondas`) | No se hizo `git pull`: volved a A1 |
| `INCIDENT_NOT_ACKNOWLEDGED` | Pulsad «Incidencia revisada» en el panel (o **A** en la terminal) antes de la siguiente ronda |
| `ROUND_NOT_CONFIRMED` | Falta pulsar **R** en la terminal de la misión tras colocar el robot |
| `STALE_START` | Se pulsó INICIO antes de tiempo (durante la inspección): volved a pulsarlo |
| INICIO desactivado en el panel | Mirad el motivo que aparece al lado: pestaña en segundo plano, enlace caído o parada enclavada (rearmar con A3) |
| `INICIO RECHAZADO (SUPERVISOR_NOT_READY)` | `sh scripts/preparar_sesion.sh` y rearmar |
| No arranca: «vía libre» | El sensor debe ver algo a más de 60 cm (caja a 100 cm o pared). Sin nada delante da `INVALID` |
| Se para ante la caja pero no inspecciona | Esperad 3 s quieto delante; si la caja está a menos de 25 cm desde el principio, no avanza: alejadla |
| La IA se equivoca | Apuntadlo tal cual: es un resultado real |
| `HTTP_503` en la API | Gemini saturado: esperad 1 min y repetid |
| La API da error de certificado o `NETWORK_ERROR` con Internet | La hora de la Pi está mal: `preparar_sesion.sh` ofrece ponerla a mano (o `sudo timedatectl set-ntp false && sudo timedatectl set-time "AAAA-MM-DD HH:MM:00"`) |
| `CAPTURE_ERROR` con «busy» o «in use» | Otra terminal está usando la cámara (`infer_image`, `rpicam-hello`, P04): cerradla. Nunca dos cosas con cámara a la vez |
| La IA da `MODEL_ERROR` o `LOCAL_MODEL_NOT_LOADABLE` | Usad siempre `ensayo_mision.sh` (carga el Python del venv). En una terminal nueva a mano: `export UAX_PYTHON=~/uax-venv/bin/python` |
| `raspberrypi.local` no conecta en el móvil | La Wi-Fi del campus suele bloquear `.local`: usad la dirección con IP que muestra A3 |
| `PUERTO 8080 OCUPADO` | Quedó una misión abierta: `pkill -f mission_cli` y volved a lanzar |
| `TECLADO NO ACTIVO` | Lanzad la misión desde una terminal SSH normal (no en segundo plano) |
| Las ruedas no paran con nada | **Interruptor de la HAT**. No sigáis con ese bloque y avisad |
