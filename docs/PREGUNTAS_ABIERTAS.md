# Preguntas abiertas (Q1–Q21)

Documento vivo. Origen: la auditoría del 27-10-2026
([evidencia](sesiones/evidencias/2026-10-27-auditoria-esquemas.md)), actualizada con las decisiones
posteriores. Una pregunta se cierra con la evidencia indicada, registrada en `docs/sesiones/` y, si cambia el
diseño, en un ADR. **Ninguna se cierra por suposición.** Los Q abiertos no constituyen por sí solos un
bloqueo global: cada uno afecta solo a las puertas o acciones indicadas en su alcance. Los criterios de puerta
y los bloqueos de seguridad siguen siendo los de
[`CONTEXTO_Y_PUERTAS.md`](CONTEXTO_Y_PUERTAS.md).

| # | Pregunta | Evidencia que la cierra | Alcance que afecta | Estado |
|---|---|---|---|---|
| Q1 | ¿Qué revisión de Robot HAT es (V4x, V44+ o V5)? | Fotos de ambas caras sin alimentar: serigrafía, botón ZERO, micrófono, conector WS2812, número de puertos de motor. Configuración aprobada con esa revisión | D1; identificar la HAT antes de cualquier prueba D5 | Abierta |
| Q2 | ¿Qué firmware lleva el MCU de la HAT? | Documentación o etiqueta en D1. Leerlo en placa exige una sesión de banco definida por ADR, con motores y servos desconectados | Identificación documental en D1; lectura en placa solo en la sesión autorizada | Abierta |
| Q3 | ¿Qué pack, química y celdas trae el kit? ¿Con qué se carga? | Etiqueta del pack y de las celdas; decisión entre cargador externo compatible o procedimiento supervisado (ADR-D1-001) | D1; cualquier prueba que use el pack o cargador | Abierta |
| Q4 | ¿Qué fuente USB-C hay para la Pi? | Etiqueta con perfiles PD; contraste con la recomendación oficial de Raspberry Pi | D1 y D2 antes de alimentar la Pi | Abierta |
| Q5 | ¿Qué cámara y cable hay? ¿Sirven para el conector de 22 pines de la Pi 5? | Fotos del módulo y de ambos extremos del cable; en D4, listado de cámaras en la Pi | Inventario D1 y captura D4 | Abierta |
| Q6 | ¿Hay refrigeración y cabe con la HAT? | Inventario y holgura medida | D1; instalar/verificar antes de alimentar o de cargas sostenidas | Abierta |
| Q7 | ¿Qué hacen motores y servos si Python muere, la Pi se reinicia o se crea el objeto del SDK? | Banco D5 con ruedas elevadas: SIGKILL, reinicio y encendido, con vídeo y analizador lógico | Aceptación D5 antes de permitir movimiento | Abierta |
| Q8 | ¿Qué componente corta la actuación, dónde va y cómo se rearma? | Esquema del corte sobre la revisión real (diseño en D1) y prueba de rearme manual en D5 | Diseño D1; ensayo vigente D5; el punto «Paro físico» de D1 sigue abierto hasta aceptar o rechazar ADR 0006; uso posterior | Abierta |
| Q9 | ¿Qué mecanismo da la caducidad independiente de Python? | Diseño con renovación dinámica e inyección de fallo en banco D5 | Ensayo D5 y cualquier movimiento posterior | Abierta |
| Q10 | ¿Qué realimentación independiente demuestra la inmovilidad? | Método validado en banco. Si no existe, la inmovilidad es `UNKNOWN` y **D6 queda bloqueada** | Cierre D5 para movimiento y D6; sin método validado no hay movimiento | Abierta |
| Q11 | ¿Cómo se detecta una estación? | ADR del método + matriz de lecturas de grises y cámara en parada | Decidir en D0; validar en D5/D6 antes de usar estaciones en una ruta | Abierta |
| Q12 | ¿Cómo son el suelo, la cinta, la luz y el agua reales? | Plano D0 con exclusiones; lecturas de grises por superficie; frenado en suelo **seco**. Suelo mojado bloqueado hasta evaluar la protección frente al agua del montaje real | Plano y exclusiones D0; validación inicial de ruta en seco D6; suelo mojado excluido hasta evaluación | Abierta |
| Q13 | ¿Dónde se ubican el pulsador de parada y el operador en el recinto de D6, y a qué distancia de personas, agua y bordes se trabaja? | Plano medido. El pulsador en sí es Q8 y se prueba en D5 | Planificación del recinto D6; el corte físico se resuelve en Q8/D5 | Abierta |
| Q14 | ¿Quién firma cada puerta? | Nombre y rol en la plantilla de sesión | Firma y cierre de cada puerta; no bloquea por sí sola el trabajo técnico previo | Abierta |
| Q15 | ¿El sensor ambiental va en una estación fija o en el robot? ¿Qué zonas hay? | Decisión D0 y plano de zonas (propuesta de diseño: estación fija por zona) | Decisión de misión D0, inventario D1 y modelo de datos D3 | Abierta |
| Q16 | ¿Qué edad máxima tiene cada variable? | Ficha del sensor + intervalo medido | Reglas de vigencia y alertas D3 | Abierta |
| Q17 | ¿La app solo en localhost o también en la LAN? ¿Con qué roles? | Aceptar o sustituir la propuesta ADR 0005/0007; prueba de acceso sin credenciales → 401 | Configurar y exponer la app D3; el acceso LAN no se habilita sin resolverlo | Abierta |
| Q18 | ¿Qué retención y cuota de fotos en 64 GB? ¿Puede haber personas en las fotos? | MB por foto medidos (benchmark B2); ADR de privacidad | Almacenamiento/privacidad D3; antes de capturar en D4/D6 si personas pueden entrar en el encuadre | Abierta |
| Q19 | ¿Quién confirma la especie y aprueba el corpus? ¿Consultas de varias plantas? ¿Sale algún dato de la LAN? | ADR de RAG y de egreso | Diseño/aceptación de RAG D3; el egreso de datos se resuelve antes de habilitarlo | Abierta |
| Q20 | ¿Qué SKU exacto es la microSD? ¿Tiene la Pi RTC con batería? | Foto de la tarjeta; arranque sin red comparando la hora | Identidad del soporte para el inventario; precisión temporal de eventos D3 si se trabaja sin red; no bloquea el primer arranque D2 | Abierta |
| Q21 | ¿Es compatible el instalador de SunFounder con Trixie? | Solo cuando su puerta lo permita (≥ D5, propuesta ADR 0004): instalación con commit fijado en una SD de prueba, tras la copia D2, con diff de `/boot/firmware` y `pip freeze` | Solo bloquea el uso de ese instalador; D5 requiere una ruta de instalación compatible aprobada, que puede ser otra | Abierta |

Pendiente además: redactar las **cinco preguntas de aceptación del RAG** con su respuesta y evidencia de referencia,
antes de implementar (`esquemas/07`).
