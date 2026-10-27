# 0006 — Vocabulario de estados, parada y secuencia de ensayos

- **Fecha:** 27-10-2026
- **Estado:** propuesta
- **Puerta:** D1 (diseño) · su verificación es D5
- **Validada por:** pendiente

## Contexto

Los documentos usaban tres vocabularios de estados distintos (04, 08 y lámina 06) y había tres fallos de diseño:
- el paro físico solo se alcanzaba desde `FALLO_ENCLAVADO`;
- la lámina 06 no tenía salida de fallo desde el movimiento;
- `07` aceptaba un «criterio» de parada en lugar de una realimentación independiente.

Además, `ADR-D1-001` pedía la prueba de paro con ruedas elevadas para **cerrar D1**, mientras que
`docs/CONTEXTO_Y_PUERTAS.md` (canónico) hace D2 sin HAT ni actuadores y deja la actuación para D5.

## Decisión

1. **Vocabulario canónico**, en inglés en el código y en las láminas.
   - Estados: `INHIBITED`, `PRECHECK`, `READY`, `SEGMENT`, `STATION_HOLD`, `AWAIT_OPERATOR`, `LATCHED_STOP` y `PHYSICAL_STOP`.
   - Hechos de parada: `STOP_REQUESTED`, `ACTUATION_INHIBITED`, `IMMOBILITY_VERIFIED` y `UNKNOWN`.
   - Los nombres en español de documentos anteriores (`INHIBIDO`, `FALLO_ENCLAVADO`…) quedarían sustituidos si se acepta esta ADR.
2. **Transiciones.**
   - `PHYSICAL_STOP` se alcanza desde **cualquier** estado sin pasar por software, con causa registrada `ESTOP_PRESSED` (corte físico) o `EXTERNAL_TIMEOUT` (caducidad externa). Ambas inhiben la actuación; ninguna demuestra inmovilidad.
   - Cualquier fallo en un estado activo lleva a `LATCHED_STOP`.
   - Toda salida de `LATCHED_STOP` o `PHYSICAL_STOP` pasa por `INHIBITED` y un precheck nuevo.
   - `AWAIT_OPERATOR` solo vuelve a `SEGMENT` a través de `PRECHECK`, con una autorización humana nueva.
3. **Inmovilidad.**
   - Sin realimentación independiente validada, el estado es `UNKNOWN`, y `UNKNOWN` **bloquea D6 y cualquier movimiento** hasta validar en banco una alternativa observable aprobada por ADR.
   - La captura en estación exige `ACTUATION_INHIBITED` con evidencia del mecanismo. En D6 exige además `IMMOBILITY_VERIFIED`; solo en el banco D5 una foto puede registrar inmovilidad `UNKNOWN`. La observación humana no prueba inmovilidad.
   - `AWAIT_OPERATOR → PRECHECK` exige la misma evidencia.
   - La captura nunca libera el siguiente tramo.
4. **Tope por tramo.** Cada tramo tiene un límite de tiempo o distancia, en software (no sustituye a la caducidad externa). Si no se detecta la estación, la parada se enclava.
   - El valor queda **PENDIENTE** del ensayo D5/D6.
5. **Secuencia de ensayos.** La prueba de paro físico con ruedas elevadas pertenece a **D5**.
   - D1 se cierra con el **diseño** del corte: topología sobre el esquema de la revisión real, punto de corte, responsable y rearme.
   - D1 no exige energizar la actuación. Así D2 sigue siendo sin HAT ni actuadores, como fija `CONTEXTO_Y_PUERTAS.md`.
6. **Arquitectura propuesta del corte** (topología **PENDIENTE** de Q1 y Q8):
   - un pulsador de parada de emergencia que desenergiza la rama de actuación;
   - una caducidad externa que abre esa rama si `robotd` deja de renovarla activamente. La renovación es **dinámica** (pulsos o flancos): un nivel fijo, por ejemplo un GPIO bloqueado en alto con Python congelado, o el estado del GPIO durante un reinicio, no cuenta como renovación.

   No se elige ningún componente hasta identificar la HAT y su esquema de alimentación.

## Supuestos

- La revisión de la HAT y su esquema de alimentación permiten separar una rama de actuación (Q1, Q8).
- Existe un mecanismo de caducidad externo realizable con el hardware real (Q9).
- Puede encontrarse una realimentación independiente de inmovilidad (Q10); si no, el movimiento sigue bloqueado.

## Fuentes

- `docs/CONTEXTO_Y_PUERTAS.md` (canónico para puertas y estados).
- `esquemas/04`, `07` y `08` (versiones anteriores, corregidas en esta revisión).

## Pruebas / evidencia (D5, ruedas elevadas)

- Inyección de fallo de proceso, congelación, reinicio y sensor congelado: medir el tiempo hasta el corte y el giro residual.
- Pulsador de parada accionado en cada estado.
- GPIO de renovación bloqueado en alto o en bajo con Python congelado: debe cortar.
- Arranque y reinicio: el sistema queda en `INHIBITED` y no reanuda nada.

## Cómo revertirla

Sustituir por un ADR nuevo si el ensayo D5 demuestra un mecanismo distinto. El movimiento sigue bloqueado mientras tanto.
