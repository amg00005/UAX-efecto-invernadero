| ensayo | ronda | tipo | persona | outcome | elapsed_s | stop_source | local_decision | local_category | local_latency_ms | api_state | api_latency_ms | api_riesgo | station_hold_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 1 | banco | Lorenzo | EXITED_BEFORE_START | - | PANEL | UNKNOWN | - | - | NOT_REQUESTED | - | - | - |
| 0 | 1 | banco | Lorenzo | ROUTE_COMPLETED | 8.09 | - | INCIDENCIA | - | 141.933 | NOT_REQUESTED | - | - | - |
| 0 | 1 | banco | Lorenzo | STOPPED:PANEL | 7.65 | PANEL | UNKNOWN | - | - | NOT_REQUESTED | - | - | - |
| 0 | 1 | banco | Lorenzo | ROUTE_COMPLETED | 8.08 | - | INCIDENCIA | - | 102.566 | NOT_REQUESTED | - | - | - |
| - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| 0 | 1 | banco | Lorenzo | EXITED_BEFORE_START | - | OPERATOR_SIGNAL | UNKNOWN | - | - | NOT_REQUESTED | - | - | - |
| 0 | 1 | banco | Lorenzo | STOPPED:LINK_LOST | 4.84 | LINK_LOST | UNKNOWN | - | - | NOT_REQUESTED | - | - | - |
| 1 | 1 | suelo | Lorenzo | STOPPED:PANEL | 13.61 | PANEL | UNKNOWN | - | - | NOT_REQUESTED | - | - | - |
| 1 | 1 | suelo | Lorenzo | EXITED_BEFORE_START | - | OPERATOR_SIGNAL | UNKNOWN | - | - | NOT_REQUESTED | - | - | - |
| 1 | 1 | suelo | Lorenzo | EXITED_BEFORE_START | - | KEYBOARD | UNKNOWN | - | - | NOT_REQUESTED | - | - | - |
| 1 | 1 | suelo | Lorenzo | EXITED_BEFORE_START | - | PANEL | UNKNOWN | - | - | NOT_REQUESTED | - | - | - |
| 1 | 1 | suelo | Lorenzo | EXITED_BEFORE_START | - | OPERATOR_SIGNAL | UNKNOWN | - | - | NOT_REQUESTED | - | - | - |
| 1 | 1 | suelo | Lorenzo | EXITED_BEFORE_START | - | OPERATOR_SIGNAL | UNKNOWN | - | - | NOT_REQUESTED | - | - | - |
| 1 | 1 | suelo | Lorenzo | ROUTE_COMPLETED | 20.07 | - | OK | sin_residuo | 147.469 | AVAILABLE | 1869.483 | bajo | - |
| 1 | 2 | suelo | Lorenzo | ROUTE_COMPLETED | 20.1 | - | INCIDENCIA | - | 92.078 | AVAILABLE | 1573.889 | bajo | - |
| 1 | 3 | suelo | Lorenzo | ROUTE_COMPLETED | 20.02 | - | INCIDENCIA | carton_papel | 104.253 | AVAILABLE | 1637.974 | bajo | - |
| 2 | 1 | suelo | Lorenzo | STOPPED:PANEL | 30.13 | PANEL | INCIDENCIA | - | 113.154 | AVAILABLE | 1386.102 | bajo | - |
| 2 | 1 | suelo | Lorenzo | ROUTE_COMPLETED | 23.76 | - | INCIDENCIA | vidrio | 115.895 | AVAILABLE | 2061.167 | medio | 3.03 |
| 2 | 1 | suelo | Lorenzo | EXITED_BEFORE_START | - | OPERATOR_SIGNAL | UNKNOWN | - | - | NOT_REQUESTED | - | - | - |

- Ensayos: 17 (19 rondas)
- Éxitos (ROUTE_COMPLETED/MISSION_COMPLETE): 6 de 19
- Duración elapsed_s: media 15.635 / mín 4.84 / máx 30.13 (n=10)
- Latencia IA local (ms): media 116.764 / mín 92.078 / máx 147.469 (n=7)
- Latencia API (ms): media 1705.723 / mín 1386.102 / máx 2061.167 (n=5)

Nota: los ensayos de la tarde (16:30–17:40) no figuran en esta tabla, porque sus registros aún no están empaquetados. Ver la sección «Tarde» de [`README.md`](README.md).
