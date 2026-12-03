"""Editor local de zonas: solo escucha en 127.0.0.1 y no toca el robot."""
from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from robotica.zones import parse_zone_map

HOST = "127.0.0.1"
MAX_BODY = 64 * 1024

PAGE = """<!doctype html><meta charset=utf-8><title>Editor de zonas</title>
<style>canvas{border:1px solid #333}textarea{width:100%;height:14em}</style>
<h1>Editor de zonas</h1><p>El JSON se valida antes de guardar. Arrastra rectángulos en el plano y revisa avisos.</p>
<canvas id=p width=600 height=400></canvas><textarea id=j></textarea><button onclick=save()>Guardar</button><pre id=o></pre>
<script>
async function load(){let r=await fetch('/api/zonas');j.value=JSON.stringify(await r.json(),null,2);draw()} 
function draw(){let c=p.getContext('2d'),d=JSON.parse(j.value);c.clearRect(0,0,600,400);for(let z of d.zonas){let x=z.x_cm[0]*6,y=z.y_cm[0]*4,w=(z.x_cm[1]-z.x_cm[0])*6,h=(z.y_cm[1]-z.y_cm[0])*4;c.strokeRect(x,y,w,h);c.fillText(z.nombre,x+4,y+14)}}
async function save(){let r=await fetch('/api/zonas',{method:'POST',body:j.value});o.textContent=await r.text();draw()} load();
</script>"""


def _overlap(left: dict, right: dict) -> bool:
    return max(left["x_cm"][0], right["x_cm"][0]) < min(left["x_cm"][1], right["x_cm"][1]) and max(left["y_cm"][0], right["y_cm"][0]) < min(left["y_cm"][1], right["y_cm"][1])


def layout_warnings(data: object) -> tuple[str, ...]:
    """Valida el formato real y resume solapes/huecos por área total."""
    zone_map = parse_zone_map(data)
    zones = list(zone_map.to_dict()["zonas"])
    warnings = [f"SOLAPE:{a['id']}:{b['id']}" for index, a in enumerate(zones) for b in zones[index + 1:] if _overlap(a, b)]
    area = sum((z["x_cm"][1] - z["x_cm"][0]) * (z["y_cm"][1] - z["y_cm"][0]) for z in zones)
    if area < zone_map.width_cm * zone_map.height_cm:
        warnings.append("HUECO: la suma de zonas no cubre todo el plano")
    return tuple(warnings)


def save_zones(path: Path, data: object) -> tuple[str, ...]:
    warnings = layout_warnings(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return warnings


def make_handler(path: Path):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status: int, body: str) -> None:
            raw = body.encode("utf-8"); self.send_response(status)
            self.send_header("Content-Type", "text/plain; charset=utf-8"); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)

        def do_GET(self) -> None:
            if self.path == "/": self._send(200, PAGE)
            elif self.path == "/api/zonas": self._send(200, path.read_text(encoding="utf-8"))
            else: self._send(404, "no encontrado")

        def do_POST(self) -> None:
            if self.path != "/api/zonas": self._send(404, "no encontrado"); return
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= MAX_BODY: self._send(413, "cuerpo inválido"); return
            try: warnings = save_zones(path, json.loads(self.rfile.read(size).decode("utf-8")))
            except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as error: self._send(400, str(error)); return
            self._send(200, "OK\n" + "\n".join(warnings))

        def log_message(self, *_: object) -> None: pass
    return Handler


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--zonas", type=Path, default=Path("config/zonas.json")); parser.add_argument("--puerto", type=int, default=8092)
    args = parser.parse_args(); parse_zone_map(json.loads(args.zonas.read_text(encoding="utf-8")))
    server = ThreadingHTTPServer((HOST, args.puerto), make_handler(args.zonas))
    print(f"Editor local en http://{HOST}:{server.server_port}")
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
    return 0


if __name__ == "__main__": raise SystemExit(main())
