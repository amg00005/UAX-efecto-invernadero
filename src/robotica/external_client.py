"""Cliente HTTPS genérico que envía la foto y la distancia a un modelo externo y registra la respuesta.

Cumple la prueba de API del reto: una llamada real con la imagen de la cámara y
una consulta de texto con la distancia medida; se registran respuesta y latencia
y se distinguen los fallos (TIMEOUT, HTTP_<código>, NETWORK_ERROR,
INVALID_RESPONSE). Soporta dos formatos: ``openai`` (``/chat/completions``,
válido también para Azure/Gemini compatibles, OpenRouter, Ollama o vLLM) y
``anthropic`` (``/messages``).

Seguridad: el informe es solo texto para que lo lea una persona. NADA de este
módulo se conecta al movimiento: ni la máquina de estados ni los actuadores lo
importan, y una respuesta que no sea un informe válido se descarta. La clave
solo se lee de variables de entorno, no se imprime, no se registra y se oculta
en los fragmentos de respuesta guardados. No se siguen redirecciones (para no
reenviar la clave a otro host). Solo biblioteca estándar.

Variables: UAX_API_PROVIDER, UAX_API_URL (opcional), UAX_API_MODEL,
UAX_API_KEY, UAX_API_TIMEOUT_S (opcional, 0.01 a 30 s).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Mapping
from urllib.parse import urlparse

from robotica.contracts import ObservationQuality, SensorObservation
from robotica.external_report import ExternalReport, ExternalReportRequest, build_report_request, parse_report
from robotica.sensor_ids import ULTRASONIC_FRONT

PROVIDERS = ("openai", "anthropic")
DEFAULT_BASE_URLS = {
    "openai": "https://api.openai.com/v1",
    "anthropic": "https://api.anthropic.com/v1",
}
ANTHROPIC_VERSION = "2023-06-01"
MIN_TIMEOUT_S = 0.01
MAX_TIMEOUT_S = 30.0
DEFAULT_TIMEOUT_S = 10.0
MAX_RESPONSE_BYTES = 1024 * 1024
MAX_EXCERPT_CHARS = 300
LOCAL_HOSTS = ("localhost", "127.0.0.1")
DEFAULT_LOG_PATH = "datos/informes_api.jsonl"
STATE_AVAILABLE = "AVAILABLE"
STATE_UNAVAILABLE = "UNAVAILABLE"
MISSING_CONFIG_MESSAGE = "API no configurada: define UAX_API_PROVIDER, UAX_API_MODEL y UAX_API_KEY"
_ENV_NAMES = ("UAX_API_PROVIDER", "UAX_API_URL", "UAX_API_MODEL", "UAX_API_KEY", "UAX_API_TIMEOUT_S")


@dataclass(frozen=True)
class ApiConfig:
    provider: str  # "openai" | "anthropic"
    base_url: str
    model: str
    api_key: str = field(repr=False)
    timeout_s: float = DEFAULT_TIMEOUT_S
    max_tokens: int = 400


@dataclass(frozen=True)
class ApiCallResult:
    state: str  # "AVAILABLE" | "UNAVAILABLE"
    reason: str  # "OK", "TIMEOUT", "HTTP_<código>", "NETWORK_ERROR", "INVALID_RESPONSE"
    latency_ms: float
    report: ExternalReport | None = None
    raw_excerpt: str | None = None

    def to_dict(self) -> dict:
        """Datos registrables: sin clave ni imagen."""
        return {
            "state": self.state,
            "reason": self.reason,
            "latency_ms": round(self.latency_ms, 1),
            "report": None if self.report is None else {
                "observacion": self.report.observacion,
                "riesgo": self.report.riesgo,
                "recomendacion": self.report.recomendacion,
            },
            "raw_excerpt": self.raw_excerpt,
        }


def _valid_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        host = parsed.hostname
        parsed.port  # noqa: B018 - valida el puerto
    except ValueError:
        return False
    if not host or parsed.username or parsed.password:
        return False
    return parsed.scheme == "https" or (parsed.scheme == "http" and host in LOCAL_HOSTS)


def _parse_timeout(raw: str) -> float:
    try:
        value = float(raw)
    except ValueError:
        raise ValueError("UAX_API_TIMEOUT_S debe ser un número") from None
    if not math.isfinite(value) or not MIN_TIMEOUT_S <= value <= MAX_TIMEOUT_S:
        raise ValueError(f"UAX_API_TIMEOUT_S debe estar entre {MIN_TIMEOUT_S} y {MAX_TIMEOUT_S}")
    return value


def load_api_config(environ: Mapping[str, str] = os.environ) -> ApiConfig | None:
    """Lee la configuración del entorno: None si no hay nada; ValueError (sin la clave) si es inválida."""
    values = {name: (environ.get(name) or "").strip() for name in _ENV_NAMES}
    if not any(values.values()):
        return None
    missing = [n for n in ("UAX_API_PROVIDER", "UAX_API_MODEL", "UAX_API_KEY") if not values[n]]
    if missing:
        raise ValueError("configuración de API incompleta: falta " + ", ".join(missing))
    provider = values["UAX_API_PROVIDER"].lower()
    if provider not in PROVIDERS:
        raise ValueError(f"UAX_API_PROVIDER debe ser uno de: {', '.join(PROVIDERS)}")
    base_url = (values["UAX_API_URL"] or DEFAULT_BASE_URLS[provider]).rstrip("/")
    if not _valid_url(base_url):
        raise ValueError("UAX_API_URL debe ser https:// (http solo para localhost o 127.0.0.1) y sin credenciales")
    timeout_s = _parse_timeout(values["UAX_API_TIMEOUT_S"]) if values["UAX_API_TIMEOUT_S"] else DEFAULT_TIMEOUT_S
    return ApiConfig(provider=provider, base_url=base_url, model=values["UAX_API_MODEL"],
                     api_key=values["UAX_API_KEY"], timeout_s=timeout_s)


def _build_http_request(request: ExternalReportRequest, config: ApiConfig) -> urllib.request.Request:
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if config.provider == "openai":
        url = f"{config.base_url}/chat/completions"
        headers["Authorization"] = f"Bearer {config.api_key}"
        data_url = f"data:{request.media_type};base64,{request.image_base64}"
        body = {
            "model": config.model,
            "max_tokens": config.max_tokens,
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": request.prompt},
                {"type": "image_url", "image_url": {"url": data_url}},
            ]}],
        }
    else:
        url = f"{config.base_url}/messages"
        headers["x-api-key"] = config.api_key
        headers["anthropic-version"] = ANTHROPIC_VERSION
        body = {
            "model": config.model,
            "max_tokens": config.max_tokens,
            "messages": [{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": request.media_type,
                                              "data": request.image_base64}},
                {"type": "text", "text": request.prompt},
            ]}],
        }
    return urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")


def _extract_text(provider: str, payload: object) -> str | None:
    if not isinstance(payload, dict):
        return None
    if provider == "openai":
        choices = payload.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            return None
        message = choices[0].get("message")
        content = message.get("content") if isinstance(message, dict) else None
        return content if isinstance(content, str) else None
    blocks = payload.get("content")
    if not isinstance(blocks, list):
        return None
    texts = [b.get("text") for b in blocks if isinstance(b, dict) and b.get("type") == "text"]
    if not texts or not all(isinstance(t, str) for t in texts):
        return None
    return "".join(texts)


# Formatos habituales de clave o cabecera que un proxy podría devolver en un error.
_SECRET_PATTERN = re.compile(r"(?i)(bearer\s+|x-api-key\W+|sk-)[A-Za-z0-9._\-]{6,}")
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


def _excerpt(text: str, api_key: str) -> str:
    cleaned = text.replace(api_key, "***") if api_key else text
    cleaned = _SECRET_PATTERN.sub(lambda m: m.group(1) + "***", cleaned)
    return _CONTROL_CHARS.sub(" ", cleaned)[:MAX_EXCERPT_CHARS]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # noqa: D102
        return None


def _default_opener(http_request, timeout):
    # Sin proxies del entorno (HTTPS_PROXY): la clave va directa al proveedor.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)
    return opener.open(http_request, timeout=timeout)


def _is_timeout(error: BaseException) -> bool:
    if isinstance(error, (socket.timeout, TimeoutError)):
        return True
    return isinstance(error, urllib.error.URLError) and isinstance(error.reason, (socket.timeout, TimeoutError))


def _read_limited(response) -> bytes:
    return response.read(MAX_RESPONSE_BYTES + 1)


def send_report(request: ExternalReportRequest, config: ApiConfig, *, opener=None,
                clock: Callable[[], float] = time.monotonic) -> ApiCallResult:
    """Envía la consulta y devuelve el resultado; nunca lanza excepciones."""
    open_url = opener or _default_opener
    start = clock()

    def done(state: str, reason: str, report=None, excerpt=None) -> ApiCallResult:
        return ApiCallResult(state, reason, max(0.0, (clock() - start) * 1000.0), report, excerpt)

    def fail(reason: str, excerpt: str | None = None) -> ApiCallResult:
        return done(STATE_UNAVAILABLE, reason, None, excerpt)

    try:
        http_request = _build_http_request(request, config)
        with open_url(http_request, config.timeout_s) as response:
            raw = _read_limited(response)
    except urllib.error.HTTPError as error:
        try:
            body = error.read(MAX_EXCERPT_CHARS * 4).decode("utf-8", "replace")
        except Exception:  # noqa: BLE001 - el cuerpo del error es opcional
            body = ""
        finally:
            error.close()
        return fail(f"HTTP_{error.code}", _excerpt(body, config.api_key) if body else None)
    except Exception as error:  # noqa: BLE001 - send_report no puede lanzar
        return fail("TIMEOUT" if _is_timeout(error) else "NETWORK_ERROR")

    if len(raw) > MAX_RESPONSE_BYTES:
        return fail("INVALID_RESPONSE", "respuesta mayor de 1 MB")
    text_raw = raw.decode("utf-8", "replace")
    try:
        text = _extract_text(config.provider, json.loads(text_raw))
    except (ValueError, RecursionError):
        text = None
    if text is None:
        return fail("INVALID_RESPONSE", _excerpt(text_raw, config.api_key))
    parsed = parse_report(text)
    if not parsed.ok or parsed.report is None:
        return fail("INVALID_RESPONSE", _excerpt(text, config.api_key))
    return done(STATE_AVAILABLE, "OK", parsed.report)


class ApiReportLog:
    """Registro JSON Lines de solo añadir de las llamadas a la API; sin imagen ni clave."""

    def __init__(self, path: str | os.PathLike[str] = DEFAULT_LOG_PATH) -> None:
        self._path = Path(path)

    def record(self, request: ExternalReportRequest, result: ApiCallResult, *, now: datetime,
               provider: str | None = None, model: str | None = None) -> None:
        entry = {"logged_at": now.isoformat(), **request.log_record(), **result.to_dict()}
        if provider is not None:
            entry["provider"] = provider
        if model is not None:
            entry["model"] = model
        self._path.parent.mkdir(parents=True, exist_ok=True)
        # Solo legible por el usuario del robot (en Windows el modo se ignora).
        fd = os.open(self._path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")


def _timeout_arg(raw: str) -> float:
    try:
        return _parse_timeout(raw)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error).replace("UAX_API_TIMEOUT_S", "--timeout-s")) from None


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m robotica.external_client",
                                description="Envía una foto y la distancia al modelo externo y registra el informe.")
    p.add_argument("--foto", required=True, help="ruta de la foto JPEG")
    p.add_argument("--distancia-cm", required=True, type=float, help="distancia medida (cm)")
    p.add_argument("--decision", choices=("OK", "INCIDENCIA"), default="INCIDENCIA")
    p.add_argument("--confianza", type=float, default=0.9)
    p.add_argument("--categoria", default=None, help="clase de residuo del modelo local")
    p.add_argument("--estacion", default="BAHIA-1")
    p.add_argument("--registro", default=DEFAULT_LOG_PATH)
    p.add_argument("--timeout-s", type=_timeout_arg, default=None, help="sustituye UAX_API_TIMEOUT_S")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        config = load_api_config()
    except ValueError as error:
        print(f"Configuración de API inválida: {error}", file=sys.stderr)
        return 2
    if config is None:
        print(MISSING_CONFIG_MESSAGE, file=sys.stderr)
        return 2
    if args.timeout_s is not None:
        config = replace(config, timeout_s=args.timeout_s)

    now = datetime.now(timezone.utc)
    try:
        distance = SensorObservation(ULTRASONIC_FRONT, args.distancia_cm, "cm", now, ObservationQuality.VALID)
    except ValueError as error:
        print(f"Distancia inválida: {error}", file=sys.stderr)
        return 3
    built = build_report_request(
        args.foto, distance=distance, mission_state="INSPECCION", local_decision=args.decision,
        local_confidence=args.confianza, station_id=args.estacion, now=now,
        max_distance_age=timedelta(seconds=5), local_category=args.categoria)
    if not built.ok or built.request is None:
        print(f"No se envía la consulta: {built.reason}", file=sys.stderr)
        return 3

    result = send_report(built.request, config)
    try:
        ApiReportLog(args.registro).record(built.request, result, now=datetime.now(timezone.utc),
                                           provider=config.provider, model=config.model)
    except OSError as error:
        print(f"No se pudo escribir el registro: {type(error).__name__}", file=sys.stderr)
    summary = {"state": result.state, "reason": result.reason, "latency_ms": round(result.latency_ms, 1),
               "report": result.to_dict()["report"]}
    if result.raw_excerpt:
        summary["raw_excerpt"] = result.raw_excerpt
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if result.state == STATE_AVAILABLE else 1


if __name__ == "__main__":
    raise SystemExit(main())
