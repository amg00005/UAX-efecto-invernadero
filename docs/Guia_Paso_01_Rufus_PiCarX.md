# Paso 01 — Preparar la microSD del PiCar-X con Rufus

**Proyecto:** coche robótico SunFounder PiCar-X, Raspberry Pi 5 de 16 GB, Python sin ROS, visión artificial y RAG.  
**Versión de esta guía:** 22 de octubre de 2026.  
**Nota 27-10-2026:** la elección del sistema ya está decidida en [ADR 0001](decisiones/0001-sistema-operativo-y-grabacion.md) (Rufus + Raspberry Pi OS 64-bit con escritorio). Las alternativas que esta guía discute son históricas. La instalación sigue sin verificar.\
**Estado:** procedimiento preparado; no consta que la tarjeta física se haya grabado ni que la Raspberry Pi se haya encendido.  
**Decisión del equipo:** utilizar **Rufus en Windows** por recomendación del profesor.

> **Objetivo de este paso:** terminar con la Kingston microSD de 64 GB grabada con una imagen correcta para Raspberry Pi 5 y con el archivo descargado comprobado. Este paso no incluye instalar bibliotecas, conectar la Robot HAT, alimentar el coche ni mover motores.

## 0. Aclaración imprescindible: tres nombres diferentes

| Nombre | Qué es | ¿Lo necesitamos ahora? |
|---|---|---|
| **Rufus** | Programa de Windows que escribe una imagen de disco en la microSD. | **Sí**, por la decisión del equipo. |
| **Raspberry Pi OS (64-bit)** | Sistema operativo ARM para la Raspberry Pi 5. La edición normal ya **incluye escritorio**. Se distribuye como imagen `.img.xz`. | **Propuesta de imagen** para este primer arranque, acorde con la guía recibida y la documentación de SunFounder. |
| **Raspberry Pi Desktop para PC y Mac** | Sistema preparado para ordenadores PC/Mac, ofrecido aparte en la web de Raspberry Pi. | **No** es la imagen que debemos grabar para la Pi 5. |

Tampoco hay que buscar una ISO de Windows/Linux para instalar en un PC. La Raspberry Pi se inicia directamente desde una **imagen completa de disco** grabada en la tarjeta. La página oficial distingue expresamente Raspberry Pi OS de 64 bits, compatible con Pi 5, y Raspberry Pi Desktop para PC/Mac: <https://www.raspberrypi.com/software/operating-systems/>.

### Decisión pendiente sobre Ubuntu

Al comienzo del proyecto se planteó **Ubuntu**. Rufus es solamente el programa que graba la tarjeta y no decide qué sistema operativo llevará el robot. La guía proporcionada por el equipo y la instalación actual de SunFounder PiCar-X trabajan con Raspberry Pi OS; por eso la opción propuesta aquí es **Raspberry Pi OS (64-bit), edición normal con escritorio**. Si Ubuntu constituye un requisito obligatorio de la asignatura, **detenerse antes del paso de escritura** y escoger la imagen oficial ARM para Raspberry Pi 5 desde <https://ubuntu.com/download/raspberry-pi/>. En ese caso cambiarán las instrucciones de primer arranque y habrá que comprobar la compatibilidad de Robot HAT, cámara, audio y bibliotecas de SunFounder.

Registrar la decisión así, antes de grabar:

- SO elegido: `Raspberry Pi OS 64-bit / Ubuntu ARM 64-bit / pendiente`.
- Motivo: `________________`.
- Versión y fecha de la imagen: `________________`.
- Persona que validó la elección: `________________`.

## 1. Material necesario y comprobaciones previas

- Ordenador **Windows** con conexión a Internet y permisos para ejecutar Rufus.
- Lector de tarjetas microSD, integrado o USB.
- **Kingston Canvas Select Plus microSD de 64 GB** mostrada en las fotos.
- Espacio libre suficiente en el PC para la descarga y, si fuera necesario, para descomprimir la imagen.
- Otro medio para respaldar los datos **si la tarjeta ya se ha usado**. Grabarla borrará su contenido.

Antes de abrir Rufus, retirar del PC otros pendrives y discos extraíbles que no se necesiten. Esto reduce la posibilidad de escoger un destino incorrecto. La Raspberry Pi puede permanecer en su caja: la microSD se prepara enteramente en el ordenador.

