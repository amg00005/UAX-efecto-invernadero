# Modelos de la IA local (inspección de residuos)

Esta carpeta contiene el modelo que se ejecuta en la Raspberry Pi. Git ignora todo
su contenido salvo este README (`.gitignore`): los `.tflite` y los datasets no se
suben al repositorio.

## Archivos esperados en la Pi

```
robot/models/actual/model.tflite   # MobileNetV2 exportado (float32 o INT8)
robot/models/actual/labels.txt     # una clase por línea, en el orden del entrenamiento (ver Clases)
robot/models/actual/metadata.json  # opcional: fecha, métricas, normalización, SHA-256
```

## Clases

Orden fijo: `sin_residuo`, `carton_papel`, `plastico`, `metal`, `vidrio`, `organico`,
`textil`, `otros_residuos`. `labels.txt` puede ser cualquier subconjunto de ellas con
al menos 2 clases; una etiqueta desconocida da `LABELS_INVALID`.

- Ganadora `sin_residuo` con confianza >= umbral: **OK**.
- Ganadora otra clase con confianza >= umbral: **INCIDENCIA**, motivo `WASTE_DETECTED`, con `category`.
- Confianza baja: **INCIDENCIA**, motivo `LOW_CONFIDENCE` (`category` es solo informativa).
- Un modelo sin `sin_residuo` (v0 solo de materiales) es válido pero **nunca puede dar OK**
  (`can_report_ok` = false): úsalo solo para pruebas. Un modelo antiguo con etiquetas exactas
  `ok`/`incidencia` sigue funcionando.
- `sin_residuo` no existe en RealWaste: solo sale de fotos propias.

## Preparar datos y entrenar (portátil)

```
pip install -r tools/requirements-train.txt
python tools/prepare_realwaste.py --origen <carpeta_RealWaste> --destino dataset
# fotos propias (en la Pi): python -m robotica.dataset_capture --clase sin_residuo --grupo suelo-01 --n 30
python tools/train_mobilenet.py --dataset dataset --salida models_out --epocas 12 --epocas-afinado 5 --int8
```

RealWaste (CC BY 4.0): Single, S., Iranmanesh, S., Raad, R. (2023). RealWaste. UCI Machine
Learning Repository. https://doi.org/10.24432/C5SS4G. Vegetation se excluye (podría confundirse
con plantas vivas). Las fotos de RealWaste no se parecen a la vista de la cámara a ~10 cm:
valida con fotos propias de objetos nuevos. La división es por grupo (`--grupo` al capturar).
`metadata.json` guarda las métricas del Keras y de cada `.tflite` sobre el test.

## Copiar el modelo desde el portátil

`tools/train_mobilenet.py` genera `model.tflite` (float32) y, con `--int8`,
`model_int8.tflite`. Copia el elegido con el nombre `model.tflite`:

```
scp models_out/model.tflite models_out/labels.txt models_out/metadata.json \
    <usuario>@<ip-de-la-pi>:robot/models/actual/
# para INT8: scp models_out/model_int8.tflite <usuario>@<ip-de-la-pi>:robot/models/actual/model.tflite
```

## Verificar la integridad (SHA-256)

En el portátil y en la Pi, los dos hashes deben coincidir con el de `metadata.json`:

```
sha256sum models/actual/model.tflite        # Pi / Linux
certutil -hashfile model.tflite SHA256   # Windows
```

`scripts/infer_image.sh` imprime también el SHA-256 del modelo cargado.

## Normas

- No se suben datasets ni fotos con personas (ni caras) a Git, Drive ni a ningún sitio.
- El modelo funciona sin Internet: no se descarga nada al ejecutarlo.
- Si falta el modelo o `labels.txt`, la inferencia devuelve INCIDENCIA (motivo
  `MODEL_MISSING`) y el robot se queda detenido.
