# Protocolo de pruebas de autonomía H4

Este documento es una plantilla para ejecutar pruebas supervisadas. Ninguna
casilla ni resultado se considera evidencia hasta que se complete durante una
sesión real y se enlace su registro, vídeo o fotografía. Las pruebas no
sustituyen el interruptor accesible de la HAT ni una supervisión humana.

## Registro común

| Campo | Valor a completar |
| --- | --- |
| Fecha, hora y persona responsable | `PENDIENTE` |
| Commit y configuración usada | `PENDIENTE` |
| Batería inicial/final y zona de ensayo | `PENDIENTE` |
| Comando exacto | `PENDIENTE` |
| Vídeo, fotos, log y telemetría | `PENDIENTE` |
| Incidencias, parada y recuperación | `PENDIENTE` |

Antes de cada caso: comprobar que el suelo es plano, delimitar la zona, dejar
el interruptor de la HAT accesible, retirar personas del trayecto y confirmar
que la parada móvil y la terminal están disponibles. No repetir un caso sin
anotar cualquier intervención humana.

## Criterios y evidencias

| Caso | Preparación | Comando a completar | Criterio medido | Evidencia requerida | Resultado |
| --- | --- | --- | --- | --- | --- |
| Corredor sin obstáculos | Corredor recto medido, salida y final marcados; sin residuos. | `PENDIENTE` | Distancia recorrida, desviación lateral, número de paradas y tiempo. | Vídeo lateral, telemetría y cinta métrica. | `PENDIENTE` |
| Botella alta | Botella estable y visible en el eje, distancia inicial anotada. | `PENDIENTE` | Distancia final a la botella, velocidad al frenar y si evita contacto. | Vídeo frontal/lateral, lectura de ultrasonido y log. | `PENDIENTE` |
| Botella baja | Objeto bajo estable, sin riesgo de enganchar ruedas. | `PENDIENTE` | Detección por cámara/ultrasonido, distancia de parada y contacto. | Vídeo, telemetría e incidencia si falla. | `PENDIENTE` |
| Ultrasonido cubierto | Cubrir temporalmente el sensor sin dañar el cableado; robot inmóvil al inicio. | `PENDIENTE` | Tiempo hasta estado inválido y reacción segura solicitada. | Vídeo de la cobertura, log y lectura de calidad. | `PENDIENTE` |
| Cámara lenta | Activar únicamente el modo de cámara lenta preparado para banco. | `PENDIENTE` | Latencia de imagen, fotogramas omitidos y degradación segura. | Log de latencia, vídeo del panel. | `PENDIENTE` |
| Esquina en U | Construir una U amplia con cartón firme y sin salida lateral. | `PENDIENTE` | Número de maniobras, atascos, distancia mínima y parada/recuperación. | Vídeo cenital, recorrido y eventos. | `PENDIENTE` |
| Borde de mesa | Ensayar con ruedas elevadas o tope físico que impida caída; nunca dejarlo acercarse sin barrera. | `PENDIENTE` | Detección de riesgo, orden de parada y distancia al tope. | Foto del tope, vídeo y log. | `PENDIENTE` |
| Residuo claro | Colocar un residuo de la clase conocida sobre fondo contrastado. | `PENDIENTE` | Clase, confianza, foto guardada y creación de incidencia. | Captura, salida local/API y registro de incidencia. | `PENDIENTE` |
| Residuo dudoso | Colocar un objeto ambiguo que no deba declararse residuo sin certeza. | `PENDIENTE` | Decisión `dudoso`/rechazo, confianza y ausencia de falsa recogida. | Captura y registro de decisión. | `PENDIENTE` |
| Residuo en sombra | Mantener la misma clase con iluminación reducida reproducible. | `PENDIENTE` | Cambio de confianza, no concluyentes y actuación segura. | Fotos de referencia, captura y telemetría. | `PENDIENTE` |
| Flujo completo de app | Incidencia creada desde detección; móvil en red local. | `PENDIENTE` | Alta, asignación de zona, reconocimiento y marcado como recogido. | Grabación de pantalla y JSON/registro de la app. | `PENDIENTE` |
| Pérdida de Wi‑Fi | Iniciar conectado y cortar solo el enlace local de forma controlada. | `PENDIENTE` | Tiempo de detección, estado seguro y recuperación tras reconectar. | Vídeo del panel, eventos y telemetría. | `PENDIENTE` |
| Parada desde móvil | Robot en desplazamiento corto y zona despejada; observador junto al interruptor. | `PENDIENTE` | Tiempo entre pulsación y velocidad cero, estado final y rearme requerido. | Grabación simultánea móvil/robot y log. | `PENDIENTE` |

## Lista por ejecución

- [ ] Identificador del caso y ronda anotados.
- [ ] Persona observadora junto al interruptor de la HAT.
- [ ] Estado inicial de sensores y batería registrado.
- [ ] Se conserva el comando exacto y el commit usado.
- [ ] Se conservan vídeo/fotos con nombre sin datos personales ni claves.
- [ ] Se registran fallos, contacto, atascos y paradas, aunque el caso falle.
- [ ] Se mide y anota la distancia final cuando aplique.
- [ ] Se restaura la zona sin dejar el robot energizado sin supervisión.

## Métrica transversal: intervenciones humanas

Para cada bloque continuo de diez minutos, registrar:

| Bloque de 10 min | Intervenciones humanas | Motivo | Fuente de evidencia |
| --- | --- | --- | --- |
| `PENDIENTE` | `PENDIENTE` | `PENDIENTE` | `PENDIENTE` |

Una intervención es toda acción manual que modifica el comportamiento previsto:
parada de seguridad, recolocación del robot u obstáculo, reconexión, reinicio,
corrección de dirección o reconocimiento manual de una incidencia. No incluir
la preparación inicial del caso. El indicador informado será
`intervenciones humanas / 10 min`, acompañado siempre de la causa.
