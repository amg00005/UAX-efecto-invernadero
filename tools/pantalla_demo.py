"""Pantalla local de solo lectura para mostrar la sesión del reto."""
from __future__ import annotations

import argparse
import hmac
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


CSP = "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; style-src 'self' 'unsafe-inline'"
PAGE = """<!doctype html><meta charset=utf-8><title>Demo H4</title><style>body{font:20px sans-serif;margin:2rem}pre{white-space:pre-wrap}</style><h1>Demo H4</h1><pre id=estado>Cargando…</pre><script>fetch('/api/estado'+location.search).then(r=>r.json()).then(x=>document.querySelector('#estado').textContent=JSON.stringify(x,null,2));</script>"""


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError): return {}


def _payload(data: Path) -> dict:
    state, map_data = _read(data / "robot_estado.json"), _read(data / "robot_mapa.json")
    incidents = []
    for path in (data / "incidencias.jsonl", data / "incidencias_app.jsonl"):
        if path.is_file(): incidents += sum(([_read_line(line) for line in path.read_text(encoding="utf-8").splitlines()]), [])
    return {"state": state, "map": map_data, "incidents": [_incident_public(item) for item in incidents[:200]], "photos_enabled": False}


def _read_line(line: str) -> list[dict]:
    try:
        item = json.loads(line); return [item] if isinstance(item, dict) else []
    except json.JSONDecodeError: return []


def _incident_public(item: dict) -> dict:
    allowed = ("incident_id", "status", "category", "zone", "assignees", "created_at", "updated_at")
    return {key: item[key] for key in allowed if key in item}


def make_server(data: Path, *, token: str, port: int = 8093) -> ThreadingHTTPServer:
    if not token or port in {8090, 8091}: raise ValueError("token o puerto no válido")
    class Handler(BaseHTTPRequestHandler):
        def _authorized(self) -> bool:
            query = parse_qs(urlsplit(self.path).query); return hmac.compare_digest(query.get("token", [""])[0], token)
        def do_GET(self) -> None:
            if not self._authorized(): self.send_response(401); self.end_headers(); return
            body = json.dumps(_payload(data), ensure_ascii=False).encode() if self.path.startswith("/api/estado") else PAGE.encode()
            self.send_response(200); self.send_header("Content-Type", "application/json" if self.path.startswith("/api/") else "text/html; charset=utf-8"); self.send_header("Content-Security-Policy", CSP); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        def log_message(self, *_: object) -> None: pass
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--datos", type=Path, default=Path("datos")); parser.add_argument("--token", required=True); parser.add_argument("--puerto", type=int, default=8093)
    args = parser.parse_args(); server = make_server(args.datos, token=args.token, port=args.puerto)
    print(f"Pantalla demo local en 127.0.0.1:{server.server_port}")
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
    return 0


if __name__ == "__main__": raise SystemExit(main())
