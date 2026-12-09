# Sesión con el robot · H3 (26 nov y siguientes)

Guía paso a paso para hacer **con el robot** todo lo que pide el Hito 3. Está pensada para hacerla sin Lorenzo.

**Cómo marcar el avance:** al terminar cada paso, cambiad `[ ]` por `[x]` (en GitHub: abrir este archivo → lápiz ✏️ → guardar) o escribid en el grupo «hecho hasta el paso X.Y». Si algo falla, **no lo arregléis a mano en el código**: anotad el paso, copiad el error completo (o una foto de la pantalla) y seguid con el siguiente bloque que no dependa de él.

**Qué pide el profesor y qué bloque lo cubre:**

| Requisito H3 | Bloque |
| --- | --- |
| Misión corta con estados y **3 ensayos comparables** | 8 |
| IA local en la Pi, **2 inferencias reales** con latencia, **sin Internet** | 6 |
| Llamada real a la **API externa** con foto + distancia | 9 (solo si hay credenciales) |
| Web en el móvil: estado, hora, distancia, IA, API, INICIO/PARADA | 5 y 8 |
| **Fallo de API** y **pérdida de enlace** con el robot en estado seguro | 5 y 9 |
| Versión del sistema (pendiente del feedback de H2) | 2 |

---

## Normas de seguridad (leer antes de encender)

- [ ] Una persona tiene **siempre la mano junto al interruptor de la HAT** mientras el robot está encendido con motores. Es la única parada que no depende del software.
- [ ] Primero con las **ruedas elevadas** (robot apoyado sobre una caja, ruedas en el aire). Al suelo solo cuando se diga.
- [ ] **Nunca encima de una mesa**: el robot no detecta bordes.
- [ ] Zona despejada: sin personas delante, sin cables ni objetos frágiles.
- [ ] Sin personas ni caras en las fotos de la cámara.
- [ ] Si algo hace un ruido raro, huele o se calienta: interruptor de la HAT, apagar y avisar.
- [ ] **No subáis claves ni el token del panel** a GitHub ni al grupo.

## Qué grabar en todo momento

- **Un móvil grabando en vídeo** cada ensayo con movimiento, con el robot **y** la pantalla (portátil o móvil del panel) en el encuadre. Si podéis, grabad a **60 fps o cámara lenta**: con eso se miden los tiempos de parada contando fotogramas.
- Al empezar cada vídeo, decid en voz alta: **fecha, número de paso y quién supervisa**.
- **Capturas de pantalla:** las que se indican con 📸 en cada paso.
- Nombrad los vídeos así: `h3_<paso>_<descripcion>.mp4` (ejemplo: `h3_8_ensayo1.mp4`).

---

## 0. Antes de la sesión

