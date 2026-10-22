# Paso 01: grabar la microSD con Rufus

Decisión del equipo, 22-10-2026: **usar Rufus por recomendación del profesor**. Hardware mostrado: Raspberry Pi 5 16 GB y Kingston Canvas Select Plus microSD 64 GB. La tarjeta física aún no ha sido leída ni grabada aquí. Rufus funciona en Windows; preparar la tarjeta en un PC Windows con lector microSD.

## Selección de imagen antes de escribir

Para el kit y la guía entregada, seleccionar [Raspberry Pi OS (64-bit), edición normal con escritorio](https://www.raspberrypi.com/software/operating-systems/), compatible con Pi 5. En la web actual figura como Debian Trixie 64-bit. Descargar mediante el enlace **Download** situado bajo ese encabezado, no el de `Raspberry Pi Desktop` para PC/Mac, no la edición 32-bit y no la Full. La descarga de Raspberry Pi OS para la Pi es una imagen de disco comprimida `.img.xz`, **no una ISO de instalador de PC**. El archivo oficial a fecha de revisión es `2026-10-06-raspios-trixie-arm64.img.xz` con SHA256 `976766570bee2aaf3047dd78649cfe82abb8fe9687b7f15030cd533ba4e9f7a9`; si cambia la versión, usar el hash de la página para esa versión.

El equipo inicialmente planteó Ubuntu. La preferencia por Rufus no determina el sistema operativo: si Ubuntu es un requisito irrevocable, descargar de [Canonical una imagen ARM para Raspberry Pi 5](https://ubuntu.com/download/raspberry-pi) y hacer una prueba de compatibilidad de PiCar-X/HAT/cámara/audio antes de construir sobre ella. Las instrucciones de la guía del usuario y las actuales de SunFounder usan Raspberry Pi OS. Dejar constancia de la elección antes de borrar la tarjeta.

## Secuencia para Windows

1. Descargar Rufus únicamente de [rufus.ie/es](https://rufus.ie/es/) o del [repositorio oficial](https://github.com/pbatard/rufus). Descargar por separado la imagen de la página oficial de Raspberry Pi. Si la tarjeta contiene datos, copiarlos a otro medio antes.
2. En PowerShell ejecutar `Get-FileHash -Algorithm SHA256 "RUTA_COMPLETA_AL_ARCHIVO.img.xz"` y comparar los 64 caracteres con la página oficial de la **misma versión**. No continuar si difieren.
3. Introducir la Kingston microSD de 64 GB en el lector. Abrir Rufus y elegir **Dispositivo**: esa tarjeta; comprobar capacidad y unidad. Desconectar otros discos extraíbles si hay duda.
4. En **Selección de arranque → Seleccionar**, elegir la imagen `.img.xz`. Si Rufus no la acepta, descomprimirla con una herramienta compatible con XZ y elegir el `.img`; no extraer ficheros sueltos a la tarjeta. Para una imagen de disco, escribirla como imagen completa (modo DD si se ofrece esa elección), sin cambiar a modo de instalación ISO ni inventar opciones de esquema de particiones.
5. Pulsar **Empezar** tras leer el aviso de borrado y confirmar otra vez la unidad. Esperar a que Rufus termine, expulsar la tarjeta con seguridad. En Windows, no aceptar avisos de formatear particiones Linux después de escribirla.
6. Registrar fecha, edición/versionado del OS, URL y hash verificado, versión de Rufus, tarjeta y resultado. Nunca registrar contraseñas ni claves privadas.

**Diferencia con Raspberry Pi Imager:** Rufus escribe la imagen, pero este flujo no deja preconfigurados usuario, Wi-Fi y SSH. Para el primer arranque de Raspberry Pi OS con escritorio, prever monitor con micro-HDMI, teclado, ratón y una fuente USB-C cuya etiqueta confirme alimentación adecuada; el asistente de primer inicio creará usuario y red. Después activar SSH desde **Preferences → Control Centre → Interfaces** para el acceso desde el portátil. Por defecto SSH está desactivado. No suponer que exista usuario `pi` o contraseña `raspberry`. Si el equipo necesita arrancar sin monitor, definir antes una personalización de primer inicio válida para esa versión; no fiarse de un archivo `ssh` vacío como solución completa de usuario/red.

**Fin del paso 01:** tarjeta escrita; la Pi sigue apagada y separada de HAT, batería y motores. Antes del primer encendido comprobar fuente y refrigeración, y tras el primer arranque validado generar una copia base externa recuperable.

## Fuentes primarias

- [Raspberry Pi: ediciones, descarga y SHA256](https://www.raspberrypi.com/software/operating-systems/)
- [Rufus: descarga oficial y soporte de tarjetas](https://rufus.ie/es/)
- [Rufus: código y seguimiento](https://github.com/pbatard/rufus)
- [SunFounder: PiCar-X y sistema recomendado](https://docs.sunfounder.com/projects/picar-x-v20/en/latest/_shared/pi_start/install_os_trixie.html)
- [Raspberry Pi: acceso SSH tras instalar](https://www.raspberrypi.com/documentation/remote-access/)
