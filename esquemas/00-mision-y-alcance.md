# 00 — Misión y alcance

**Estado:** propuesta para revisión, 23 de octubre de 2026. **No autoriza montaje ni movimiento.**

## Misión propuesta

Diseñar un robot de inspección para un invernadero pequeño que recorra una ruta conocida, registre
mediciones ambientales (con sensor fijo de zona o embarcado: decisión pendiente, Q15) y fotografías en estaciones de plantas identificadas, y envíe a una app local
alertas y explicaciones basadas en datos e historial. El sistema distingue medidas de zona y medidas
de maceta, observa cambios visuales y contrasta hipótesis de cuidado con contexto curado de la especie.
La ronda puede avanzar con autonomía solo dentro de una ruta validada, con supervisión humana y
parada ante obstáculo o incertidumbre.

## Hechos y límites

| Tema | Evidencia actual | Estado |
|---|---|---|
| Vehículo | Caja/hoja PiCar-X: chasis, 2 motores TT, 3 servos, Robot HAT, cámara pan/tilt, ultrasonido y módulo de grises/línea | Anunciado; inventario físico y revisión sin verificar |
| Ordenador | Caja Raspberry Pi 5 16 GB | Modelo/capacidad anunciados; confirmar placa |
| Arranque | microSD Kingston Canvas Select Plus 64 GB | Capacidad anunciada; contenido y escritura no verificados |
| Recinto | Invernadero interior candidato | Dimensiones, pasillos, suelo, bordes, humedad ambiental y obstáculos no aportados |
| Plantas | Objetivo inicial aproximado: 4–6 ejemplares | Especies y número finales pendientes |
| Sensores ambientales | Ninguno de temperatura/humedad/luz/sustrato aparece confirmado en inventario | Hay que seleccionar y posiblemente comprar |
| Energía, HAT y enfriamiento | Etiqueta de fuente, pack, revisión HAT, ventilación y corte físico no identificados | Bloquean conexión/actuación |

No se dibujan dimensiones del coche ni del invernadero porque las fotos no dan una escala fiable.
Antes de diseñar la trayectoria física hay que medir ancho/largo/alto del coche montado, radio de giro,
ancho de pasillo, separación a macetas, bordes y zonas de parada.

## Dentro del objetivo

- Fichas con `plant_id` persistente; etiqueta visual contrastada con estación y asignación vigente.
- Medidas ambientales con unidad, hora, calidad, ubicación y ámbito (`zone` o `plant_pot`).
- Cámara en paradas, originales conservados, control de comparabilidad y especie como sugerencia con
  confianza cuando se haya validado contra las especies reales.
- Reglas transparentes para alertas y una app local con historial y evidencias.
- RAG por ejemplar, con fuentes de cultivo versionadas, citas comprobables y abstención.
- Ruta marcada y conocida, sensor de línea/grises como entrada de seguimiento y ultrasonido frontal
  como ayuda de detección; cualquier sensor adicional se selecciona con base en cobertura medida.
- Operador presente durante ensayos y rondas iniciales.

## Fuera del alcance inicial

Navegación libre/SLAM; evitar cualquier obstáculo con sensores únicos; diagnóstico médico de plantas;
reconocimiento universal de especies; humedad de maceta deducida de ambiente/foto; riego o poda
automáticos; entrenamiento de redes profundas en la Pi; LLM local continuo como función de seguridad;
movimiento ordenado por RAG/chat; funcionamiento autónomo sin operador; circulación junto al público.

## Secuencia de desarrollo

Diseño e inventario → sistema base aislado sin HAT → datos/app/RAG con datos manuales y sensores
estacionarios validados → cámara fija/inmóvil → banco con ruedas elevadas tras cerrar D1 → ensayo
supervisado en recinto protegido. No hay movimiento autorizado en la fase actual.
