# ADR 0003 — Monitorización ambiental, alertas y autonomía acotada

**Estado:** propuesta para revisión.
**Fecha:** 23 de octubre de 2026

## Contexto

El objetivo del proyecto se amplía: además de inspeccionar plantas con fotografías, el robot y la
app deben registrar datos ambientales, señalar riesgos y explicar sus conclusiones con evidencia.
La ruta seguirá siendo conocida y supervisada, pero el robot debe detectar obstáculos y no quedar
operando sin una respuesta definida.

## Decisiones propuestas

1. La app mostrará alertas basadas en mediciones, su calidad, su antigüedad y reglas configuradas;
   cada alerta enseñará qué dato la provocó y no se presentará como diagnóstico botánico.
2. Temperatura, humedad relativa y luz se modelarán inicialmente como medidas de **zona**. No se
   atribuirán a una maceta concreta. La humedad de sustrato solo podrá atribuirse a una planta con
   medida manual o sensor identificado para esa maceta.
3. La visión reconocerá etiquetas o marcadores para confirmar `plant_id`. Un modelo visual podrá
   proponer una especie entre clases conocidas, con confianza y posibilidad de «desconocida», pero
   no reemplazará el marcador ni adjudicará una visita por semejanza.
4. El RAG recuperará primero la identidad confirmada, las mediciones históricas pertinentes y las
   fuentes curadas de la especie. Debe diferenciar observación, correlación e hipótesis; se abstiene
   cuando no haya evidencia suficiente, reciente o coherente.
5. La autonomía queda limitada a una ruta validada y con operador. Ante obstáculo, dato de seguridad
   inválido o pérdida de control, la respuesta inicial es parar, registrar y avisar. Reanudar o
   ejecutar una maniobra alternativa exige ensayo físico y aprobación de D5/D6.

## Consecuencias y evidencia pendiente

- Deben seleccionarse los sensores reales, su ubicación, interfaz, alimentación, calibración,
  precisión útil y plan de mantenimiento antes de que sus valores generen alertas.
- Se necesitan fichas y fuentes revisadas de las especies reales, además de un conjunto de imágenes
  con negativos para evaluar la clasificación visual.
- La detección de obstáculos no prueba navegación libre ni evita todos los peligros. La distancia de
  parada, cobertura de sensores y recuperación deben medirse con el vehículo real y corte físico.

## Reversión

Si un sensor, visión o recuperación de obstáculos no supera su validación, la función afectada se
declara no disponible: se mantienen fotos y datos manuales, y el robot queda inmóvil o se limita a
la etapa de ensayo autorizada.
