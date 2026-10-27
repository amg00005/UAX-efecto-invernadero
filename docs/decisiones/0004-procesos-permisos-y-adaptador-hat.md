# 0004 — Procesos, permisos y adaptador del Robot HAT

- **Fecha:** 27-10-2026
- **Estado:** propuesta
- **Puerta:** D3 (diseño) · su parte de actuación solo se implementa en D5
- **Validada por:** pendiente

## Contexto

`esquemas/08` exige «un único dueño del HAT», pero no definía el mecanismo. La auditoría del 27-10-2026
(`docs/sesiones/evidencias/2026-10-27-auditoria-esquemas.md`; sesión en `docs/sesiones/2026-10-27-correccion-esquemas.md`) encontró que el SDK actúa al instanciarse.
Lo comprobado en el código de `sunfounder/picar-x`, rama 2.1.x, `picarx/picarx.py`:

- `Picarx.__init__` llama a `utils.reset_mcu()`.
- Después fija los ángulos de calibración de los servos de dirección, pan y tilt.
- Crea `fileDB(config, 777, os.getlogin())`.

Así, un proceso que «arranca inhibido» pero crea `Picarx()` ya mueve servos y reinicia el MCU.

Afirmaciones de la misma auditoría **no reverificadas** por el agente principal; se tratan como supuestos que
hay que comprobar con la versión que se fije:
- `fileDB` ejecuta `sudo chmod`/`chown`.
- `Motor` no tiene parada al salir del proceso.
- Una placa no reconocida recibe el modo de motor de V4 (`motor_mode` por defecto; la V4 no tiene UUID). Revisado en `robot-hat` 2.5.x `device.py` por el agente de integración el 27-10-2026.

## Decisión

1. **V1 de datos (D3) es un solo proceso Python** (`app`).
   - Se ejecuta con un usuario de servicio que **no** pertenece a los grupos de bus/GPIO (`i2c`, `gpio`, `spi`) y no tiene `sudo`.
   - No importa `robot_hat`, `picarx` ni `vilib`. Una prueba estática de imports lo verificará cuando exista código.
2. **El futuro `robotd` (D5+) es otro proceso y otro usuario.**
   - Es el único con acceso al bus/GPIO del HAT y el único importador del SDK.
   - Toma un lock exclusivo al arrancar. Si encuentra un lock obsoleto, **no** lo roba de forma automática: queda en `INHIBITED` y lo notifica.
   - **Límite:** el lock solo impide que otra instancia *cooperante* de `robotd` tome el control. No impide que otro proceso con permisos abra el bus o los GPIO. La exclusividad real descansa en los permisos del sistema (usuario, grupos y propietario de los dispositivos del HAT), y eso es lo que se acepta en las pruebas.
   - Su servicio no se reinicia de forma automática durante una misión. Tras cualquier reinicio vuelve a `INHIBITED` y descarta las órdenes previas.
3. **Adaptador del HAT (`hardware/hat_adapter.py`):**
   - No crea `Picarx()` ni llama a `reset_mcu()` al arrancar, y no fija ángulos en la inicialización.
   - Usa primitivas de `robot_hat` de forma perezosa, solo en D5 y con una orden válida. **No verificado:** que construir `Servo`/`Motor`/`PWM` no escriba en el bus; se comprueba con analizador lógico en D5, junto con qué conserva el MCU tras un reinicio de la Pi (Q7).
   - No usa `fileDB`: la calibración vive en una configuración propia, de solo lectura, versionada y con hash comprobado en el preflight.
   - La revisión de la HAT, los pines y el modo de motor salen de una **configuración aprobada** tras inspeccionar la serigrafía (Q1). Nunca usa los valores que el SDK detecta por defecto. Si `/proc/device-tree/hat` existe y contradice esa configuración, queda en `INHIBITED`. Que la HAT tenga EEPROM de identificación **no** está demostrado.
   - No expone marcha atrás: rechaza velocidades negativas con un error explícito y el sentido de los motores es constante. La prueba estática prohíbe `backward(` y velocidades negativas en `set_motor_speed`/`Motor.speed`.
   - Convierte cualquier lectura negativa del ultrasonido (centinelas −1 por timeout y −2 sin pulso) en `INVALID`, nunca en 0.
   - Publica la señal de «borde» de los grises con calidad `UNKNOWN` (no validada), que solo puede producir una parada.
4. **IPC app ↔ `robotd`:** solo `request_round(request_id, route_version, ttl)`, `cancel_round(request_id)`, `get_status` y `STOP`, que es idempotente y prioritario. No admite PWM, GPIO, velocidades ni comandos arbitrarios.
5. **Cámara:** en D4 la usa la app con Picamera2, sin `vilib`. Los servos de pan/tilt son actuadores del HAT: en D4 se fijan mecánicamente y solo `robotd` podría moverlos después de D5.
6. **Instaladores del fabricante:** se revisan con commit fijado, copia previa y diff de `/boot/firmware` y `pip freeze`. El audio (`i2samp.sh`) queda fuera de V1.

## Supuestos

Raspberry Pi OS con systemd y grupos de dispositivos estándar. **No verificado:** el SO no consta instalado.

## Fuentes

- `sunfounder/picar-x` 2.1.x, [`picarx/picarx.py`](https://github.com/sunfounder/picar-x/blob/2.1.x/picarx/picarx.py). Verificado el 27-10-2026: `reset_mcu()` y ángulos en `__init__`; `fileDB(config, 777, …)`; `get_cliff_status` con referencia por defecto 500.
- `sunfounder/robot-hat` 2.5.x: `motor.py`, `device.py`, `filedb.py`, `install.py`. Consultados por los agentes de auditoría y **no reverificados**.

## Pruebas / evidencia (al implementar)

| Fase | Prueba | Resultado esperado |
|---|---|---|
| D3 | Imports estáticos | `app/` y `rag/` no importan el SDK ni usan `subprocess`/`os.system` |
| D3 | Permisos | La app falla al abrir el bus |
| D3/D5 | Permisos reales de los dispositivos | Listar propietario, grupo y modo de los dispositivos de bus/GPIO del HAT; solo el usuario de `robotd` puede abrirlos y ningún otro usuario de servicio pertenece a esos grupos |
| D3 | Inicialización del adaptador con mock | Crear el adaptador no produce ninguna escritura |
| D5 (ruedas elevadas) | Dos instancias de `robotd` | La segunda sale sin tocar el bus |
| D5 (ruedas elevadas) | `kill -9` con el lock tomado | El sistema queda en `INHIBITED` |
| D5 (ruedas elevadas) | Analizador lógico al arrancar | Sin movimiento de servos ni reinicio del MCU |

## Cómo revertirla

Sustituir por un ADR nuevo si las pruebas D5 muestran que el aislamiento por usuario no basta (por ejemplo, un
MCU externo de seguridad). Hasta entonces, la actuación sigue bloqueada.