**No asumimos** que el cargador USB-C fotografiado tenga la salida adecuada para la Pi 5, porque en la foto no se distingue la etiqueta. Tampoco está confirmada la revisión física de la Robot HAT. Esos datos importan antes del **primer encendido**, pero no impiden preparar la tarjeta.

## 2. Descargas oficiales

### 2.1. Rufus

1. Abrir <https://rufus.ie/es/>.
2. Descargar la edición para la arquitectura de Windows del ordenador; normalmente será la versión estándar **Windows x64**. La versión portátil también sirve.
3. Guardar el ejecutable en una carpeta reconocible. La página oficial indica que Rufus puede utilizarse sin un instalador tradicional.
4. El repositorio del proyecto, útil para verificar que la herramienta procede de su desarrollador, es <https://github.com/pbatard/rufus>.

No descargar Rufus de páginas de descargas de terceros.

### 2.2. Imagen de Raspberry Pi OS para **Raspberry Pi 5**

1. Abrir <https://www.raspberrypi.com/software/operating-systems/>.
2. Buscar **Raspberry Pi OS (64-bit)**.
3. Dentro de ese grupo, escoger la primera edición **Raspberry Pi OS**, descrita como Debian Trixie *with the Raspberry Pi Desktop*. No elegir **Full**, **Lite**, **32-bit** ni el grupo independiente **Raspberry Pi Desktop** para PC y Mac.
4. Pulsar **Download** en esa edición y conservar el archivo descargado tal cual.

En la consulta del **22-10-2026**, la web oficial mostraba:

| Dato | Valor comprobado en la web oficial |
|---|---|
| Edición | Raspberry Pi OS normal con escritorio, 64 bits |
| Base | Debian 13 Trixie |
| Fecha de la imagen | 6 de octubre de 2026 |
| Archivo enlazado | `2026-10-06-raspios-trixie-arm64.img.xz` |
| SHA-256 publicado | `976766570bee2aaf3047dd78649cfe82abb8fe9687b7f15030cd533ba4e9f7a9` |

**Si la web ofrece una versión nueva, no comparar con el hash anterior**: tomar el SHA-256 que figure junto al enlace de la nueva versión. No usar una ISO de Raspberry Pi Desktop para PC/Mac solo porque su nombre contenga «Desktop».

## 3. Comprobar la integridad de la imagen descargada

Este control detecta una descarga incompleta o distinta del archivo publicado. En el PC Windows:

1. Abrir **PowerShell**.
2. Sustituir la ruta de ejemplo por la ruta **real** donde esté el `.img.xz` descargado:

```powershell
Get-FileHash -Algorithm SHA256 "C:\Users\TU_USUARIO\Downloads\2026-10-06-raspios-trixie-arm64.img.xz"
```

3. Comparar el campo `Hash` con el SHA-256 que aparece **junto a esa misma versión** en la página oficial. La comparación no distingue entre letras mayúsculas y minúsculas.
4. Si difiere, **no grabar**: comprobar que se escogió la edición adecuada y volver a descargar.

Microsoft documenta `Get-FileHash` en <https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/get-filehash?view=powershell-5.1>. Guardar en el acta el hash obtenido y la versión del archivo; no es un dato secreto.

> **Nota:** se comprueba el `.img.xz` **antes de descomprimirlo**. Si se calcula el hash del `.img` descomprimido, el resultado será diferente aunque el contenido sea correcto.

## 4. Grabar la tarjeta con Rufus

1. Introducir la microSD en su lector y conectar el lector al PC.
2. Abrir Rufus. Si Windows pide autorización para que la aplicación acceda al dispositivo, verificar que el ejecutable procede de la descarga oficial.
3. En **Dispositivo**, seleccionar la microSD Kingston. Debe aparecer una capacidad cercana a **64 GB**; Windows puede mostrar alrededor de **59,5 GiB** por la diferencia de unidades. Si hay dudas sobre cuál es, **no pulsar Empezar**: retirar temporalmente otros discos externos y comprobar de nuevo.
4. En **Selección de arranque**, usar **Seleccionar** para escoger el archivo oficial `.img.xz` descargado. Rufus admite imágenes de disco comprimidas en formatos como XZ. Si la edición instalada no muestra el archivo o no lo acepta, descomprimirlo en el PC con una herramienta compatible con XZ y seleccionar el `.img` resultante. **No** arrastrar su contenido a la tarjeta ni formatearla manualmente primero.
5. Revisar de nuevo **Dispositivo** y **Selección de arranque**. Si Rufus ofrece elegir entre **modo ISO** y **modo DD/imagen de disco**, usar el de **imagen de disco/DD**, que copia la estructura completa de la imagen. Para un `.img` puede que Rufus no muestre esta pregunta; en ese caso dejar que grabe la imagen completa.
6. Pulsar **Empezar**. Leer el aviso y aceptar el borrado solo si el destino sigue siendo la **microSD correcta**. Se perderán todos sus datos anteriores.
7. Esperar a que el programa indique que ha terminado. No quitar el lector ni suspender el ordenador durante la escritura.
8. Cerrar Rufus y expulsar el dispositivo desde Windows antes de retirar la microSD.

