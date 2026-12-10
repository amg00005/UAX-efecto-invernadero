# Guion del reto · 17 de diciembre

## Antes de empezar

- Montaje desde las 17:45; demostración por confirmar con el docente.
- Roles: Operador, Seguridad (mano en el interruptor), Responsable A, B, C y Presentación.
- Ejecutar `sh scripts/check_sesion.sh`, el preflight de búsqueda y confirmar que el banco 7.A está superado.
- Batería: medir antes; requisito operativo propuesto, **por medir/confirmar**, superior a 7,6 V.
- La zona se despeja y se marca la salida; nadie se coloca delante del robot.

## Secuencia de demo

1. Presentación: sensores, cámara, mapa local y parada física.
2. Arrancar la app de incidencias con sus rutas locales y acceso por alias.
3. Lanzar búsqueda con sus parámetros ya validados en banco; explicar que se frena ante peligro.
4. Mostrar una incidencia, asignación por zona, «aviso recibido» y recogida por el responsable asignado.
5. Repetir una segunda incidencia si el entorno lo permite y mostrar la vuelta a la salida.

## Plan B

| Fallo | Acción |
|---|---|
| Sin Wi-Fi | App y control solo locales; no intentar la API externa. |
| API caída | Mantener decisión local y registrar `API_NO_DISPONIBLE`. |
| Ultrasonido roto | No afirmar esquiva autónoma; detener o usar solo el modo previamente validado. |
| Batería baja | No iniciar; apagar por procedimiento seguro y cargar. |
| Pide ayuda | Parar, usar el interruptor si es necesario y recolocar manualmente. |
| Cámara falla | Detener búsqueda autónoma; no clasificar ni avanzar a ciegas. |

## Al terminar

Guardar vídeo, salida de `check_sesion`, telemetría, mapa, incidencias y el informe de sesión. Anotar toda medida real, error y recuperación; no declarar como superado lo que quede por medir.
