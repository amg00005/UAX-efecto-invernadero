# 0001 — Raspberry Pi OS 64-bit grabado con Rufus

- **Fecha:** 2026-10-22
- **Estado:** aceptada — falta registrar quién la validó
- **Puerta:** D2 (base)
- **Validada por:** _pendiente_

## Contexto

Al principio se planteó Ubuntu. La guía del curso y la instalación actual de SunFounder para el
PiCar-X (Robot HAT, cámara, audio, bibliotecas Python) están documentadas sobre Raspberry Pi OS.
El profesor recomendó Rufus como grabador.

## Decisión

- Sistema operativo: **Raspberry Pi OS (64-bit), edición normal con escritorio**, Debian 13 Trixie.
- Imagen: `2026-10-06-raspios-trixie-arm64.img.xz`.
- SHA-256 publicado: `976766570bee2aaf3047dd78649cfe82abb8fe9687b7f15030cd533ba4e9f7a9`.
- Grabador: **Rufus 4.15** en Windows, modo imagen de disco/DD.
- Primer arranque con monitor, teclado y ratón; **sin Robot HAT ni motores**. SSH se habilita
  después desde *Control Centre → Interfaces*.

## Supuestos

- Ubuntu no es un requisito obligatorio de la asignatura. Si lo fuera, esta decisión se sustituye.
- Rufus no preconfigura usuario, Wi-Fi ni SSH: se hace en el asistente del primer arranque.

## Fuentes

- [Raspberry Pi OS: ediciones y hashes](https://www.raspberrypi.com/software/operating-systems/)
- [Rufus](https://rufus.ie/es/)
- [SunFounder PiCar-X: instalación del sistema](https://docs.sunfounder.com/projects/picar-x-v20/en/latest/_shared/pi_start/install_os_trixie.html)
- Procedimiento completo: [`../Guia_Paso_01_Rufus_PiCarX.md`](../Guia_Paso_01_Rufus_PiCarX.md)

## Pruebas / evidencia

- [ ] SHA-256 calculado con `Get-FileHash` coincide con el publicado (anotar aquí el resultado).
- [ ] Rufus terminó sin error sobre la microSD Kingston de 64 GB.
- [ ] Primer arranque correcto, usuario creado, SSH habilitado y probado desde el portátil.
- [ ] Copia base de la tarjeta guardada fuera de la SD y restauración probada.

## Cómo revertirla

Volver a grabar la microSD con otra imagen (p. ej. Ubuntu ARM para Pi 5). Antes, guardar una copia
de la tarjeta si ya contiene trabajo.
