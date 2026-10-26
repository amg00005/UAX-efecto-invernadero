# 06 — Potencia, temperatura y dimensiones

**Sin cifras de diseño todavía:** no se han leído etiquetas de fuente/batería ni la revisión física de
la HAT. Los valores de una caja o de otra revisión no certifican este conjunto.

## Mapa funcional (no es un esquema eléctrico)

```text
Fuente de banco / batería (modelo, química y protección: pendiente)
├── Raspberry Pi 5 16 GB (vía autorizada por esquema real: pendiente)
│   ├── cámara CSI y procesamiento de imagen
│   ├── ventilador/refrigeración
│   ├── sensores ambientales (por comprar)
│   └── USB/red/periféricos
└── Robot HAT, revisión/firmware pendiente
    ├── controlador y lógica de sensores
    ├── servo pan/tilt + dirección
    ├── motor izquierdo y derecho
    └── ultrasonido / módulo de grises
```

Este dibujo indica funciones, no cableado eléctrico ni fuentes en paralelo. Hay dos casos distintos
que no deben confundirse: alimentar la Pi por su USB-C mientras otra ruta alimenta la HAT/header, y
usar/cargar la HAT por su propio puerto USB-C. No conectar la Pi por USB-C y HAT/header a la vez sin
esquema explícito de la revisión identificada. El puerto USB-C de la HAT solo se usa según el manual
exacto de esa placa. La documentación de PiCar-X y de revisiones Robot HAT no es uniforme en
tensiones: **no seleccionar batería, cargador ni cableado hasta identificar SKU/revisión y confirmar
el manual aplicable**. Diferenciar corriente lógica, picos de motor, batería y conversión; medir
después de identificar la placa.

## Dominios térmicos independientes

| Zona | Evidencia/telemetría prevista | Límite actual |
|---|---|---|
| SoC Raspberry Pi | Temperatura y estado de limitación que exponga el sistema | No representa temperatura de HAT, batería o motores. |
| Robot HAT/reguladores | Identificación e inspección; medición externa solo con método definido | No hay lectura confirmada ni límite de la revisión real. |
| Batería/cables | Etiqueta, protección, inspección y medida externa aprobada | Química, límites y ubicación pendientes. |
| Motores/servos | Carga y temperatura externa en ensayo D5 | No inferir de la lectura del SoC. |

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
| Distancia de frenado a cada velocidad candidata | Limitar velocidad/umbral después de prueba, no por intuición |

## Lista de evidencia D1

Fotos legibles de ambas caras/serigrafía HAT, etiqueta de pack y cargador (sin publicar números de
serie), conectores, módulo de cámara y ambos extremos del cable, revisión Pi y refrigeración; inventario
pieza a pieza; identificación del firmware mediante procedimiento oficial; esquema de alimentación/
corte; datos del recinto. Mantener serie/credenciales fuera del repositorio. No conectar/desconectar
cámara con el sistema energizado.