**Después de grabar:** Windows puede avisar de que no reconoce alguna partición Linux y ofrecer formatearla. **Cancelar** ese aviso: es normal que Windows no abra el sistema de archivos Linux de la imagen.

Rufus confirma el fin del proceso de escritura, pero este procedimiento **no sustituye una comprobación de arranque real**. La comprobación previa de SHA-256 valida la descarga; el primer arranque validará que la tarjeta y la Pi pueden utilizarla.

## 5. Resultado esperado de este paso

Marcar cada casilla al terminar:

- [ ] Se ha elegido y registrado el sistema operativo definitivo para esta tarjeta.
- [ ] La imagen procede de la página oficial de Raspberry Pi o, si se optó por Ubuntu, de Canonical.
- [ ] El SHA-256 calculado coincide con el publicado para **esa versión exacta**.
- [ ] Rufus identificó correctamente la microSD de 64 GB.
- [ ] Rufus terminó sin error y se expulsó la tarjeta con seguridad.
- [ ] Se anotó lo realizado sin incluir contraseñas.
- [ ] La Raspberry Pi sigue apagada; no se ha conectado la HAT ni ningún motor.

**Criterio de cierre del paso 01:** imagen descargada, comprobada y grabada. Un primer encendido fallido o exitoso se documentará en el **paso 02**, no se dará por supuesto aquí.

## 6. Qué cambia al usar Rufus: plan del primer arranque

Rufus escribe la imagen, pero en este flujo **no preconfigura** el usuario, la red Wi-Fi ni SSH como hace Raspberry Pi Imager. Para la edición de Raspberry Pi OS con escritorio se necesita, en el primer arranque:

- Monitor con entrada HDMI y **cable micro-HDMI** para la Raspberry Pi 5.
- Teclado y ratón.
- Fuente USB-C cuya etiqueta confirme una salida apropiada para Pi 5; la referencia recomendada por Raspberry Pi es **5 V / 5 A**, fuente oficial de **27 W**. Una fuente que solo anuncie 5 V / 3 A limita el presupuesto para periféricos. Revisar físicamente la etiqueta antes de enchufarla: <https://www.raspberrypi.com/documentation/computers/raspberry-pi.html>.
- Refrigeración adecuada y espacio libre alrededor de la placa. **No** instalar todavía la Robot HAT sobre la Pi durante la primera prueba de sistema.

Al arrancar por primera vez, seguir el asistente gráfico y crear una cuenta con contraseña propia, configurar región `Spain / Europe/Madrid`, teclado español, red y nombre de equipo. No asumir que existen el usuario `pi` o la contraseña `raspberry`: las imágenes actuales piden crear una cuenta.

Para activar SSH una vez en el escritorio: abrir **Preferences → Control Centre → Interfaces** y habilitar **SSH**. Raspberry Pi OS lo desactiva por defecto. Usar SSH dentro de la red local, con credenciales propias; nunca publicar la contraseña ni la clave privada en el repositorio o en las actas. Documentación oficial: <https://www.raspberrypi.com/documentation/computers/remote-access.html>.

Desde PowerShell, cuando el ordenador y la Pi estén en la **misma red**, la sintaxis será:

```powershell
ssh NOMBRE_DE_USUARIO@NOMBRE_DEL_HOST.local
```

Los valores concretos se decidirán y anotarán en el primer arranque. Si el nombre `.local` no se resuelve, consultar la dirección IP asignada en el router o en la propia Pi; ello no obliga a regrabar la tarjeta.

**Si no hay monitor, teclado y ratón:** detener aquí el plan de primer arranque. Hay métodos manuales oficiales para configurar usuario/SSH/red antes de arrancar, pero dependen de la imagen y requieren todos los elementos, no solo crear un archivo `ssh` vacío. Prepararemos esa variante específica si hace falta, manteniendo Rufus como grabador.

