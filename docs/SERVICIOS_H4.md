# Servicios H4 (plantillas, no activadas)

Estas unidades son plantillas: no se han instalado ni habilitado en la Pi. No
sustituyen el supervisor de parada ni el interruptor físico de la HAT. Revisad
los `ExecStart`, el usuario y las rutas antes de copiar nada a `/etc`.

## Arranque automático del reto (`uax-h4.service`)

La unidad `deploy/systemd/uax-h4.service` (misión en modo línea esperando INICIO al encender) se
instala y habilita como se explica en la [guía del martes](../sesiones/2026-12-15/GUIA_MARTES.md)
(«Arranque sin terminal y URL fija»). El modo recomendado para el reto es la terminal en `tmux` con
`uax-h4` **deshabilitado** ([guion del reto](GUION_RETO_17DIC.md)). Comprobar su estado:

```sh
systemctl is-active uax-h4          # inactive = modo terminal
systemctl is-enabled uax-h4         # disabled = no arranca al encender
sudo systemctl disable --now uax-h4 # pararlo y deshabilitarlo
```

`scripts/ensayo_mision.sh` y `scripts/preparar_sesion.sh` fallan con un mensaje claro si `uax-h4`
está activo. `scripts/recoger_evidencias.sh sistema|empaquetar` guarda su estado y su journal del
arranque actual junto con los de `uax-supervisor` y `uax-mcu-hold`.

## Incidencias

El servicio `uax-incidencias.service.example` está pensado para una futura app
local de incidencias. Puede habilitarse al arranque **solo cuando exista y se
pruebe su lanzador real**:

```sh
sudo install -m 0644 deploy/uax-incidencias.service.example /etc/systemd/system/uax-incidencias.service
sudo systemctl daemon-reload
sudo systemctl enable --now uax-incidencias.service
```

Consultar el registro y detenerlo:

```sh
sudo journalctl -u uax-incidencias.service -f
sudo systemctl stop uax-incidencias.service
```

## Mando

`uax-mando.service.example` queda expresamente sin sección `[Install]`: **no se
activa al arranque**. Tras validar el programa real y con una persona junto al
interruptor de la HAT, se puede copiar y lanzar puntualmente:

```sh
sudo install -m 0644 deploy/uax-mando.service.example /etc/systemd/system/uax-mando.service
sudo systemctl daemon-reload
sudo systemctl start uax-mando.service
sudo journalctl -u uax-mando.service -f
sudo systemctl stop uax-mando.service
```

## Protección y configuración

Ambas unidades se ejecutan como `admin`, no como `root`, se reinician solo ante
fallo y reciben configuración desde `/etc/default/uax-robot`. Ese fichero es
local, debe pertenecer a `root` y no se versiona ni se muestra en evidencias.
`ProtectSystem=strict` deja como únicas rutas de escritura del proceso las
carpetas de datos y capturas del proyecto.

Antes de instalar, comprobar la sintaxis sin arrancar servicios:

```sh
systemd-analyze verify deploy/uax-incidencias.service.example deploy/uax-mando.service.example
```
