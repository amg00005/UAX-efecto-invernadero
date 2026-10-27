# Comandos y encargos disponibles

**Estado:** guía de referencia para D0–D1.
**Regla de seguridad:** no hay comandos de movimiento autorizados. La Robot HAT,
la batería, los servos y los motores permanecen desconectados hasta abrir D5 (banco, ruedas elevadas).

## 1. Encargos para Codex

Estos no se escriben en PowerShell: son mensajes para esta conversación con
Codex. Los agentes especializados ya están instalados. Usar como máximo tres en
paralelo y solo cuando el trabajo sea independiente.

| Encargo | Uso |
|---|---|
| `Usa robotica-architecture para revisar la misión y la arquitectura sin editar archivos.` | Misión, contratos, decisiones y diagramas. |
| `Usa robotica-hardware para revisar el inventario y las incertidumbres de alimentación, HAT, cámara y refrigeración. No ejecutes nada en el hardware.` | Inventario y compatibilidad física. |
| `Usa robotica-safety-review para revisar el plan de primer encendido y el paro físico. No autorices movimiento.` | Riesgos, corte físico y puertas de ensayo. |
| `Usa robotica-ops para preparar una lista de comprobación de SD, copias y registro de sesiones.` | Operación, imagen y recuperación. |
| `Usa plant-vision para definir captura inmóvil y calidad de las fotos.` | Fotografía repetible, sin motores. |
| `Usa greenhouse-rag para definir evidencias, citas y abstención por planta.` | RAG y fuentes, sin actuación. |
| `Usa greenhouse-app-data para revisar fichas, cronología y modelo lógico de datos.` | Datos y app, sin GPIO. |
| `Usa picarx-integration para proponer contratos de adaptador y pruebas de banco; no generes órdenes de motor.` | Integración del kit, solo diseño. |

## 2. Windows: preparar la microSD

Ejecutar en **PowerShell de Windows** únicamente antes de grabar la tarjeta. Este
comando solo lee el archivo y calcula su huella; no modifica la microSD:

```powershell
Get-FileHash -Algorithm SHA256 "C:\Users\TU_USUARIO\Downloads\2026-10-06-raspios-trixie-arm64.img.xz"
```

Comparar el resultado con el SHA-256 publicado para **esa misma versión** en la
página oficial de Raspberry Pi. Después se utiliza Rufus de forma gráfica para
grabar la imagen completa en la Kingston: no se copian el `.img.xz` ni el
ejecutable de Rufus como ficheros a la tarjeta.

Antes de aceptar el borrado en Rufus: confirmar que el destino es la microSD de
64 GB y hacer una copia externa si contiene datos.

## 3. Primer arranque de la Raspberry Pi

Solo tras grabar correctamente la tarjeta y comprobar fuente, ventilación y
ausencia de Robot HAT/motores. Crear el usuario propio durante el asistente
gráfico y habilitar SSH desde:

`Preferences → Control Centre → Interfaces → SSH → Enabled`

Desde Windows, con ambos equipos en la misma red local:

```powershell
ssh TU_USUARIO@TU_NOMBRE_DE_EQUIPO.local
```

La primera vez, comprobar la huella del servidor con el monitor de la Pi antes
de aceptar. Si el nombre terminado en `.local` no se resuelve, usar la dirección
IP mostrada por la Pi o por el router:

```powershell
ssh TU_USUARIO@DIRECCION_IP_DE_LA_PI
```

Los siguientes comandos son de **observación** una vez conectados por SSH; no
instalan paquetes ni controlan hardware:

```bash
hostnamectl
vcgencmd measure_temp
cat /sys/class/thermal/thermal_zone0/temp
```

La última lectura está en miligrados Celsius: dividir entre 1000 para verla en
°C. Registrar la temperatura junto con la carga realizada; no usarla como única
medida de seguridad de HAT, batería, reguladores o motores.

## 4. Comandos que aún no existen o no se autorizan

Los nombres siguientes son una arquitectura prevista, no scripts creados ni
órdenes ejecutables todavía:

```text
00_preflight.sh        01_camera_check.sh       02_capture_station.sh
03_run_data_service.sh 04_run_app.sh            05_run_rag.sh
06_run_robot.sh        07_backup.sh             08_restore_test.sh
stop_robot.sh
```

En particular, `06_run_robot.sh` y `stop_robot.sh` no existen aún. Cuando se
implementen, un script de parada será una ayuda operativa, pero nunca sustituirá
al corte físico de potencia de actuación.

No ejecutar todavía:

- Instaladores de SunFounder, paquetes Python, controladores o comandos con
  `sudo` no revisados.
- Ejemplos del fabricante que activen servos, PWM, GPIO o motores.
- Comandos de copia que sobrescriban la microSD o datos sin destino y respaldo
  confirmados.

## 5. Próximo comando permitido

Si la imagen aún no se ha grabado, el único comando recomendado es el cálculo de
SHA-256 de la sección 2. Si ya se grabó, el siguiente paso no es un comando:
revisar la etiqueta de la fuente, verificar la refrigeración y hacer el primer
arranque sin HAT antes de habilitar SSH.

## Referencias internas

- `PASO_01_MICROSD.md`: preparación de tarjeta con Rufus.
- `docs/Guia_Paso_01_Rufus_PiCarX.md`: procedimiento ampliado y registro.
- `docs/CONTEXTO_Y_PUERTAS.md`: puertas D0–D6.
- `docs/decisiones/ADR-D1-001-seguridad-termica-y-alimentacion.md`: criterios
  térmicos, eléctricos y de parada.
