# Modelos de la IA local (H3)

Esta carpeta contiene el modelo que se ejecuta en la Raspberry Pi. Git ignora todo
su contenido salvo este README (`.gitignore`): los `.tflite` y los datasets no se
suben al repositorio.

## Archivos esperados en la Pi

```
robot/models/model.tflite   # MobileNetV2 exportado (float32 o INT8)
robot/models/labels.txt     # una etiqueta por línea: ok e incidencia, en el orden del entrenamiento
robot/models/metadata.json  # opcional: fecha, métricas, normalización, SHA-256
```

## Copiar el modelo desde el portátil

`tools/train_mobilenet.py` genera `model.tflite` (float32) y, con `--int8`,
`model_int8.tflite`. Copia el elegido con el nombre `model.tflite`:

```
scp models_out/model.tflite models_out/labels.txt models_out/metadata.json \
    <usuario>@<ip-de-la-pi>:robot/models/
# para INT8: scp models_out/model_int8.tflite <usuario>@<ip-de-la-pi>:robot/models/model.tflite
```

## Verificar la integridad (SHA-256)

En el portátil y en la Pi, los dos hashes deben coincidir con el de `metadata.json`:

```
sha256sum models/model.tflite        # Pi / Linux
certutil -hashfile model.tflite SHA256   # Windows
```

`scripts/infer_image.sh` imprime también el SHA-256 del modelo cargado.

## Normas

- No se suben datasets ni fotos con personas (ni caras) a Git, Drive ni a ningún sitio.
- El modelo funciona sin Internet: no se descarga nada al ejecutarlo.
- Si falta el modelo o `labels.txt`, la inferencia devuelve INCIDENCIA (motivo
  `MODEL_MISSING`) y el robot se queda detenido.
