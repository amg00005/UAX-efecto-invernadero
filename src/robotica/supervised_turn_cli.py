"""Entrada opt-in para calibrar un pulso de giro sobre suelo despejado."""

from __future__ import annotations

import argparse
from datetime import timedelta
import json
import sys
import time
from typing import Sequence

from robotica.robot_hat_motion_backend import RobotHatV4MotionBackend
from robotica.supervised_turn import SupervisedTurnLimits, execute_supervised_turn


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="supervised_turn.sh",
        description="Pulso breve y supervisado para calibrar un giro; no decide ni esquiva automáticamente.",
    )
    parser.add_argument("--direccion", required=True, choices=("LEFT", "RIGHT"))
    parser.add_argument("--cableado-verificado", action="store_true")
    parser.add_argument("--zona-despejada-confirmada", action="store_true")
    parser.add_argument("--interruptor-hat-accesible", action="store_true")
    parser.add_argument("--giro-fisico-supervisado", action="store_true")
    parser.add_argument("--entiendo-limites-d6", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    confirmations = (
        args.cableado_verificado, args.zona_despejada_confirmada,
        args.interruptor_hat_accesible, args.giro_fisico_supervisado,
        args.entiendo_limites_d6,
    )
    if not all(confirmations):
        print(json.dumps({"outcome": "ERROR", "reason": "SUPERVISED_PHYSICAL_CONFIRMATION_REQUIRED"}))
        return 2
    result = execute_supervised_turn(
        backend=RobotHatV4MotionBackend(), direction=args.direccion,
        limits=SupervisedTurnLimits(0.10, timedelta(milliseconds=200)), wait=time.sleep,
    )
    print(json.dumps({
        "tool": "supervised_turn", "direction": result.direction,
        "speed_fraction": 0.10, "duration_ms": 200,
        "outcome": result.outcome.value, "reason": result.reason,
        "notice": "Pulso de calibración; no acredita ángulo, esquiva autónoma ni corte físico.",
    }, ensure_ascii=False))
    return 0 if result.outcome.value == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())

