# Modelo v2 de la IA local (MobileNetV2 INT8)

Receta para entrenar, evaluar y desplegar el modelo v2 sin romper el v1. La IA solo
decide OK/INCIDENCIA (umbral 0,7, regla sin cambios); nunca mueve el robot.

**Flujo principal:** [models/README.md](../models/README.md) (`scripts/reentrenar_modelo.sh`,
`tools/elegir_umbral.py`, `scripts/instalar_modelo.sh` con vuelta atrás). Esta página lo
complementa con la captura por zonas, la división sin fugas de fondo y el criterio de
aceptación v1 frente a v2 (`tools/comparar_modelos.py`). La comprobación de `metadata.json`
al cargar el modelo (SHA y orden de clases) es compatible con `instalar_modelo.sh`, que copia
`model.tflite`, `labels.txt` y `metadata.json` juntos.

## 0. Hasta tener el v2: referencia de suelo limpio (12-dic)

La **referencia de suelo** es opcional y se combina con el modelo. Antes del intento,
`sh scripts/referencia_suelo.sh --pan-pin P0 --tilt-pin P2 --camara-verificada` hace unas 20 fotos de la
bahía limpia. En la misión se añade `--referencia-suelo datos/referencia_suelo`. El umbral admitido
es 3–4. Si el cálculo supera 4 se descarta la captura y se revisan luz, encuadre y objetos.
Un residuo con confianza ≥0,90 conserva INCIDENCIA aunque el suelo coincida. Se conservan
los errores del modelo. Ambos límites son provisionales. El 4 queda por debajo de 4,28
en los recortes de abajo. Ninguno está validado con el montaje del reto.

Validar con imágenes distintas de las de referencia, etiquetadas antes de consultar la IA.
Desde la raíz y con el Python del modelo, ajustar las rutas a la sesión.

```sh
python3 tools/validar_modelo_escenas.py --referencia datos/verdad.csv --imagenes datos/validacion_real --modelo-dir models/actual --referencia-suelo datos/referencia_suelo --salida datos/validacion_combinada
```

Revisar el informe aunque el proceso termine con código 0. Comparar falsos OK del modelo,
introducidos y corregidos, falsas incidencias y fallos técnicos. La evaluación es por imagen.
Repetir en misión para comprobar el voto conjunto. Con la referencia activada, un fallo al
puntuar el suelo conserva cualquier error previo del modelo o registra una incidencia técnica.
La salida local no puede declarar la escena limpia en ese caso.

El 12-dic se probó solo la referencia con recortes de moqueta del vídeo H3 del 30-nov.

| Caso | Resultado |
|---|---|
| Suelo limpio | 8 de 8 OK. La peor puntuación fue 1,47, con umbral 3,0 |
| Botella de plástico transparente, robot, cinta | 9 de 9 INCIDENCIA. La mejor puntuación fue 4,28 |
| Luz ±10 % | Sigue OK |
| Luz +20 % | Puede dar INCIDENCIA, que es el lado seguro |

No detecta un objeto liso del mismo color que el suelo.

**Paso a paso del v2 cuando la Pi funcione** (detalle en las secciones siguientes):
1. Fotos con la Pi, con la misma inclinación de cámara que en la misión: `capture_dataset.sh` por zonas (§1).
2. Entrenar en el portátil (§2): `sh scripts/reentrenar_modelo.sh` (flujo de `models/README.md`).
3. Instalar lado a lado (§3) y comparar v1 frente a v2 con las mismas fotos de `validacion_real` (§4–§5).
4. Solo si pasa §5, cambiar `--modelo-dir`. La referencia de suelo se puede seguir usando con el v2.

## 1. Datos: zonas, no fotos sueltas

Unas **10 zonas** de suelo distintas (`z01`…`z10`). Clases: `sin_residuo`, `metal`,
`plastico`, `carton_papel`. Robot DETENIDO y sin personas en el encuadre.

