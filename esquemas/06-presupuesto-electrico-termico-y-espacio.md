# 06 — Potencia, temperatura y dimensiones

**Sin cifras de diseño todavía:** no se han leído etiquetas de fuente/batería ni la revisión física de
la HAT. Los valores de una caja o de otra revisión no certifican este conjunto.

## Árbol de consumidores a documentar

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

Este dibujo indica funciones, no cableado eléctrico ni fuentes en paralelo. No conectar Pi por USB-C
y HAT a la vez hasta tener documentación explícita de la revisión. Diferenciar corriente lógica,
picos de motor, batería y conversión 5 V; medir en puntos definidos tras identificar la placa.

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

Fotos legibles de la serigrafía HAT por ambas caras, etiquetas de fuente/cargador y pack, conectores,
cámara y cable, Pi y refrigeración; inventario pieza a pieza; identificación del firmware; esquema de
alimentación/corte; datos del recinto. Mantener serie/credenciales fuera del repositorio.
