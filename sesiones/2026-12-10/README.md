# Sesión con el robot · 10 dic 2026 (preparación H4)

- **Código en la Pi:** al final de la sesión, `d20a73c`. Las pruebas se hicieron sobre `a50b2b2`.
- **Acceso:** SSH por clave desde el portátil a `admin@10.150.9.61`. Para actualizar la Pi se le pasa un `git bundle`, porque la Pi no hace `git pull` de GitHub sin la contraseña de su clave.
- **Hora de la Pi:** puesta a mano desde el portátil (19:08). En clase no hay NTP.
- No se ha movido ningún motor ni servo desde el portátil. Todo lo de abajo es simulación, cámara, modelo y pruebas automáticas.

## Hardware

| Pieza | Estado |
| --- | --- |
| Ultrasonido | El sensor viejo estaba dañado: Trig (GPIO27) se quedaba en alto. Sin sensor, el pin leía bajo, así que la placa estaba bien. Se cambió el sensor y el nuevo lee 6,89 cm. Cableado: Trig en D2, Echo en D3, alimentación a **3V3**, nunca 5V |
| Servos | **P0** = cámara a los lados, **P1** = dirección, **P2** = cámara arriba y abajo. Se intercambiaron los cables de las filas 1 y 2. En el mando, la cámara va invertida en los dos ejes (`--invertir-pan`, `--invertir-tilt`) |
| Altavoz | La salida por defecto (`/etc/asound.conf`) va al altavoz del Robot HAT (HifiBerry DAC). GPIO20 = alto |
| Modelo | Es el del H3 (SHA-256 `1540eb0e…`). Está en `models/v1` y `models/actual` apunta a él. Se instaló a mano porque `instalar_modelo.sh` lo rechaza: el SHA no cuadra con su `metadata.json` |

## Resultados

| Prueba | Resultado |
| --- | --- |
| `centrar_ruedas.sh --simulado` | `CENTERED`, código 0 |
| `centrar_ruedas.sh` sin confirmaciones | `CONFIG_ERROR CONFIRMACIONES_REQUERIDAS`, código 2. Es lo correcto |
| Misión simulada en línea con fallo de API forzado (timeout) | De `START_ACCEPTED` a `SAFE_STOPPED:MISSION_COMPLETE`, resultado `ROUTE_COMPLETED`. El informe HTML trae mapa SVG, 3 fotos, sello (SHA, árbol LIMPIO) y «API: ERROR (timeout) — decisión local conservada» |
| Modelo con una foto real de la cámara | `INCIDENCIA` «organico», confianza 0,762. Mediana de inferencia: 10,8 ms |
| Pruebas automáticas en la Pi | 3383 pruebas: 6 fallos y 7 omitidas. Ninguno viene del código; los fallos están detallados en la tabla siguiente |
| Pruebas automáticas en el portátil | Las de teleop, misión, panel, informe y música pasan. La suite completa pasó antes: 3216 OK y 208 omitidas |

Los 6 fallos de la Pi:

| Prueba | Causa |
| --- | --- |
| `test_camera_grabber` (picamera2) y `test_teleop_hardware` (robot_hat) | En la Pi sí están las librerías reales, y otra prueba ya las había importado |
| `test_motion_check` (presupuesto de CPU) | La Pi tarda 24 ms y el límite es 20 ms |
| `test_search_extras` (batería) | Lee la batería real (7,14 V) y espera que no haya placa |
| `test_sesion_sin_red` (gitignore) | La regla local `.git/info/exclude` de la Pi ignora `sesiones/2026-12-10/` |
| `test_e2e_mision` (parada durante el desplazamiento) | Falla con la Pi cargada. Sola pasa (3,9 s) |

## Cambios de código (todos subidos)

| Commit | Qué | Por qué |
| --- | --- | --- |
| `94a8a1f` | `preparar_sesion.sh` ofrece crear `/run/uax-robot/ctl`. `/registros/` pasa a estar ignorado en git | Faltaba la carpeta de control y los registros ensuciaban `git status` |
| `d9ee265` | El mando admite `--invertir-pan`, `--invertir-tilt` y `--velocidad-min 0.18` | La cámara iba al revés, y el robot solo avanzaba empujando el joystick al máximo (zona muerta de los motores) |
| `0de1a19` | `mando.sh` carga `datos/sesion.env` y usa `models/actual`. El deslizador de velocidad empieza al 100 % | En el mando, el modelo salía null y la API estaba apagada |
| `21ace2c` | Corregido el comando E5 en `SESION_CORRECCIONES_H3.md` | Faltaba el `--` antes de la autorización sin supervisor |
| `a50b2b2` | Música mientras el robot se mueve (`--musica` o `UAX_MUSICA`) | Lo pidió el equipo |
| `e8a9597` | Arreglos de la revisión ECC: la música va en un hilo aparte, se apaga si falla 3 veces y muere con la misión. Zona muerta de 0,05 en el joystick. El informe mantiene su protección de seguridad (CSP) al abrirse desde el panel, y su enlace dura 10 min | La revisión encontró que la música podía bloquear los motores y que un toque mínimo del joystick arrancaba el robot |
| `d20a73c` | El informe separa «Fallidas» de «Sin respuesta al cerrar» (`api_calls_pending`) | Las fotos que se quedaron sin respuesta de la API al cerrar se contaban como fallidas |

## Errores de operación (descartar)

- La fila E1 rep 1 de `sesiones/2026-12-10/banco/ensayos_banco.csv` en la Pi tiene PASA, pero se grabó sin misión en marcha. No vale.
- INICIO rechazado con `SUPERVISOR_NOT_READY: BOOT`: faltaba rearmar el supervisor tras el arranque.

## Música (dembow)

El mp3 no va en git (`musica/` está ignorada). Hay que ponerlo a mano:

```sh
# En la Pi:
sudo apt install -y mpg123
mkdir -p ~/UAX-efecto-invernadero/musica
# En el portátil (PowerShell), copiar la canción:
scp dembow.mp3 admin@10.150.9.61:~/UAX-efecto-invernadero/musica/tema.mp3
# En la Pi, probar el altavoz (Ctrl+C para parar):
mpg123 ~/UAX-efecto-invernadero/musica/tema.mp3
# Dejarla fija para el mando y las misiones:
echo 'UAX_MUSICA=musica/tema.mp3' >> ~/UAX-efecto-invernadero/datos/sesion.env
```

## Pendiente del H4 (con alguien junto al robot y la mano en el interruptor)

Antes de cada prueba hay que rearmar el supervisor.

1. Volver a comprobar los servos de la cámara: P0 debe girar a los lados y P2 arriba y abajo. Las comprobaciones guardadas son de antes del cambio de cables. Después, comprobar la dirección.
2. Calibrar los sensores de suelo sobre el circuito: `calibrate_grayscale.sh --con-marca`. Después, `probar_linea.sh`.
3. Pruebas en banco de L1 a L8: `ensayo_mision.sh --ensayo Lx --linea … -- --camara-suelo --pan-pin P0 --tilt-pin P2 --camara-verificada`.
4. previo1 a previo3 con `--linea-kp 22 --linea-kd 1.5 --linea-velocidad 0.25 --via-libre-s 2.0`.
5. Dejar el supervisor activado al arrancar (`install_services --habilitar`), pero solo cuando el banco haya pasado.