```
# suelo limpio de la zona 3
sh scripts/capture_dataset.sh --clase sin_residuo --grupo z03 --n 20 --pausa 3
# objeto 12 (una lata) en la zona 3
sh scripts/capture_dataset.sh --clase metal --grupo z03-o12 --n 15 --pausa 3
```

Convención del grupo (`tools/dataset_split.py`): `zNN` o `zNN-oMM` -> grupo `zNN`.
**Toda la zona** (todas sus clases) va a train, a val o a test: el modelo no puede
memorizar un fondo en train y reconocerlo en test. Los nombres antiguos
(`suelo-01`…) se siguen agrupando por clase, como antes. Si una clase se queda sin
fotos en val o test, el entrenamiento se detiene: captura más zonas.

**`validacion_real/` (zonas reservadas)**: elige 2 zonas (p. ej. `z09`, `z10`) que
NUNCA entren en `dataset/` y captúralas aparte:

```
sh scripts/capture_dataset.sh --clase plastico --grupo z09-o01 --n 10 --dataset validacion_real
```

Inventario y huella del dataset (falla si hay fotos de origen desconocido):

```
python3 tools/dataset_manifest.py --dataset dataset --salida datos/manifiesto
```

## 2. Entrenar (portátil)

```
pip install -r tools/requirements-train.txt
python tools/train_mobilenet.py --dataset dataset --salida models_out --semilla 42 \
    --epocas 12 --epocas-afinado 5 --int8
```

El redimensionado es el de la Pi (`vision_model.load_rgb_resized`, Pillow
BILINEAR con antialias) en el entrenamiento, el dataset representativo INT8 y la
evaluación de cada `.tflite`. Salida: `model.tflite`, `model_int8.tflite`,
`labels.txt`, `metadata.json` (clases, SHA-256 de cada `.tflite`, métricas, partición).

## 3. Despliegue lado a lado

```
models/v1/  model.tflite  labels.txt  metadata.json   # el actual (sin metadata.json: solo aviso)
models/v2/  model.tflite  labels.txt  metadata.json   # model.tflite = model_int8.tflite renombrado
```

Al cargar, si existe `metadata.json`, el SHA-256 de `model.tflite` debe ser el de
alguno de sus `archivos` y `clases` debe ser igual (y en el mismo orden) que
`labels.txt`. Si no: INCIDENCIA `MODEL_HASH_MISMATCH` o `LABELS_INVALID`, nunca OK.

## 4. Evaluar v1 contra v2 (mismas fotos, misma máquina)

```
sh scripts/evaluate_real_photos.sh --fotos validacion_real --modelo models/v1 --salida datos/eval_v1
sh scripts/evaluate_real_photos.sh --fotos validacion_real --modelo models/v2 --salida datos/eval_v2
python3 tools/comparar_modelos.py --v1 datos/eval_v1/evaluacion.json --v2 datos/eval_v2/evaluacion.json
```

`evaluacion.json` incluye por foto `latency_ms` (preprocesado + inferencia) y
`total_ms` (validación + brillo + inferencia).

## 5. Aceptación (fijada antes de evaluar; `comparar_modelos.py` falla cerrado)

- **0 falsos OK** de v2 en `validacion_real`.
- Acierto de la decisión de v2 **>= v1** y **>= 80 %** en los fondos nuevos.
- Latencia **p95 de v2 <= v1**.

Código 0 = ACEPTADO, 1 = RECHAZADO, 2 = sin veredicto (fotos distintas, mismo
modelo o métricas ausentes). Sin ACEPTADO, v2 no se usa en misión.

## 6. Uso y vuelta atrás

```
sh scripts/mission.sh ... --modelo-dir models/v2     # v2 aceptado
sh scripts/mission.sh ... --modelo-dir models/v1     # vuelta atrás inmediata, sin reentrenar
```

`scripts/busqueda.sh` acepta el mismo `--modelo-dir`. No se borra `models/v1`.