## 7. Copias y recuperación: cuándo hacerlas

- **Antes de grabar:** si la microSD tenía datos, copiarlos fuera. La escritura los destruye.
- **Tras comprobar el primer arranque, usuario, red, SSH y salud básica:** crear una **imagen base** de la tarjeta en almacenamiento externo. Darle nombre con fecha, versión del SO y estado, por ejemplo `picarx-base-2026-10-22.img`; si no se hace el primer arranque ese día, usar la fecha real.
- **Antes de instalar Robot HAT, audio, visión o RAG:** generar otra copia o punto de recuperación y documentar cómo restaurarlo en una segunda tarjeta o en una ruta de prueba. Una copia no probada aún no demuestra recuperabilidad.
- Guardar código, decisiones y documentación **fuera de la microSD** en control de versiones y copia separada. La tarjeta es medio de trabajo, no la única copia del TFG.

La creación y prueba de restauración de una imagen se tratará en su propio procedimiento, con un destino externo de capacidad suficiente. **No intentar hacer un archivo de imagen de 64 GB dentro de la misma tarjeta de 64 GB.**

## 8. Incidencias frecuentes

| Síntoma | Comprobación y acción |
|---|---|
| Rufus no muestra la microSD | Revisar lector/adaptador, conexión y detección en Windows. No activar opciones avanzadas de visualización de discos internos sin identificar inequívocamente el destino. |
| Se descargó un `.iso` llamado «Raspberry Pi Desktop» | Detenerse; corresponde al apartado PC/Mac. Descargar **Raspberry Pi OS (64-bit)** para Pi 5. |
| Rufus no acepta `.img.xz` | Descomprimirlo en el ordenador y seleccionar el `.img`. Comparar antes el SHA-256 del `.img.xz` original. |
| Hash distinto al oficial | No escribir; comprobar versión y edición, y repetir descarga oficial. |
| Windows solicita formatear tras la grabación | Cancelar; Windows no tiene por qué comprender la partición Linux. |
| Rufus termina, pero la Pi no arranca | Revisar fuente y cable, microSD bien insertada, monitor en micro-HDMI correcto y mensajes/LED del arranque; no atribuir automáticamente el fallo a Rufus. Registrar lo observado antes de volver a grabar. |
| La Pi arranca, pero no responde por SSH | Completar asistente de usuario/red, habilitar SSH y comprobar misma red y dirección. SSH está desactivado por defecto. |

## 9. Acta mínima de la sesión

```text
Fecha y participantes:
PC y versión de Windows:
Rufus (versión y URL oficial):
SO elegido y justificación frente a Ubuntu:
Archivo descargado, versión y URL oficial:
SHA-256 publicado:
SHA-256 obtenido:
Tarjeta / capacidad / lector:
Rufus identificó el destino correcto: sí / no
Hora de inicio y fin de escritura:
Resultado de Rufus y mensajes:
Extracción segura: sí / no
Incidencias y evidencias (sin contraseñas):
Próximo paso y responsable:
```

## 10. Fuentes y repositorios oficiales

1. [Raspberry Pi: imágenes compatibles, ediciones y hashes](https://www.raspberrypi.com/software/operating-systems/).
2. [Raspberry Pi: instalación y primer arranque](https://www.raspberrypi.com/documentation/computers/getting-started.html).
3. [Rufus: descarga oficial](https://rufus.ie/es/) y [código fuente](https://github.com/pbatard/rufus).
4. [SunFounder PiCar-X: instalación del sistema](https://docs.sunfounder.com/projects/picar-x-v20/en/latest/_shared/pi_start/install_os_trixie.html), [biblioteca PiCar-X](https://github.com/sunfounder/picar-x) y [biblioteca Robot HAT](https://github.com/sunfounder/robot-hat).
5. [Microsoft: Get-FileHash](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/get-filehash?view=powershell-5.1).
6. [Raspberry Pi: acceso SSH](https://www.raspberrypi.com/documentation/computers/remote-access.html) y [alimentación de Pi 5](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html).
7. [Canonical: imágenes Ubuntu para Raspberry Pi](https://ubuntu.com/download/raspberry-pi/), en caso de confirmarse ese requisito.

**Alcance de las fuentes:** SunFounder y la guía didáctica se usan para elegir una vía de instalación compatible con el kit; las decisiones eléctricas finales dependen de identificar y medir el hardware real. Este documento describe el proceso; no certifica que la tarjeta se haya grabado ni que el coche esté listo para moverse.