- [ ] **0.1** Descargar en el **portátil** el modelo de IA desde la Release [modelo-v1](https://github.com/amg00005/UAX-efecto-invernadero/releases/tag/modelo-v1) del GitHub del robot (hay que tener sesión iniciada en GitHub): `model_int8.tflite`, `labels.txt` y `metadata.json`. Guardadlos en una misma carpeta.
- [ ] **0.2** Portátil con cargador; el móvil y el portátil en la **misma Wi-Fi** que usará el robot.
- [ ] **0.3** Material: cinta métrica, una **caja** que no se mueva (obstáculo), cinta aislante negra (línea) y un folio blanco o cinta de otro color (marca de la bahía), y **residuos limpios** para fotografiar: un papel o cartón, una botella de plástico, una lata, un trapo. Nada de vidrio roto ni comida.
- [ ] **0.4** Batería del robot cargada (según el procedimiento acordado en `docs/hardware.md` del repo de clase).

## 1. Conectarse a la Raspberry

- [ ] **1.1** Encender el robot con el interruptor de la HAT. Esperar ~1 minuto.
- [ ] **1.2** Desde el portátil (PowerShell en Windows o Terminal en Mac/Linux):

  ```sh
  ssh admin@raspberrypi.local
  ```

  Si no conecta: comprobad que el portátil está en la misma Wi-Fi y volved a probar pasado un minuto. Si sigue sin conectar, buscad la IP del robot en el router o con una app de escaneo de red y usad `ssh admin@<IP>`.
- [ ] **1.3** Ya dentro de la Pi, ir a la carpeta del código y actualizarlo:

  ```sh
  cd ~/UAX-efecto-invernadero
  git pull
  git log --oneline -1
  mkdir -p datos
  ```

  📸 Captura de la salida de `git log` (es el commit con el que se ha hecho todo).

  Si `git pull` pide `Enter passphrase for key ... id_ed25519_github_robot` y después falla con `Permission denied (publickey)`, la clave de GitHub de la Pi no sirve. Solución definitiva (Amaia, el repo es suyo): crear una clave nueva en la Pi con `ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_robot_nueva -C pi-robot`, añadir el contenido de `~/.ssh/id_ed25519_robot_nueva.pub` en GitHub → Settings → Deploy keys (sin permiso de escritura) y ejecutar `git config core.sshCommand "ssh -i ~/.ssh/id_ed25519_robot_nueva -o IdentitiesOnly=yes"`. Mientras tanto se puede actualizar con un *bundle* generado en un ordenador con acceso al repositorio (así se hizo el 24 nov; ver [`sesiones/2026-11-24/`](sesiones/2026-11-24/README.md)).
- [ ] **1.3a Solo la primera vez tras actualizar a partir del 27 nov:** reinstalar los servicios del supervisor para que se apliquen los arreglos del 24 nov (lee el grupo de `/etc/default/uax-robot` al rearmar y deja el botón USR con pull-up al arrancar). Después de reiniciar, conectaos de nuevo (1.2):

  ```sh
  sudo sh scripts/install_services.sh --confirmo --grupo admin
  sudo reboot
  ```

  Los pasos manuales de 4.5.3 (`env UAX_RUN_GROUP=admin`) y `sudo pinctrl set 25 ip pu` siguen funcionando igual; tras esto ya no hacen falta, pero no molestan.
- [ ] **1.3b Comprobar la hora** (la Pi no guarda la hora al apagarse y las evidencias llevan fecha):

  ```sh
  date
  ```

  Si no es la fecha y hora de hoy: `sudo timedatectl set-ntp true`, esperad 20 s y repetid `date`. Si sigue mal, ponedla a mano: `sudo date -s "AAAA-MM-DD HH:MM:SS"`.
- [ ] **1.4** Anotar la IP del robot (hace falta para el móvil):

  ```sh
  hostname -I
  ```
- [ ] **1.5** Abrid **una segunda terminal** en el portátil con otra conexión `ssh admin@raspberrypi.local` (en algunos pasos se usan dos a la vez).

## 2. Recoger datos del sistema (automático)

- [ ] **2.1** Ejecutar:

  ```sh
  sh scripts/recoger_evidencias.sh sistema
  ```

  Guarda en `evidencias/` la versión del sistema, Python, robot-hat, temperatura, red y estado de los servicios. No mueve nada. 📸 Captura del resumen final.
- [ ] **2.2** Copiar la ruta de la **puerta de enlace** (se usa en el bloque 6 para volver a tener Internet):

  ```sh
  ip route show default
  ```

  Anotad la línea completa (ejemplo: `default via 192.168.1.1 dev wlan0 ...`).

## 3. Preparar la IA local (una vez)

- [ ] **3.1** Instalar las librerías de la IA (necesita Internet; solo la primera vez, tarda unos minutos):

  ```sh
  python3 -m venv --system-site-packages ~/uax-venv
  ~/uax-venv/bin/pip install ai-edge-litert numpy Pillow
  ```
- [ ] **3.2** Copiar el modelo desde el **portátil** (en una terminal del portátil, NO dentro de la Pi, situada en la carpeta donde descargasteis los archivos del paso 0.1):

  ```sh
  scp model_int8.tflite admin@raspberrypi.local:UAX-efecto-invernadero/models/model.tflite
  scp labels.txt metadata.json admin@raspberrypi.local:UAX-efecto-invernadero/models/
  ```

  Ojo: `model_int8.tflite` se copia con el nombre **`model.tflite`**.
- [ ] **3.3** En la Pi, comprobar que está:

  ```sh
  ls -la models/
  cat models/labels.txt
  ```

  Debe haber `model.tflite` (unos 2,7 MB) y 8 clases, empezando por `sin_residuo`.

  Comprobar que el modelo no se ha corrompido al copiarlo:

  ```sh
  sha256sum models/model.tflite
  ```

  Debe salir `1540eb0eaacf03c9d12eafe3f336b4556c78487c80a26cdd37528454964369d9`. Si sale otra cosa, repetid la descarga y el `scp`.
- [ ] **3.4** Activar la IA para esta sesión (repetir en **cada** terminal nueva):

  ```sh
  export UAX_PYTHON=~/uax-venv/bin/python
  ```

## 4. Banco con ruedas elevadas: sensores, servo y paradas físicas

Robot **sobre una caja con las ruedas en el aire**. Mano en el interruptor de la HAT.

### 4.1 Sensores

- [ ] **4.1.1** Leer ultrasonido y grises (no mueve nada):

  ```sh
  sh scripts/read_sensors.sh --ultrasonido D2:D3 --gris-izquierdo A0 --gris-central A1 --gris-derecho A2 --cableado-verificado --muestras 10 --intervalo 0.5
  ```

  Poned la mano a ~20 cm del ultrasonido y después quitadla: la distancia debe cambiar. 📸 Captura.

### 4.2 Servo de dirección (necesario para el modo línea)

- [ ] **4.2.1** Ejecutar la comprobación guiada:

  ```sh
  sh scripts/check_steering.sh --canal P2 --ruedas-elevadas --interruptor-hat-accesible --persona NOMBRE
  ```

  El programa mueve el servo poco a poco y en cada paso pregunta **qué se ha movido** (dirección o cámara) y **hacia dónde** giran las ruedas. Contestad mirando las ruedas delanteras desde arriba, con el robot mirando hacia delante, y con **una sola letra**. 🎥 Grabad las ruedas delanteras durante toda la prueba.

  > Resultado del 24 nov: en este robot **P2 y P0 mueven la cámara** y la dirección está en **P1, invertida**. El comando validado fue `--canal P1 --invertir` → `--servo-direccion P1 --invertir-direccion --offset-direccion 0 --servo-verificado`. Repetid la comprobación con esos valores para confirmarlo.
- [ ] **4.2.2** Si al final dice que **la cámara se movió** en vez de la dirección, repetid con `--canal P1` y después con `--canal P0`, hasta encontrar el canal correcto.
- [ ] **4.2.3** Si las ruedas no quedan rectas en el centro, repetid añadiendo `--ajustar-centro` y usad `+`/`-` hasta que estén rectas; `g` guarda.
- [ ] **4.2.4** Al final imprime el **comando sugerido** (por ejemplo `--servo-direccion P2 --offset-direccion 3 --servo-verificado`). 📸 Captura y anotadlo en el grupo. Si dice **«NO usar --servo-verificado todavía»**, se sigue sin servo (solo modo recto, que es lo que pide H3).

### 4.3 Ensayos B1–B3: ¿se paran los motores sin Python?

> **AVISO (9 dic): B3 SUPRIMIDO.** El reset mantenido (B3) es la configuración del incidente del 30 nov, en el que una rueda volvió a girar sola. No se ejecuta: `bench_stop_tests.sh` lo rechaza desde el commit del robot posterior a `3877379`. El banco vigente está en [H3-correcciones §1](https://github.com/EuropeanValley/robotic-and-automation-proyecto-final-group-3/blob/main/docs/hitos/H3-correcciones.md#1-incidente-del-supervisor-h3-01-h3-06).

Sirven para saber si el supervisor puede parar el robot aunque el programa se cuelgue. Las ruedas giran como mucho 15 s, así que conviene usar **tres terminales** (todas con `ssh` y `cd ~/UAX-efecto-invernadero`) y este orden:

1. **Terminal 2:** `sudo sh scripts/bench_stop_tests.sh` y contestad hasta que pida el PID. Dejadlo esperando.
2. **Terminal 1:** lanzad `terminal_drive.sh` (4.3.1) y **parad en `[2/3] Enter para AVANZAR` sin pulsar Enter**.
3. **Terminal 3:** `pgrep -f robotica.terminal_drive_cli` y escribid ese número en la terminal 2.
4. Cuando la terminal 2 pregunte si los motores están girando: Enter en la terminal 1 y, enseguida, `SI` y Enter en la terminal 2.

El ultrasonido necesita **un objeto a tiro y a más de 25 cm** (una caja plana a unos 40–50 cm). Sin nada delante da `INVALID` y el avance se para solo. Para B2 y B3, el script vuelve a empezar por B1: dejad el PID vacío si ya está hecho.

- [ ] **4.3.1** En la **terminal 1**, mover los motores (ruedas en el aire):

  ```sh
  sh scripts/terminal_drive.sh --ultrasonido D2:D3 --umbral-obstaculo-cm 25 --recorrido-s 3 --cableado-verificado --zona-despejada-confirmada --interruptor-hat-accesible --avance-fisico-supervisado
  ```

  Pulsad Enter cuando lo pida: las ruedas empiezan a girar (máximo 15 s). El ultrasonido debe apuntar a espacio libre de más de 25 cm.
- [ ] **4.3.2** En la **terminal 2**, mientras giran:

  ```sh
  pgrep -f terminal_drive
  sudo sh scripts/bench_stop_tests.sh
  ```

  Seguid las instrucciones del script. Para B1 os pide el número (PID) que ha dado `pgrep`. Para B2 y B3, volved a poner las ruedas a girar en la terminal 1 cuando lo indique.
  - **B1:** mata el programa. ¿Siguen girando las ruedas? (Si siguen girando: **interruptor de la HAT**.)
  - **B2:** pulso de reset al microcontrolador. ¿Se paran?
  - ~~**B3:** reset mantenido e intentar mover.~~ **SUPRIMIDO** (ver aviso).

  🎥 Grabad las ruedas **y** la terminal 2 en cada ensayo. Repetid B1–B3 **5 veces**.
- [ ] **4.3.3** Apuntar cada resultado (SI = los motores se paran):

  ```sh
  sh scripts/mediciones.sh anotar --ensayo b2_reset_mcu --persona NOMBRE --valor SI --video h3_4_b2_1.mp4
  ```

  (cambiad `b2_reset_mcu` por `b1_python_muerto` o `b3_reset_mantenido` y `SI` por `NO` según el caso).
- [ ] **4.3.4** **Si B2 o B3 NO paran los motores:** el supervisor no vale. No instaléis el supervisor (paso 4.5) y **preguntad al profesor** en la sesión si se pueden hacer los ensayos en suelo solo con el interruptor de la HAT, el botón PARADA del móvil y la tecla espacio.

### 4.4 Botón USR de la HAT

- [ ] **4.4.1** Tras arrancar, GPIO25 queda sin configurar (`none`). Configuradlo como entrada con pull-up y leed sin pulsar el botón:

  ```sh
  sudo pinctrl set 25 ip pu
  pinctrl get 25
  ```

  Después **manteniendo pulsado** el botón USR, repetid el comando. Anotad qué sale al final de la línea en cada caso (`hi` o `lo`). 📸 Captura de las dos.
- [ ] **4.4.2** Apuntarlo (el valor es lo que sale **con el botón pulsado**):

  ```sh
  sh scripts/mediciones.sh anotar --ensayo polaridad_usr --persona NOMBRE --valor lo
  ```

### 4.5 Instalar el supervisor (solo si B2 y B3 han salido SI)

- [ ] **4.5.1**

  ```sh
  sh scripts/install_services.sh --simular
  sudo sh scripts/install_services.sh --confirmo --grupo admin
  sudo reboot
  ```
- [ ] **4.5.2** Volver a conectar (paso 1.2), `cd ~/UAX-efecto-invernadero`, `export UAX_PYTHON=~/uax-venv/bin/python` (al reiniciar se pierden las variables `export`; la clave del panel del paso 5.1 también hay que volver a crearla) y comprobar:

  ```sh
  systemctl is-active uax-mcu-hold.service uax-supervisor.service
  ```

  Deben salir los dos `active`. Después, configurad otra vez el botón USR (se pierde en cada arranque):

  ```sh
  sudo pinctrl set 25 ip pu
  ```
- [ ] **4.5.3** Rearmar (hay que hacerlo **cada vez** que se enciende el robot, tras una parada del supervisor y antes de cada misión):

  ```sh
  sudo env UAX_RUN_GROUP=admin /usr/local/lib/uax-robot/uax-supervisor.sh --rearmar --confirmado-por NOMBRE
  ```

  El `env UAX_RUN_GROUP=admin` es necesario: lanzado a mano, el rearme no lee `/etc/default/uax-robot`. Sin él avisa `UAX_RUN_GROUP ausente o inválido` y la misión no podrá moverse. Comprobad con `ls -ld /run/uax-robot/ctl`: el grupo debe ser `admin`.

## 5. Panel en el móvil y paradas (ruedas todavía elevadas)

- [ ] **5.1** Crear la clave del panel y anotarla (no compartirla fuera del grupo):

  ```sh
  export UAX_PANEL_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(18))')"
  echo "$UAX_PANEL_TOKEN"
  ```
- [ ] **5.2** Lanzar la misión en modo recto, corta, **con las ruedas elevadas**. INICIO solo arranca si el ultrasonido ve **más de 60 cm libres durante 2 s**, y sin nada a tiro da `INVALID`: poned una caja plana **a unos 75 cm**, a la altura del sensor. Comprobad antes que el botón USR está configurado (`pinctrl get 25` debe dar `ip pu | hi`; si no, `sudo pinctrl set 25 ip pu`) y que habéis rearmado (4.5.3):

  ```sh
  sh scripts/mission.sh --ultrasonido D2:D3 --modo esperar --duracion-s 8 --modelo-dir models --cableado-verificado --zona-despejada-confirmada --interruptor-hat-accesible --avance-fisico-supervisado --parada-boton-hat --nivel-activo-boton-hat lo 2>&1 | tee -i datos/mision_banco_1.log
  ```

  - Cambiad `lo` por lo que salió en 4.4 con el botón pulsado.
  - **Si no se instaló el supervisor** (4.3.4), añadid `--sin-supervisor-autorizado-por NOMBRE` solo si el profesor lo ha autorizado.
- [ ] **5.3** **Solo en el móvil** (cerrad el panel en el portátil), abrir `http://<IP-del-paso-1.4>:8080/?clave=<clave-del-5.1>`. 📸 Captura del panel **antes** de iniciar: debe verse estado, hora, distancia, IA local y API.
- [ ] **5.4** Con el panel **en primer plano** en el móvil (sin cambiar de app ni bloquear la pantalla) y **CONECTADO**, pulsar **INICIO** y confirmar. El panel envía un latido cada 250 ms y el robot rechaza el inicio (`START_REJECTED:…:LINK_NOT_ALIVE`) si el último tiene más de 1 s: los navegadores frenan las páginas en segundo plano. **Cada vez que relancéis la misión, recargad el panel.** El robot espera 2 s con la vía libre y las ruedas empiezan a girar. Cuando termina, se para, hace 3 fotos y muestra **OK** o **INCIDENCIA**. 📸 Captura del panel con la decisión. 🎥 Grabad móvil + ruedas.
- [ ] **5.5** Al terminar, salir con **Ctrl+C** en la terminal (el robot ya está parado). Pulsad Ctrl+C **una sola vez**. Se imprime un resumen JSON; queda guardado en `datos/mision_banco_1.log`.

**Medir las paradas** (cada una 5 veces; ruedas en el aire; antes de cada repetición, rearmar con 4.5.3 si hay supervisor y volver a lanzar 5.2 cambiando el número del log):

- [ ] **5.6 PARADA del móvil:** con las ruedas girando, pulsar **PARADA** en el panel. 🎥 A cámara lenta, con el dedo en el móvil y las ruedas a la vista.
- [ ] **5.7 Tecla espacio:** con las ruedas girando, pulsar **espacio** en la terminal de la misión.
- [ ] **5.8 Botón USR:** con las ruedas girando, pulsar el botón USR de la HAT.
- [ ] **5.9 Pérdida de enlace:** con las ruedas girando, poner el móvil en **modo avión**. El robot debe pararse en ≤2 s y el panel mostrar «ENLACE PERDIDO». 📸 Captura del panel al recuperar la conexión.
- [ ] **5.10** Apuntar cada tiempo en milisegundos (del vídeo: **fotogramas desde la pulsación hasta que las ruedas se paran ÷ fps × 1000**):

  ```sh
  sh scripts/mediciones.sh anotar --ensayo latencia_parada_movil --persona NOMBRE --valor 350 --video h3_5_6_1.mp4
  ```

  Ensayos: `latencia_parada_movil`, `latencia_tecla`, `latencia_boton_usr`, `perdida_enlace`. Las mediciones se guardan en `mediciones_<fecha>.csv` en la carpeta del repo: ejecutad siempre `mediciones.sh` desde `~/UAX-efecto-invernadero`.
- [ ] **5.11** Ver el resumen y hacer 📸:

  ```sh
  sh scripts/mediciones.sh resumen
  ```

## 6. IA local sin Internet (P04)

- [ ] **6.1** Cortar **solo** Internet (el SSH y el panel siguen funcionando):

  ```sh
  sudo ip route del default
  ping -c1 -W2 8.8.8.8
  ```

  El ping **debe fallar**. 📸 Captura.
- [ ] **6.2** **Caso 1 – suelo limpio:** robot parado, la cámara mirando un suelo sin nada:

  ```sh
  sh scripts/infer_image.sh --capturar --repeticiones 20 --calentamiento 3 --json | tee datos/p04_caso1_limpio.json
  ```

  Se espera **OK** (`sin_residuo`). 📸 Captura del resultado (decisión, confianza y latencia).
- [ ] **6.3** **Caso 2 – con residuo:** poned una lata o una botella a 20–40 cm delante de la cámara y repetid:

  ```sh
  sh scripts/infer_image.sh --capturar --repeticiones 20 --calentamiento 3 --json | tee datos/p04_caso2_residuo.json
  ```

  Se espera **INCIDENCIA**. 📸 Captura. Si el resultado es incorrecto, **no pasa nada**: se apunta tal cual (es un resultado real).
- [ ] **6.4** **Caso 3 – transición de estado (el que pide el profesor):** con Internet todavía cortado, repetid 5.2–5.4 con un residuo delante de la cámara cuando el robot se pare. El panel debe pasar a **INCIDENCIA** y la incidencia aparece en la lista. 🎥 + 📸 del panel.
- [ ] **6.5** Recuperar Internet:

  ```sh
  sudo ip route add default via <la IP que anotasteis en 2.2>
  ping -c1 -W2 8.8.8.8
  ```

  Si no funciona, `sudo reboot` (después hay que volver a conectarse y rearmar).

### 6.6 Fotos reales para la IA (tareas 5 y 11, Amaia)

Se hacen **dos tandas de fotos en carpetas distintas**:
- `validacion_real/` sirve para **medir** el modelo;
- `dataset/` sirve para **reentrenar** la v2 (tarea 11).

**No se mezclan:** si se mide el modelo con las mismas fotos con las que se reentrena, la v2 parecerá mejor de lo que es.

Normas para las dos tandas:
- Robot parado, cámara mirando el suelo y sin personas en el encuadre.
- Entre foto y foto, mover un poco el objeto: posición, giro o distancia de 20 a 40 cm.
- El `--grupo` es un nombre corto y **distinto para cada objeto**, en minúsculas y sin espacios.

- [ ] **6.6.1 Fotos para medir:** **2 objetos distintos por clase**, 10 fotos de cada uno. Con un solo objeto no se sabe si el modelo reconoce el material o solo esa botella.

  ```sh
  sh scripts/capture_dataset.sh --dataset validacion_real --clase sin_residuo --grupo suelo-aula-1 --n 10 --pausa 4
  sh scripts/capture_dataset.sh --dataset validacion_real --clase sin_residuo --grupo suelo-aula-2 --n 10 --pausa 4
  sh scripts/capture_dataset.sh --dataset validacion_real --clase plastico --grupo botella-a --n 10 --pausa 4
  sh scripts/capture_dataset.sh --dataset validacion_real --clase plastico --grupo bolsa-a --n 10 --pausa 4
  sh scripts/capture_dataset.sh --dataset validacion_real --clase metal --grupo lata-a --n 10 --pausa 4
  sh scripts/capture_dataset.sh --dataset validacion_real --clase metal --grupo lata-b --n 10 --pausa 4
  sh scripts/capture_dataset.sh --dataset validacion_real --clase carton_papel --grupo folio-a --n 10 --pausa 4
  sh scripts/capture_dataset.sh --dataset validacion_real --clase carton_papel --grupo carton-a --n 10 --pausa 4
  sh scripts/capture_dataset.sh --dataset validacion_real --clase textil --grupo trapo-a --n 10 --pausa 4
  sh scripts/capture_dataset.sh --dataset validacion_real --clase textil --grupo calcetin-a --n 10 --pausa 4
  ```

  Para `sin_residuo`, `suelo-aula-2` es **otra zona** del suelo o la misma con otra luz. Si solo hay un objeto de alguna clase, haced esa clase con uno y apuntadlo en el grupo.
- [ ] **6.6.2 Medir el modelo** con esas fotos:

  ```sh
  sh scripts/evaluate_real_photos.sh --fotos validacion_real --modelo models
  ```

  📸 Captura de la tabla. Lo más importante es la línea **Falsos OK**: residuos que el robot daría por limpios, y tiene que ser 0. También importa la tabla **Efecto del umbral**. Los resultados quedan en `datos/evaluacion_real/`. Si sale mal, **no pasa nada**: es un resultado real y es justo lo que mejora la tarea 11.
- [ ] **6.6.3 Fotos para reentrenar** (si sobra tiempo): **otros objetos distintos** a los de 6.6.1, en la carpeta normal `dataset/`, por ejemplo 20 fotos por objeto:

  ```sh
  sh scripts/capture_dataset.sh --clase sin_residuo --grupo suelo-pasillo-1 --n 20 --pausa 4
  sh scripts/capture_dataset.sh --clase plastico --grupo botella-c --n 20 --pausa 4
  sh scripts/capture_dataset.sh --clase metal --grupo lata-c --n 20 --pausa 4
  ```

  Nunca reutilicéis en `dataset/` un objeto que ya esté en `validacion_real/`.

## 7. Al suelo: preparar la zona

- [ ] **7.1** Zona despejada de al menos 2,5 m en línea recta. Caja fija como obstáculo al final y **una pared u otro objeto grande a menos de 2 m detrás de la caja**: sin nada a tiro, el ultrasonido da `INVALID` y el robot se queda esperando (por seguridad).
- [ ] **7.2** Marcar con cinta en el suelo la **posición de salida**: la parte delantera del robot a **100 cm** de la caja (medidos con cinta métrica). Siempre se sale de ahí.
- [ ] **7.3** Robot en el suelo, apagado el movimiento, mano en el interruptor de la HAT.

## 8. Los 3 ensayos comparables de la misión (lo más importante)

Los tres **iguales**: misma salida (100 cm), misma caja, mismo comando, misma persona supervisando. Lo único que cambia es el número de ensayo.

- [ ] **8.1** (Si hay supervisor) rearmar con 4.5.3.
- [ ] **8.2** Lanzar:

  ```sh
  sh scripts/mission.sh --ultrasonido D2:D3 --modo esperar --duracion-s 8 --modelo-dir models --cableado-verificado --zona-despejada-confirmada --interruptor-hat-accesible --avance-fisico-supervisado --parada-boton-hat --nivel-activo-boton-hat lo 2>&1 | tee -i datos/mision_suelo_ensayo1.log
  ```

- [ ] **8.3** 🎥 Empezar a grabar (robot, caja y móvil del panel a la vez). Decir en voz alta «ensayo 1».
- [ ] **8.4** **INICIO** en el móvil. El robot avanza, **se para al llegar a ~25 cm de la caja**, espera, y al acabar el tiempo se para, hace 3 fotos y muestra OK/INCIDENCIA.
  - **Prueba de reanudación** (en el ensayo 1): cuando esté parado frente a la caja, retirad la caja **de lado** y apartaos 60 cm: debe volver a avanzar a los 2 s **si el ultrasonido ve la pared del fondo a más de 60 cm** (si no ve nada, se queda esperando: apuntadlo así). Volved a poner la caja en su sitio para los ensayos 2 y 3.
- [ ] **8.5** Cuando pare frente a la caja, **medid con la cinta** la distancia del frontal del robot a la caja. 📸 Foto de la cinta métrica.
- [ ] **8.6** 📸 Captura del panel con la decisión final. Ctrl+C en la terminal para salir.
- [ ] **8.7** Apuntar el margen de frenado = distancia medida − 25 (ejemplo: medís 37 cm → valor 12; el objetivo es ≥10 cm de margen):

  ```sh
  sh scripts/mediciones.sh anotar --ensayo distancia_frenado --persona NOMBRE --valor 12 --video h3_8_ensayo1.mp4 --notas "salida 100 cm, decision OK"
  ```

  En el ensayo 1, apuntad también los segundos que tardó en volver a arrancar:

  ```sh
  sh scripts/mediciones.sh anotar --ensayo reanudacion --persona NOMBRE --valor 2.3 --video h3_8_ensayo1.mp4
  ```
- [ ] **8.8** Repetir 8.1–8.7 para el **ensayo 2** y el **ensayo 3** (cambiad `ensayo1` por `ensayo2`/`ensayo3` en el log y el vídeo).
- [ ] **8.9** Si alguno falla (no para, choca, no arranca, error), **también vale**: apuntadlo en `--notas` con lo que pasó. El profesor pide «resultados, tiempos y fallos».
- [ ] **8.10** Hacer 📸 del resumen y sacar la tabla para la documentación:

  ```sh
  sh scripts/mediciones.sh resumen
  sh scripts/mediciones.sh markdown
  ```

## 8b. Pruebas extra: oscuridad y rampa (después de los 3 ensayos)

Usad el mismo comando de 8.2 (con otro nombre de log). La prueba de **obstáculo** ya es la del ensayo 1 (8.4): retirad la caja **antes de 3 s** si usáis `--estacion-por-obstaculo 3`, o el robot la tomará por la bahía.

- [ ] **8b.1 Oscuridad.** Lanzad la misión y, **mientras espera INICIO**, apagad la luz o tapad la cámara con la mano.
  - En 20 s como mucho, el panel debe mostrar `POCA LUZ` en *Conexión robot*.
  - Pulsad INICIO. Al llegar a la bahía, la decisión debe ser `INCIDENCIA` con motivo `IMAGEN_OSCURA`. 📸 Captura del panel.
  - Anotad el resultado: `sh scripts/mediciones.sh anotar --ensayo oscuridad --persona NOMBRE --valor SI`.
  - Si con la luz encendida sale `IMAGEN_OSCURA`, añadid `--umbral-oscuridad 20` y anotadlo en `--notas`.
- [ ] **8b.2 Rampa, prueba de potencia en banco (ruedas elevadas).** El supervisor debe estar armado. Poned una caja a más de 30 cm delante del sensor:

  ```sh
  sh scripts/terminal_drive.sh --ultrasonido D2:D3 --umbral-obstaculo-cm 10 --avance-max-s 3 --recorrido-s 2 --potencia-rampa 0.40 --cableado-verificado --zona-despejada-confirmada --interruptor-hat-accesible --avance-fisico-supervisado
  ```

  Mirad si **las dos ruedas giran igual, sin ruidos ni tirones**, y si paran con Ctrl+C en el avance y solas al acabar el recorrido. Repetid con `0.45` y `0.50`. 🎥 Grabad las ruedas.
- [ ] **8b.3 Rampa, al pie (en el suelo).** Robot apuntando a la rampa, a 5 cm del pie. Nadie delante y mano en el interruptor de la HAT. Usad el mismo comando, empezando por `0.40`:
  - ¿sube?
  - ¿cuántos segundos tarda en subirla entera?

  Si no sube, probad `0.45` y luego `0.50`. Apuntad la menor potencia que sube y el tiempo:

  ```sh
  sh scripts/mediciones.sh anotar --ensayo rampa_potencia --persona NOMBRE --valor 45 --notas "0.40 patina"
  sh scripts/mediciones.sh anotar --ensayo rampa_subida --persona NOMBRE --valor 1.8
  ```
- [ ] **8b.4 Rampa en la misión.** Salida con el pie de la rampa a **más de 45 cm** del sensor (INICIO necesita leer más de 60 cm). Añadid al comando de 8.2:

  ```sh
  --rampa --rampa-potencia 0.45 --rampa-max-s 2.5 --rampa-probada-en-banco
  ```

  - **Potencia:** la de 8b.3.
  - **Tiempo** (`--rampa-max-s`): el de 8b.3 más 0,5 s, con un máximo de 5.

  El robot se para ante la rampa (como ante una caja) y el móvil muestra **«ES UNA RAMPA: SUBIR»**. Pulsadlo y confirmad: sube con esa potencia ese tiempo como mucho, y luego sigue al 30 %.
  - **Comprobad PARADA durante la subida.** 🎥 Grabad todo.
  - **Con caja en vez de rampa:** el botón también sale. No lo pulséis: el robot sigue parado.

## 9. API externa (Gemini gratuito de Google)

El profesor no ha dado credenciales: usamos la **API gratuita de Gemini** (Google AI Studio). Lorenzo pasa la clave **por privado**; no la escribáis en el grupo, en GitHub ni en ningún archivo del repo. Probado desde el portátil el 27 nov: `gemini-3.5-flash-lite` respondió en ~1,3 s con un informe válido. A veces Gemini devuelve `HTTP_503` (saturado): esperad un minuto y repetid.

- [ ] **9.1** Configurar (en la terminal de la Pi, **cada vez** que abráis una terminal nueva):

  ```sh
  export UAX_API_PROVIDER=openai
  export UAX_API_URL=https://generativelanguage.googleapis.com/v1beta/openai
  export UAX_API_MODEL=gemini-3.5-flash-lite
  export UAX_API_KEY=<la clave que os pase Lorenzo>
  sh scripts/external_report.sh --listar-modelos | grep flash-lite
  ```

  El último comando comprueba que la clave funciona desde la Pi: debe listar `gemini-3.5-flash-lite`. No defináis `UAX_API_REASONING_EFFORT` (con este modelo da `HTTP_400`).
- [ ] **9.2** Llamada real con una foto de la misión y la distancia medida en 8.5:

  ```sh
  ls capturas/mision/
  sh scripts/external_report.sh --foto capturas/mision/<una foto>.jpg --distancia-cm 31 --decision INCIDENCIA --confianza 0.84
  ```

  Debe salir `"state": "AVAILABLE"`, el informe (observación, riesgo, recomendación) y `latency_ms`. 📸 Captura.
- [ ] **9.3** **Fallo de la API (timeout forzado):**

  ```sh
  sh scripts/external_report.sh --foto capturas/mision/<una foto>.jpg --distancia-cm 31 --timeout-s 0.01
  ```

  Debe salir `"state": "UNAVAILABLE"` y `"reason": "TIMEOUT"`. 📸 Captura.
- [ ] **9.4** Misión completa con la API: repetid el paso 8.2 añadiendo `--api-externa`. Tras la parada, el panel pasa por `PENDING` y muestra el informe. 📸 Captura del panel con el informe. El robot sigue parado pase lo que pase con la API.

**Si la API falla siempre** (sin Internet, cuota agotada, `HTTP_4xx`): apuntad el motivo y la captura; también es una evidencia válida del caso «fallo de la API → robot seguro».

## 10. Seguir una línea (opcional: es de H4; solo si sobra tiempo y el servo salió bien en 4.2)

- [ ] **10.1** Pegar en el suelo una línea de cinta aislante negra de ~2 m (recta o con una curva suave) y, al final, una banda transversal de otro color (folio blanco) como **bahía**.
- [ ] **10.2** Calibrar (el programa os pide poner los sensores sobre el SUELO, la LÍNEA y la MARCA):

  ```sh
  sh scripts/calibrate_grayscale.sh --izquierdo A0 --central A1 --derecho A2 --con-marca --muestras 20 --cableado-verificado
  ```

  Si dice que no distingue bien las superficies, probad otra cinta u otro suelo. 📸 Captura.
- [ ] **10.3** Con las ruedas **elevadas**, tapad los sensores de grises con la mano: al lanzar 10.4 el robot no debe moverse más de 0,5 s y debe bloquearse.
- [ ] **10.4** En el suelo, sobre la línea:

  ```sh
  sh scripts/mission.sh --ultrasonido D2:D3 --modo linea <comando sugerido en 4.2.4> --duracion-s 20 --calibracion-grises calibracion_grises.json --modelo-dir models --cableado-verificado --zona-despejada-confirmada --interruptor-hat-accesible --avance-fisico-supervisado 2>&1 | tee -i datos/mision_linea_1.log
  ```

  🎥 Grabad todo. Si se sale de la línea, se debe parar solo; si no, interruptor de la HAT. Medid cuántos cm avanzó tras perder la línea:

  ```sh
  sh scripts/mediciones.sh anotar --ensayo linea_perdida --persona NOMBRE --valor 12 --unidad cm --video h3_10_1.mp4
  ```

## 11. Al terminar: recoger y enviar todo

- [ ] **11.1** Empaquetar todo lo generado en la sesión (mediciones, registros, fotos de misión, verificación del servo, calibración, datos del sistema):

  ```sh
  sh scripts/recoger_evidencias.sh empaquetar --nombre sesion-26nov
  ```

  Al final imprime el comando para traerlo al portátil.
- [ ] **11.2** En el **portátil**, ejecutar ese comando `scp ...` (algo como `scp admin@raspberrypi.local:/home/admin/UAX-efecto-invernadero/evidencias/sesion-26nov-....tar.gz .`).
- [ ] **11.3** Si hicisteis el 6.6, traed también las fotos y la evaluación. Son dos carpetas de fotos **distintas**; no las juntéis:

  ```sh
  scp -r admin@raspberrypi.local:UAX-efecto-invernadero/validacion_real .
  scp -r admin@raspberrypi.local:UAX-efecto-invernadero/datos/evaluacion_real .
  scp -r admin@raspberrypi.local:UAX-efecto-invernadero/dataset .
  ```
- [ ] **11.4** Subid el `.tar.gz`, las fotos y **todos los vídeos y capturas** a la carpeta compartida de Drive y avisad en el grupo. Lorenzo se encarga de pasarlo a la documentación (`docs/pruebas.md`, `docs/ia.md`, `docs/iot.md`, `docs/hitos/H3.md`) y al repo de clase.
- [ ] **11.5** Apagar el robot de forma ordenada:

  ```sh
  sudo poweroff
  ```

  Esperar a que se apague el LED verde de la Pi y después apagar el interruptor de la HAT.

---

## Si algo falla

| Problema | Qué hacer |
| --- | --- |
| `ssh` no conecta | Misma Wi-Fi; esperar 1 min; probar con la IP en vez de `raspberrypi.local` |
| La misión no arranca y sale un JSON con `"reason"` | Copiad el motivo al grupo. Los más comunes: `SUPERVISOR_NOT_READY` (rearmar, 4.5.3), `LOCAL_MODEL_NOT_LOADABLE` (repetir 3.2–3.4), falta un `--...` de confirmación |
| El panel no carga en el móvil | Misma Wi-Fi que el robot; IP y clave bien copiadas; la misión tiene que estar en marcha |
| El panel dice «ENLACE PERDIDO» y el robot se para | Es lo esperado si se cortó la conexión; volver a lanzar la misión |
| `INICIO` no hace nada | El robot espera 2 s con la vía libre: el panel debe mostrar una distancia de más de 60 cm (caja a unos 75 cm, no espacio vacío) |
| `START_REJECTED:…:LINK_NOT_ALIVE` | El panel no está enviando latidos: recargadlo, usadlo solo en el móvil y en primer plano, y esperad a CONECTADO |
| La misión dice `botón HAT desactivado` | `sudo pinctrl set 25 ip pu`, rearmar y volver a lanzar |
| El rearme avisa `UAX_RUN_GROUP ausente o inválido` | Rearmad con `sudo env UAX_RUN_GROUP=admin …` (4.5.3) |
| El ultrasonido da `INVALID: NON_POSITIVE_DISTANCE` | No tiene nada a tiro: poned una caja plana delante, a la altura del sensor |
| `git pull` pide contraseña de la clave y falla | Ver 1.3 |
| Las ruedas no paran con nada | **Interruptor de la HAT**. Apuntadlo y no sigáis con ese bloque |
| La IA da siempre lo mismo o falla | Apuntadlo tal cual con capturas: es un resultado real |
| `evaluate_real_photos.sh` avisa de «evidencia insuficiente» | Esa clase tiene un solo objeto. Si hay tiempo, haced otro objeto con un `--grupo` nuevo (6.6.1); si no, apuntadlo |
| Un comando dice `Permission denied` | Si el paso lleva `sudo`, comprobad que lo habéis escrito |
