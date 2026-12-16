# Guía rápida para el equipo: probar el panel, hacer cambios y subirlos

Para Amaia y Rodrigo. Repo del robot: `https://github.com/amg00005/UAX-efecto-invernadero` (privado).
El repo de clase (el que ve el profesor) es otro y **no se toca desde aquí**: lo actualiza quien lleva la entrega.

## 1. Acceso (una vez)

1. Tened cuenta de GitHub y pedid que os añadan como colaboradores del repo (Settings → Collaborators). Aceptad la invitación del correo.
2. Instalad **Git** y **Python 3.11 o más**. No hace falta instalar paquetes: el código usa solo la biblioteca estándar.
3. Clonad:
   ```
   git clone https://github.com/amg00005/UAX-efecto-invernadero.git
   cd UAX-efecto-invernadero
   ```

## 2. Ver el panel en vuestro portátil (sin robot)

Lanza la misión **simulada**: no mueve nada y sirve el panel real con un robot virtual.

Git Bash, Mac o Linux:
```
UAX_PANEL_TOKEN=pruebalocal1234567890 PYTHONPATH=src python -m robotica.mission_cli --simulado --modo linea --mision-continua --duracion-s 60 --panel-host 127.0.0.1 --panel-puerto 8765 --servo-verificado --rampa-probada-en-banco --rampa-potencia 0.60 --permitir-bateria-baja
```
PowerShell:
```
$env:UAX_PANEL_TOKEN="pruebalocal1234567890"; $env:PYTHONPATH="src"
python -m robotica.mission_cli --simulado --modo linea --mision-continua --duracion-s 60 --panel-host 127.0.0.1 --panel-puerto 8765 --servo-verificado --rampa-probada-en-banco --rampa-potencia 0.60 --permitir-bateria-baja
```
Abrid **http://127.0.0.1:8765/?clave=pruebalocal1234567890**. Ese token es inventado y solo vale en vuestro PC. Cerrad con Ctrl+C o con **FIN DE PRUEBA** en el panel.

Qué hace cada botón:
- **INICIO / CONTINUAR**: arranca la ronda o sigue tras una pausa. Las órdenes importantes piden **dos toques** («¿SEGURO? TOCA OTRA VEZ»).
- **PAUSA**: para sin enclavar.
- **PARADA**: parada de seguridad; luego se sigue con CONTINUAR.
- **REINICIAR**: ronda nueva.
- **FIN DE PRUEBA**: termina todo.
- **Modos** LINEA / RAMPA / RECTO / SORTEAR: si se cambia en marcha, el robot se pausa y pide CONTINUAR.
- **VELOCIDAD + / −**: cambia la velocidad en caliente.
- **EXAMINAR**: hace una foto con veredicto. Las fotos hechas sin wifi salen marcadas como SIN WIFI.

Si el panel se queda sin latidos (por ejemplo, porque la pestaña pasa a segundo plano), el robot se pausa por **ENLACE**. Es lo esperado: se sigue con CONTINUAR.

## 3. Dónde está cada cosa

