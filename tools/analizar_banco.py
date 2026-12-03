"""Analiza telemetría JSONL de seguridad sin actuar sobre el robot."""
from __future__ import annotations
import argparse
import json
from pathlib import Path


def load_events(path: Path) -> list[dict]:
    events = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict) and isinstance(item.get("t"), (int, float)):
            events.append(item)
    return sorted(events, key=lambda item: item["t"])


def analyse(events: list[dict]) -> dict:
    missing = _missing_fields(events); reverse_start = None; reverse_spans = []; unsafe = []; stops = []; recoveries = helps = 0
    for item in events:
        action, speed, cliff = item.get("action"), item.get("speed"), item.get("cliff")
        if action == "RETROCEDER" and float(speed or 0) > 0 and reverse_start is None: reverse_start = item["t"]
        if reverse_start is not None and (action != "RETROCEDER" or float(speed or 0) <= 0):
            reverse_spans.append((reverse_start, item["t"])); reverse_start = None
        if action in {"AVANZAR", "GIRAR"} and float(speed or 0) > 0 and cliff: unsafe.append(item["t"])
        if "stop_requested_at" in item and "stop_applied_at" in item: stops.append(item["stop_applied_at"] - item["stop_requested_at"])
        recoveries += int(item.get("recovery", False)); helps += int(item.get("help_requested", False))
    if reverse_start is not None and events: reverse_spans.append((reverse_start, events[-1]["t"]))
    durations = [round(end - start, 3) for start, end in reverse_spans]
    window_total = _max_reverse_window(reverse_spans)
    passed = max(durations, default=0) <= 1 and window_total <= 3 and not unsafe
    critical_missing = _critical_missing(events)
    verdict = "NO PASA" if not passed else ("INCOMPLETO" if critical_missing else "PASA")
    return {"veredicto": verdict, "retrocesos_s": durations,
            "retroceso_max_40s": window_total, "movimientos_con_precipicio": unsafe,
            "latencias_parada_s": stops, "recuperaciones": recoveries, "ayudas": helps,
            "campos_faltantes": sorted(missing)}


def _critical_missing(events: list[dict]) -> set[str]:
    """Campos sin los que no se puede afirmar que la prueba pase."""
    if not events: return {"eventos"}
    missing = {key for key in ("action", "speed", "cliff") if any(key not in event for event in events)}
    missing |= {key for key in ("stop_requested_at", "stop_applied_at") if not any(key in event for event in events)}
    return missing


def _missing_fields(events: list[dict]) -> set[str]:
    expected = {"action", "speed", "cliff", "stop_requested_at", "stop_applied_at", "recovery", "help_requested"}
    return {key for key in expected if any(key not in event for event in events)}


def _max_reverse_window(spans: list[tuple[float, float]]) -> float:
    totals = []
    for start, _ in spans:
        total = sum(max(0.0, min(end, start + 40) - max(begin, start)) for begin, end in spans)
        totals.append(total)
    return round(max(totals, default=0.0), 3)


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("telemetria", type=Path); parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args(); result = analyse(load_events(args.telemetria)); args.salida.write_text(json.dumps(result, indent=2), encoding="utf-8"); print(result["veredicto"]); return 0
if __name__ == "__main__": raise SystemExit(main())
