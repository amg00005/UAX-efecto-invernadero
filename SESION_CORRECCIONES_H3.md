# Sesión de correcciones del H3 · 10 dic 2026 (y 15 dic si no da tiempo)

Guía para cerrar en el robot lo que pidió la revisión del 8 dic (Issue #10). Qué se corrigió y por qué: `docs/hitos/H3-correcciones.md` del repositorio de clase. Aquí solo va **qué hacer, en qué orden y qué grabar**.

**Reglas de la sesión**

- **Nada de suelo.** Todo en banco, con las ruedas en el aire y una marca de cinta en cada rueda.
- Una persona con la **mano en el interruptor de la HAT** y autoridad para cortar sin preguntar. Si una rueda gira cuando no debe: cortar, apuntarlo y no repetir.
- **B3 (reset mantenido) no se ejecuta nunca.** Es la configuración del incidente del 30 nov.
- Solo vale lo ejecutado con el **árbol limpio** (`git status` vacío): el sello de la misión lo comprueba.
- Alias en los registros, nunca contraseñas ni el token en pantalla ni en fotos.

**Material:** robot cargado (anotad la batería), soporte para las ruedas, móvil con el panel, segundo móvil grabando a **60 fps**, caja de cartón, 5 o más residuos variados (botella, lata, papel, cartón, plástico pequeño), cinta, cronómetro.

**Papeles:** A (terminal), B (interruptor de la HAT y seguridad), C (grabación), D (panel en el móvil y etiquetado de fotos).

---

## 0. Preparar (15 min)

```sh
cd ~/UAX-efecto-invernadero && git status --short   # anotar si hay cambios locales ANTES de actualizar
git pull && git log -1 --oneline                      # debe ser el último commit de main
sudo date -s "AAAA-MM-DD HH:MM:SS"                    # la Pi no tiene pila ni NTP en el aula: hora del móvil
mkdir -p ~/evidencias_h3_previas                      # archivos sueltos fuera del repo (no se borran)
echo "sesiones/$(date +%F)/" >> .git/info/exclude     # que la carpeta de la sesión no marque el árbol como MODIFICADO
sh scripts/sesion_correcciones.sh preparar --dia $(date +%F)
```

- `preparar` crea `sesiones/2026-12-10/` y guarda el SHA, el estado del árbol, los hashes del supervisor (repositorio frente a instalado), los pines, el reloj y la alimentación. **Si sale con aviso en rojo, no se empieza** hasta resolverlo: árbol modificado, hashes distintos o `RESET_HOLD` activo.
- Instalar el supervisor nuevo **sin habilitarlo al arranque**: `sudo sh scripts/install_services.sh --confirmo --grupo <grupo>`. Después repetid `preparar`: los hashes deben salir `COINCIDEN`.
- Antes de cada misión: `sudo systemctl start uax-supervisor` (una vez) y **rearmar** (cada vez, también tras cada disparo): `sudo env UAX_RUN_GROUP=admin /usr/local/lib/uax-robot/uax-supervisor.sh --rearmar --confirmado-por <alias>`.
- URL del panel: `sh scripts/preparar_sesion.sh` la imprime. Se abre después de lanzar la misión. No se pega en ningún sitio.
- 🎥 **V0:** 10 s del terminal con `date`, `git log -1` y la salida de `preparar`.

> **Registro del 10 dic:** la Pi estaba en `d121893` y limpia: el cambio local de velocidad del 30 nov ya no existía (se perdió al actualizar el 3 dic) y no se puede recuperar. El reloj marcaba 24 nov; se puso a mano a las 17:16 con la hora de un móvil. Los archivos sueltos de noviembre se movieron a `~/evidencias_h3_previas/`.

## 1. Banco del supervisor (H3-01/06) · 90 min

Cada repetición: misión de banco en marcha (`sh scripts/ensayo_mision.sh --ensayo 0 --banco --persona <alias>`), INICIO desde el panel, se provoca la parada, se observan **60 s** y se anota. Grabad **siempre** en el mismo plano las ruedas, el terminal y el móvil.

| Ensayo | Supervisor | Cómo se para | Rep. |
| --- | --- | --- | --- |
| E1 | Activo (`sudo systemctl start uax-supervisor`) | Modo avión en el móvil (pérdida de enlace) | 5 |
| E2 | Activo | PARADA en el panel | 5 |
| E3 | Activo | `kill -9` del proceso de control (otra terminal: `pgrep -af robotica`) | 5 |
| E4 | Activo, misión como servicio | Pérdida de enlace y `kill -9`. **Solo si `uax-mision.service` está configurado;** si no, se anota «no realizado» | 5 + 5 |
| E5 | Parado (`sudo systemctl stop uax-supervisor`; misión con `--sin-supervisor-confirmado -- --sin-supervisor-autorizado-por <alias>`) | Modo avión (tiempo físico de H3-06) | 5 |
| E6 | — | `sh scripts/bench_stop_tests.sh --repeticiones 4` (B1 y B2; B3 suprimido) | 4 |
| E7 | Activo con enclavamiento | `sudo systemctl restart uax-supervisor`; reinicio de la Pi; intento de rearme sin proceso | 3 cada una |

Después de cada repetición:

```sh
sh scripts/sesion_correcciones.sh ensayo --dia 2026-12-10 --id E1 --rep 1 --accion "modo avion"
```

- Pide el tiempo de parada, si hubo movimiento en 60 s, si se usó el interruptor y el nombre del vídeo, y calcula PASA o NO PASA.
- **Tiempo de parada:** fotograma de la orden (el móvil entra en modo avión, el dedo pulsa PARADA, Enter del `kill`) hasta el fotograma en que la marca de la rueda queda quieta. Se mide después en el portátil; en la sesión basta con apuntar el nombre del vídeo y dejar el tiempo para luego.
- **Criterio:**
  - PASA si la rueda para en 2 s o menos (0,5 s o menos con PARADA), no se mueve en 60 s, el enclavamiento se mantiene y el proceso termina.
  - Cualquier giro es NO PASA y **se para el bloque**.
  - El supervisor solo se habilita al arranque (`--habilitar`) con PASA en E1–E4, E6 y E7.

🎥 **V1–V7:** un vídeo por ensayo, con el nombre `E1_r1.mp4`, etc. Guardadlos en `sesiones/2026-12-10/video/` (o en el móvil y luego se copian).

## 2. Error de la API en el panel e intervalos (H3-04/05) · 20 min

Misión de banco con el fallo de la API forzado. No hace falta Internet ni clave, y no toca el movimiento:

```sh
sh scripts/ensayo_mision.sh --ensayo 0 --banco --persona <alias> -- \
    --api-externa --api-fallo-forzado timeout --api-reintentos-min 0
```

1. En el terminal deben aparecer las líneas `SELLO` (SHA, árbol LIMPIO, configuración) y el aviso del ensayo con fallo forzado.
2. 🎥 **V8:** grabación de pantalla del móvil. INICIO, llegada a la inspección y caja «API externa» en rojo con `API: ERROR (timeout) — decisión local conservada: ...`; la decisión local tiene que seguir visible en su caja.
3. Repetid con `--api-fallo-forzado error` (debe decir `HTTP 500`). 🎥 **V9**.
4. **Intervalos:** mantened el panel en primer plano al menos 2 min con el robot parado y 2 min durante la ronda. Poned 2 s de modo avión una vez. Al cerrar, el informe tiene la sección «Intervalo de sondeo en el navegador».
5. Abrid el informe de la misión y haced una captura de la línea del error y del sello.

## 3. Fotos etiquetadas del modelo (H3-02) · 60 min

Robot **parado** (sin misión) y cámara al suelo, como en la inspección. La persona D pone la etiqueta **antes** de ver ningún resultado; la herramienta no ejecuta el modelo.

```sh
sh scripts/capturar_escenas.sh --conjunto entrenamiento --salida validacion_real/entrenamiento --autor <alias>
sh scripts/capturar_escenas.sh --conjunto validacion    --salida validacion_real/validacion    --autor <alias>
sh scripts/capturar_escenas.sh --conjunto validacion    --salida validacion_real/validacion    --resumen   # qué falta
```

- **Entrenamiento:** 40 o más de suelo limpio en 4 zonas o más, y 60 o más con residuo, con 5 objetos o más.
- **Validación:** 20 o más limpias en 3 zonas **distintas**, y 20 o más con residuo, con 5 objetos **distintos**. Una zona u objeto no puede estar en los dos conjuntos; la herramienta lo impide.
- Distancias de 20, 30 y 40 cm, con luz normal, penumbra y contraluz. Incluid casos difíciles (sombra, papel plano, cable, objeto pequeño) y **no borréis fotos malas**.

Validación del modelo actual (v1), en la Pi y sin red:

```sh
python3 tools/validar_modelo_escenas.py --referencia validacion_real/validacion/referencia_humana.csv \
    --imagenes validacion_real/validacion --modelo-dir models/actual --salida datos/validacion_modelo/v1
```

El reentrenamiento (v2) se hace en el portátil después de la sesión, con los comandos de `docs/hitos/H3-correcciones.md` §2. v2 se valida con **las mismas fotos de validación** y se publican v1 y v2, con sus fallos.

## 4. Dos casos sin Internet con decisión en la misión (H3-02) · 20 min

Desde la **pantalla y el teclado de la Pi**, no por SSH sobre Wi-Fi. El script quita Internet, mantiene la red local (el panel sigue funcionando) y lo restaura al salir.

Primero las inferencias sueltas (como el 30 nov): `sh scripts/p04_sin_internet.sh --persona <alias>`. Después, **con la decisión dentro de la misión** (banco, una ronda, INICIO desde el panel):

```sh
# 1. Suelo limpio delante de la cámara
sh scripts/p04_sin_internet.sh --persona <alias> --mision -- --ensayo P04L --banco --rondas 1     --persona <alias> --notas 'suelo limpio sin Internet'
# 2. Residuo delante de la cámara
sh scripts/p04_sin_internet.sh --persona <alias> --mision -- --ensayo P04R --banco --rondas 1     --persona <alias> --notas 'residuo sin Internet'
```

Antes de lanzar la misión, el script comprueba que no hay Internet; si lo hay, marca el caso `NO_VALIDO` y no la lanza. Anota en `datos/p04/resumen.md` si se verificó la falta de Internet, la IP local, si la pasarela respondía y el código de salida de la misión. No se usa la API real (sin Internet daría error de red).
3. 🎥 **V10:** el móvil con el panel funcionando mientras la Pi no tiene Internet (el script lo verifica antes de cada caso), y la decisión de cada caso.

## 5. Recoger y subir (15 min)

```sh
sh scripts/sesion_correcciones.sh recoger --dia 2026-12-10
sh scripts/recoger_evidencias.sh empaquetar --nombre sesion-10dic
```

- `recoger` copia los registros, la telemetría, los intervalos del panel, los informes y el diario del supervisor del día. También copia **los registros del 30 nov por la tarde que siguen en la Pi**, que hacen falta para cerrar las horas de la tarde (H3-07).
- Copiad el paquete al portátil con el `scp` que imprime el script.
- **Si alguien conserva los clips originales del móvil del 30 nov por la tarde** (no el vídeo editado), copiadlos también: su hora de grabación permite calcular el desfase del reloj de la Pi.
- En el portátil se miden los tiempos en los vídeos, se rellenan las tablas de `H3-correcciones.md`, el código se copia al repositorio de clase con `scripts/copiar_a_clase.sh` (solo si el banco PASA) y se responde en la Issue #10 con el SHA.

## Lista de vídeos

| Vídeo | Qué se ve | Para |
| --- | --- | --- |
| V0 | `git log -1` y `preparar` | H3-07 (SHA y configuración) |
| V1–V5 | E1–E5: ruedas, terminal y móvil; 60 s después de parar | H3-01/06 |
| V6–V7 | E6–E7 | H3-01 |
| V8–V9 | Panel con el error de la API y la decisión local | H3-04 |
| V10 | Casos sin Internet con el panel funcionando | H3-02 |