| Qué | Archivo |
|---|---|
| Panel: HTML, CSS y JS | `src/robotica/web_panel_page.py`. Es una cadena de Python con JS **ES5**: sin `let`, `=>` ni `` ` ``; ojo con los escapes `\\u00f3` |
| Servidor del panel (API, mando, latidos) | `src/robotica/web_panel.py` |
| Bucle de misión, pausas, CONTINUAR, REINICIAR | `src/robotica/mission_runner.py`, `mission_link_resume.py`, `mission_commands.py` |
| Seguir la línea | `src/robotica/line_drive.py` |
| Modo SORTEAR (esquivar con el ultrasonido) | `src/robotica/avoid_drive.py` |
| Rampa | `src/robotica/ramp.py` |
| Opciones de la línea de comandos | `src/robotica/mission_cli.py` |
| Script que se lanza en el robot | `scripts/ensayo_mision.sh` |
| Tests | `tests/` (un `test_*.py` por tema) |
| Guion del reto | `docs/GUION_RETO_17DIC.md` |

## 4. Hacer un cambio

1. Antes de empezar, traed lo último: `git checkout main && git pull`.
2. Cread una rama con un nombre claro: `git checkout -b feat/lo-que-hago` (o `fix/...`).
3. Haced el cambio y **pasad los tests**:
   - un archivo: `PYTHONPATH="src;tests" python -m unittest test_mision_continua`. En Mac/Linux, `src:tests`.
   - todo (unos 6 min): `PYTHONPATH="src;tests" python -m unittest discover -s tests`.
   - si tocáis el panel, mirad también `test_web_panel*`, `test_casos_panel_scripts` y `test_mision_continua`, y probadlo con el paso 2.
   - si añadís una función, añadid su test.
4. Commit con mensaje claro: `git add <archivos>` y `git commit -m "fix: el botón X ahora hace Y"`. Tipos: `feat`, `fix`, `test`, `docs`.
5. Subid la rama: `git push -u origin feat/lo-que-hago`.
6. En GitHub abrid un **Pull Request hacia `main`** y avisad al grupo. Se mergea cuando los tests pasan y alguien lo ha mirado.

**Prohibido subir secretos.** Nunca subáis la clave de Gemini, `UAX_PANEL_TOKEN`, contraseñas, `.env` ni `datos/sesion.env`. `datos/` y `.env` están en `.gitignore`: no forcéis `git add -f`. Si subís un secreto sin querer, avisad: hay que cambiar la clave, no basta con borrarlo.

**17-dic, día del reto:** `main` se congela. Ningún cambio sin avisar antes al grupo. Lo que se pruebe en el robot debe ser exactamente lo que hay en `main`.

## 5. Probar en el robot

Con la Pi encendida y en la misma red:
```
ssh admin@<IP de la Pi>
tmux new -s reto          # si se corta el SSH: tmux attach -t reto
cd ~/UAX-efecto-invernadero
git pull                  # o: git checkout <vuestra-rama> && git pull, para probar una rama
systemctl is-active uax-h4   # debe decir inactive
sudo env UAX_RUN_GROUP=admin /usr/local/lib/uax-robot/uax-supervisor.sh --rearmar --confirmado-por VUESTRO_NOMBRE
VELOCIDAD_LINEA=0.5 sh scripts/ensayo_mision.sh --linea --previo 1 --persona VUESTRO_NOMBRE -- --sin-eco-es-libre --linea-kp 14 --offset-direccion -3 --linea-marcha-atras --linea-solo-negro 0.25 --linea-pasos 0.3
```
El script imprime la URL del panel, en el puerto 8080, para abrirla en el móvil. La API va incluida por defecto. Si sale el aviso de que la prueba de la API falló, la misión arranca igual con la decisión local.

Normas en el robot:
- Robot **en el suelo**, nunca con las ruedas en el aire.
- Una persona con la mano en el interruptor de la HAT mientras haya motores.
- El móvil del panel siempre en primer plano: si cambia de app, el robot se pausa.
- Al acabar, **FIN DE PRUEBA** en el panel. Si no responde, Ctrl+C **una vez** en la terminal.
- Si la curva se le escapa: `--linea-kp 18`, `VELOCIDAD_LINEA=0.4` o `--linea-pasos 0.2`. Rampa más fuerte: `RAMPA_POTENCIA=0.70`.
- Apuntad lo que midáis (qué, cuándo, resultado) en `SESION_ROBOT_H4.md`. Solo datos reales.

## 6. Si algo va mal

- **«Otra pestaña tiene el mando»**: cerrad las otras pestañas del panel. A los 2 s la que queda recupera el mando.
- **«INICIO RECHAZADO (...)»**: el motivo va entre paréntesis. `LINK_NOT_ALIVE` quiere decir que el panel no late (recargad la página). `SUPERVISOR_NOT_READY` quiere decir que hay que rearmar (comando del paso 5).
- **`git pull` da conflicto**: no forcéis nada (`--force`, `reset --hard`). Preguntad al grupo.
- **REARMAR no aparece en el panel tras pulsar el botón físico de la HAT** (o tras un error interno): es a propósito; esas paradas se rearman por terminal con el comando del paso 5.
- **Panel «ULTRASONIDO SIN ECO: cuenta como vía libre»**: aviso normal con `--sin-eco-es-libre`. Esa opción solo trata como libre el «sin eco» real; si el sensor falla o acaba de ver algo cerca (bloque), el robot sigue parado.
- **Tras cambiar `deploy/supervisor/`**: en la Pi hay que reinstalar el supervisor (`sudo sh scripts/install_services.sh --confirmo --grupo admin --habilitar` y `sudo systemctl restart uax-supervisor`).
