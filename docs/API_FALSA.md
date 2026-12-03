# API falsa local

`tools/api_falsa.py` permite probar el cliente de informe externo sin red, sin
proveedor y sin credenciales reales. Usa HTTP solo en `127.0.0.1` por lo que es
compatible con la validación local de `external_client.py`.

```powershell
python tools/api_falsa.py --host 127.0.0.1 --port 0 --modo siempre-residuo --semilla 7
```

La primera línea muestra la `base_url`. Configure el cliente con esa dirección
y con nombres de variables de entorno, sin documentar ni guardar sus valores:
`UAX_API_PROVIDER`, `UAX_API_URL`, `UAX_API_MODEL`, `UAX_API_KEY`,
`UAX_API_TIMEOUT_S`, `UAX_API_MAX_TOKENS`, `UAX_API_REASONING_EFFORT` y
`UAX_API_JSON_MODE`.

Soporta las rutas que acepta el cliente: OpenAI-compatible en
`/v1/chat/completions` y Anthropic en `/v1/messages`. Las respuestas de éxito
contienen exclusivamente este JSON dentro del campo de texto esperado:

```json
{"es_residuo": true, "categoria": "residuo_prueba", "suelo_seguro": true,
 "motivo": "respuesta sintética de prueba", "confianza": 0.8}
```

El contrato experimental H4 no coincide aún con el informe textual histórico de
`external_client.py`; por eso esta utilidad prueba transporte, tiempos y errores,
no una integración de informe de producción.

Modos: `siempre-residuo`, `nunca`, `aleatorio`, `lento`, `error500`,
`json-roto` y `timeout`. `--semilla` hace reproducible `aleatorio`; los
retardos de los dos últimos modos se ajustan con `--retardo-s` y
`--timeout-retardo-s`.

El servidor no almacena imágenes ni el cuerpo de la petición. Mantiene en
memoria, y opcionalmente escribe con `--registro RUTA`, solo método, ruta,
tamaño de cuerpo y SHA-256 del cuerpo. Elige la ruta de registro explícitamente;
no se escribe nada por defecto.
