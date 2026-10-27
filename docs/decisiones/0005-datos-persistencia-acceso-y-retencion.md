# 0005 — Datos: persistencia, copias, acceso y retención

- **Fecha:** 27-10-2026
- **Estado:** propuesta
- **Puerta:** D3
- **Validada por:** pendiente

## Contexto

`esquemas/05` y `08` describían el modelo lógico y un «repositorio único», pero faltaban cinco cosas:
- el modo de durabilidad de SQLite;
- el método de copia;
- las entidades de trazabilidad (sensor, calibración, zona, operador, corrección);
- el ciclo de vida de las alertas;
- la política de acceso, privacidad y retención.

El robot funciona con batería, así que un corte de corriente durante una escritura es un caso normal, no excepcional.

## Decisión

1. **SQLite como único almacén estructurado, con un solo escritor** (`data/repository.py`).
   - Modo WAL con `synchronous=FULL`: se prefiere durabilidad a rendimiento.
   - Para cada foto: escribir el original → `fsync` → *commit* de la fila que lo referencia.
   - Al arrancar se ejecuta `integrity_check` y se concilian los archivos huérfanos.
2. **Copias.**
   - Con la API de *backup* de SQLite (o `VACUUM INTO`) y nunca copiando los archivos en caliente.
   - Destino fuera de la microSD, con manifiesto y hashes.
   - La restauración se prueba en otro destino (`08_restore_test.sh`).
3. **Modelo.** Se añaden: `Sensor`, `Calibration`, `Station`, `Zone`, `Operator` y `Correction` (`supersedes_event_id`, autor, motivo).
   - Todo evento lleva `origin` (`human`/`device`/`derived`), `quality` (`VALID`/`STALE`/`INVALID`/`UNKNOWN`/`REVIEW`), `boot_id` y `time_sync_state`, además de la hora UTC y la hora monotónica.
   - Las tablas de eventos son de solo inserción: las ediciones de la app crean eventos nuevos con autor.
4. **Alertas.**
   - `alert_kind` ∈ {`plant`, `zone`, `system`}.
   - Estados `OPEN` → `ACKNOWLEDGED` → `CLOSED` (con autor y motivo), más `EXPIRED`.
   - Una sola alerta abierta por (regla, ámbito, objetivo).
   - La frescura se calcula al mostrar: un sensor que deja de enviar pasa a `STALE` y genera una alerta `system`.
   - Ventana, histéresis y edad máxima: **PENDIENTES** de la ficha del sensor y de una medición.
5. **Acceso.**
   - La app escucha solo en `localhost` por defecto.
   - Abrirla a la LAN exige autenticación, roles (lector/editor) y auditoría de cada escritura.
   - Ningún dato sale de la red local sin un ADR de egreso.
6. **Privacidad y retención.**
   - Las personas que aparezcan en las fotos no son datos del proyecto: se marcan (`contains_person`) y se excluyen del RAG.
   - Las copias exportadas no llevan EXIF; los originales no se modifican.
   - La cuota y la retención de imágenes quedan **PENDIENTES** de medir los MB por foto y por visita (benchmark B2).
   - No hay borrado silencioso: se usa un registro de borrado (*tombstone*) auditado.

## Supuestos

Un único equipo escribe los datos. En V1 no hay acceso desde fuera de la red local; el acceso opcional por LAN es local y requiere login.

## Fuentes

- [SQLite WAL](https://sqlite.org/wal.html): un solo escritor; con `synchronous=NORMAL` se pueden perder las últimas transacciones tras un corte de corriente (consultado por los agentes de auditoría; criterio estándar de SQLite).
- [SQLite Online Backup API](https://sqlite.org/backup.html) y `VACUUM INTO`.

## Pruebas / evidencia (al implementar)

- Corte simulado durante una escritura (en una tarjeta de pruebas): `integrity_check` correcto, huérfanos conciliados.
- Intentar UPDATE o DELETE sobre los eventos: deben fallar.
- Sensor desconectado: debe aparecer `STALE` y una alerta `system`.
- Acceso desde la LAN sin credenciales: debe dar 401.
- Copia en caliente seguida de restauración, con los hashes verificados.

## Cómo revertirla

Cambiar `synchronous` u otro motor de datos solo mediante un ADR nuevo, con datos del benchmark B2.
