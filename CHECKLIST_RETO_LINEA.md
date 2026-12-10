# Checklist del reto H4: modo línea (una página)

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
- [ ] **Preparación:** `sh scripts/preparar_sesion.sh --sin-red --persona NOMBRE`. Tiene que salir «Todo listo».
- [ ] **Supervisor encendido y rearmado:** `sudo env UAX_RUN_GROUP=admin /usr/local/lib/uax-robot/uax-supervisor.sh --rearmar --confirmado-por NOMBRE`.
- [ ] **Calibraciones** (§13.1): cámara (`check_camera_servo.sh --canal P0/P2`), dirección (`check_steering.sh`), grises con marca (`calibrate_grayscale.sh ... --con-marca`), sonda (`probar_linea.sh`).
- [ ] **Banco L1-L8** (§12) con las ruedas en el aire. Cualquier NO PASA = no se va a la pista.
- [ ] **3 previos** (§13.2). Medir 10 veces `distancia_parada`. Congelar los `<ajustes>`.
- [ ] **2 casos sin Internet** (§13.3) y un caso con la API caída forzada.

## Cada intento (1 y 2)
1. Robot en la salida y bloque a más de 60 cm. La pista tiene que estar despejada y nadie al alcance de las ruedas.
2. Empezar a grabar el vídeo y anotar la hora UTC.
3. En la Pi:
   `sh scripts/ensayo_mision.sh --intento N --linea --api --persona NOMBRE --intervenciones 0 -- --camara-suelo --pan-pin PX --tilt-pin PY --camara-verificada <ajustes>`
4. Escribir `s` para confirmar. Después pulsar INICIO en el móvil.
5. Retirar el bloque cuando el robot esté esperando. Tiene que reanudar solo tras unos 2 s con la vía libre.
6. Bahía: el robot hace la foto, la decisión local y el informe de la API con los motores parados.
7. Cerrar con normalidad o con Ctrl+C. Nunca con `kill`, porque entonces no se genera el informe.
8. Si alguien toca el robot, anotarlo en `--intervenciones` (vuelve a lanzar con el número correcto si hace falta repetir).

**Si algo va mal:** pulsar PARADA en el móvil. Si no para, interruptor de la HAT. El robot queda enclavado y hay que rearmar antes del siguiente intento.

## Al terminar
- [ ] `python3 tools/resumen_intervalos_panel.py --archivo datos/telemetria/mision_<id>_panel_intervalos.jsonl` (≤ 1 s: PASA)
- [ ] `python3 tools/linea_tiempo.py --log datos/ensayos/ensayo_intentoN_*.log --resumen datos/misiones/<id>/eventos.json --inicio-video HH:MM:SS --salida linea_N.md`
- [ ] `python3 tools/extraer_api.py --registro datos/informes_api.jsonl --n 2 --salida api.md`
- [ ] `python3 tools/comparar_ensayos.py --archivo datos/ensayos.csv --mediciones mediciones_AAAA-MM-DD.csv --ensayos intento1,intento2 --salida comparacion.md`
- [ ] `sh scripts/recoger_evidencias.sh sistema` y `PI_HOST=admin@<IP> sh scripts/recoger_evidencias.sh empaquetar`. Luego hacer el `scp` que imprime al PC.
- [ ] Pasar al repo de clase **solo lo medido**: `docs/hitos/H4.md`, `docs/pruebas.md` y `docs/ia.md`.

## Plan B
| Problema | Qué hacer |
|---|---|
| No llega a la bahía en 60 s (60 s es el máximo del código) | retirar el bloque antes, bajar `--via-libre-s` (p. ej. 1.0) o subir `--linea-velocidad` hasta 0,30, solo con lo probado en los previos |
| Pierde la línea en la curva | bajar `--linea-velocidad` (0,20) o subir `--linea-kp`, según lo probado en los previos |
| No hay Internet | La decisión local sigue funcionando. La API se reintenta 10 min mientras la misión siga viva (`red_internet.sh estado`) |
| El supervisor falla en §11 | Desinstalar (GUIA §11 «Revertir») y trabajar con `--sin-supervisor-autorizado-por NOMBRE` y la mano en el interruptor |
| El panel no carga en el móvil | El móvil tiene que estar en la misma red que la Pi. Usar la URL que imprime `ensayo_mision.sh` (no compartirla fuera del equipo) |
