# 06 — Potencia, temperatura y dimensiones

**Sin cifras de diseño todavía:** no se han leído etiquetas de fuente/batería ni la revisión física de
la HAT. Los valores de una caja o de otra revisión no certifican este conjunto.

## Mapa funcional por modo de prueba (no es un esquema eléctrico)

Una sola ruta de alimentación por modo (lámina 08):

```text
MODO A · D2–D4 (Pi sola, sin actuación)
Fuente USB-C de la Pi (etiqueta pendiente, Q4)
└── Raspberry Pi 5 16 GB
    ├── cámara CSI (conectar sin tensión; cable por verificar, Q5)
    ├── ventilador/refrigeración (pendiente, Q6)
    └── USB/red/periféricos (comparten el límite de corriente USB)
Robot HAT: desmontada (D2 es sin HAT); montarla exige el esquema de la revisión real (Q1).

MODO B · D5, solo tras cerrar D1 (ruta según el manual de la revisión real, Q1)
Batería del kit (química y protección pendientes, Q3)
└── Robot HAT (V4/V5 sin identificar)
    ├── actuadores: motores y servos (rama que el corte físico desenergiza, Q8)
    ├── ultrasonido / grises
    └── ¿Pi desde la HAT?: sin negociación USB-PD → límite USB por verificar
```

Este dibujo indica funciones, no cableado eléctrico ni fuentes en paralelo. Hay dos casos distintos
que no deben confundirse: alimentar la Pi por su USB-C mientras otra ruta alimenta la HAT/header, y
usar/cargar la HAT por su propio puerto USB-C. No conectar la Pi por USB-C y HAT/header a la vez sin
esquema explícito de la revisión identificada. El puerto USB-C de la HAT solo se usa según el manual
exacto de esa placa. La documentación de PiCar-X y de revisiones Robot HAT no es uniforme en
tensiones: **no seleccionar batería, cargador ni cableado hasta identificar SKU/revisión y confirmar
el manual aplicable**. Diferenciar corriente lógica, picos de motor, batería y conversión; medir
después de identificar la placa.

Discrepancias entre fuentes oficiales (fichas consultadas el 27-10-2026: [Robot HAT V4](https://docs.sunfounder.com/projects/robot-hat-v4/en/latest/robot_hat_v4/features.html),
[Robot HAT V5](https://docs.sunfounder.com/projects/robot-hat-v4/en/latest/robot_hat_v5/features.html)). Son datos de fuente, **no** de
nuestro equipo; se aplican solo tras identificar la revisión (Q1):
- La página del Robot HAT en la documentación de PiCar-X habla de una entrada de 7–12 V; las fichas V4 y V5 hablan de una batería de 6,0–8,4 V.
- La FAQ de PiCar-X indica carga a 5 V/2 A; la ficha V5, entrada de 5 V/3 A.
- Según las fichas: V4, entrada USB-C 5 V/2 A y salida 5 V/3 A; V5, entrada 5 V/3 A, carga 7,4 V/1,5 A y salida 5 V/5 A.
- Alimentada por el header, la Pi 5 no negocia USB-PD. El límite USB que aplique queda por verificar en banco.

La documentación del kit solo describe la carga del pack a través de la HAT. Hasta decidir un cargador
externo compatible o un procedimiento supervisado (ADR-D1-001, Q3), no se carga el pack.

## Dominios térmicos independientes

| Zona | Evidencia/telemetría prevista | Límite actual |
|---|---|---|
| SoC Raspberry Pi | Temperatura y estado de limitación que exponga el sistema (limitación progresiva en torno a 80–85 °C según Raspberry Pi; ver ADR-D1-001) | No representa temperatura de HAT, batería o motores. |
| Robot HAT/reguladores | Identificación e inspección; medición externa solo con método definido | No hay lectura confirmada ni límite de la revisión real. |
| Batería/cables | Etiqueta, protección, inspección y medida externa aprobada | Química, límites y ubicación pendientes. |
| Motores/servos | Carga y temperatura externa en ensayo D5 | No inferir de la lectura del SoC. |
| Cámara y cable | Inspección y temperatura externa en carga sostenida | Sin dato; módulo sin identificar (Q5). |
| Ambiente del invernadero | Sensor ambiental propio, protegido del sol y del calor de la Pi | La ficha de Pi 5 da 0–70 °C de ambiente de operación; no es el umbral de otros componentes. |

La protección/limitación térmica del SoC no es un objetivo de operación ni un umbral seguro para
otros componentes. El paro de actuación debe ocurrir por mecanismo validado antes de depender de
registro o notificación.

## Verificación térmica

- Confirmar si la Pi tiene Active Cooler/disipador y si la HAT/chasis deja instalarlo y respirar.
- Medir temperatura del SoC y observar fan/limitación durante captura/visión/app/RAG de carga prevista.
- Revisar HAT/reguladores, batería, motores y cables por separado; la CPU no informa temperatura de ellos.
- Cualquier limitación térmica, subtensión, olor, deformación, reinicio o ventilador bloqueado termina el ensayo.

## Medidas físicas que faltan

| Medir | Para qué sirve |
|---|---|
| Largo/ancho/alto del chasis montado y giro completo | Ancho de pasillo y zonas de parada |
| Altura de cámara y rango de inclinación | Encuadre de plantas y QR desde cada estación |
| Holgura Pi-HAT-ventilador-cables | Enfriamiento y prevención de corto/interferencia |
| Ancho de pasillos, macetas, esquinas y puertas | Ruta y separación segura |
| Bordes, desniveles, agua/mangueras y suelos | Exclusión o protección física |
| Distancia de frenado a cada velocidad candidata, en suelo seco (mojado: solo tras evaluar la protección frente al agua del montaje) | Limitar velocidad/umbral después de prueba, no por intuición |
| Tope por tramo (tiempo o distancia) | Parada enclavada si no se detecta la estación (04) |

## Lista de evidencia D1

Fotos legibles de ambas caras/serigrafía HAT (incluido si tiene botón ZERO y cuántos puertos de motor:
indicios de revisión que hay que contrastar con el manual, no pruebas), etiqueta de pack y cargador (sin publicar números de
serie), conectores, módulo de cámara y ambos extremos del cable, revisión Pi y refrigeración; inventario
pieza a pieza; identificación del firmware por documentación o etiqueta (la lectura en placa exige una sesión de banco definida por ADR, con motores y servos desconectados); esquema de alimentación/
corte; datos del recinto. Mantener serie/credenciales fuera del repositorio. No conectar/desconectar
cámara con el sistema energizado.
