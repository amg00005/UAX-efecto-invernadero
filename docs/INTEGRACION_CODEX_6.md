# Integración de T46–T53

## Enganches protegidos

- T48: `search_runner` debe pasar una copia acotada de entrada/salida por ciclo a `grabador_sesion`; miniaturas desactivadas salvo autorización explícita.
- T49: `vision_obstacle` y el modelo libre deben combinarse de forma conservadora; duda o fallo no puede autorizar avance.
- T50: las propuestas de umbral quedan fuera de `doubt_judge` hasta validar el dataset real.
- T52: la pantalla debe recibir un token propio y no reutilizar el token del mando; no mostrar fotos salvo opción explícita.

## API anómala

Las pruebas cubren JSON roto, 500 e inyección textual: una duda de suelo conserva `keep_moving=False`. El servidor falso protegido no expone todavía 429, respuesta enorme o texto truncado; añadir esos modos en una modificación posterior del propio simulador.

## Medición real pendiente

Ejecutar perfilador y vigilancia en la Pi, grabar una sesión sin miniaturas, evaluar iluminación y modelo con fotos sin personas, y anotar latencias reales de audio/API. Ningún resultado físico se ha inventado en esta rama.
