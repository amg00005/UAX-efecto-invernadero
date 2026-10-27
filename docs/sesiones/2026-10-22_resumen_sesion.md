# Resumen de Sesión: Preparación y Arquitectura del Proyecto PiCar-X Invernadero

**Fecha:** 22 de octubre de 2026

> *Registro histórico. Sus recomendaciones de instalar el SDK o mover el coche quedan supeditadas a las puertas de `docs/CONTEXTO_Y_PUERTAS.md` (movimiento bloqueado).*
**Hardware Base:** SunFounder PiCar-X, Raspberry Pi 5 (16 GB), Tarjeta Kingston 64 GB, Fuente USB-C.
**Objetivo del Proyecto:** Crear un inspector de plantas autónomo que navegue por un invernadero, identifique ejemplares, tome fotografías y permita consultas inteligentes basadas en el historial (mediante RAG) a través de una aplicación web local. Todo programado en Python, sin usar ROS.

---

## 1. Descarga y Grabación del Sistema Operativo

Partimos de un ordenador portátil Windows con la tarjeta microSD de 64 GB conectada.
*   **Sistema Operativo Elegido:** Raspberry Pi OS (64-bit) con escritorio, basado en Debian Trixie (`2026-10-06-raspios-trixie-arm64.img.xz`).
*   **Software de Grabación:** Rufus versión 4.15 (`rufus-4.15.exe`).

### Pasos de Grabación en Rufus:
1.  Abrir Rufus.
2.  En **Dispositivo**, seleccionar la tarjeta microSD (asegurándose de que es la unidad correcta, por ejemplo la unidad `D:` donde estaba el antiguo Ubuntu).
3.  En **Selección de arranque**, seleccionar el archivo de imagen `.img.xz` descargado.
4.  Pulsar **Empezar** (elegir *modo de imagen de disco/DD* si se solicita) y aceptar la advertencia de borrado de datos.
5.  Al finalizar, ignorar y **cancelar** cualquier mensaje emergente de Windows solicitando formatear la unidad.
6.  Cerrar Rufus y expulsar la microSD de forma segura desde Windows.

---

## 2. Inserción Física y Primer Arranque

Para realizar una configuración limpia y aislar problemas, este primer arranque se hace **solo con la placa base de la Raspberry Pi**, sin instalar todavía la placa Robot HAT ni los motores.

1.  **Inserción:** Colocar la microSD en la ranura de la parte inferior de la Raspberry Pi 5 (contactos dorados apuntando hacia la placa verde). Empujar suavemente hasta hacer tope.
2.  **Periféricos:** Conectar el monitor mediante el cable micro-HDMI, y enchufar el teclado y el ratón por USB.
3.  **Alimentación:** Conectar el cargador USB-C a la corriente para iniciar el sistema.

### Configuración del Sistema (Asistente Gráfico en el Monitor):
1.  Configurar idioma, región (España/Madrid) y teclado español.
2.  Conectarse a la red Wi-Fi local.
3.  Crear una cuenta de **usuario y contraseña** propios (no se asumen usuarios por defecto).
4.  **Paso Crítico:** Ir al menú principal > *Preferences* > *Control Centre* > *Interfaces* y **habilitar SSH**.

---

## 3. Configuración del Entorno de Desarrollo Remoto

Para evitar programar desde el monitor conectado al coche y poder trabajar cómodamente desde el ordenador portátil:

1.  Abrir **PowerShell** en Windows.
2.  Verificar la conexión a la placa ejecutando: `ssh TU_USUARIO@TU_NOMBRE_DE_EQUIPO.local` (o usando la IP asignada a la Raspberry Pi).
3.  Instalar **Visual Studio Code** en el portátil.
4.  Instalar la extensión **Remote - SSH** en VS Code.
5.  Conectar VS Code a la Raspberry Pi mediante la extensión para editar los archivos directamente sobre el hardware del robot, aprovechando la interfaz de Windows.

---

## 4. Arquitectura de Software y Etapas de Desarrollo

El núcleo del proyecto es construir una aplicación inteligente capaz de asociar datos fotográficos a plantas específicas sin mezclar información. Se desarrollará por capas:

*   **Capa 1: Control Mecánico y Navegación.** 
    Creación del entorno virtual en Python e instalación de las bibliotecas oficiales de SunFounder (`robot-hat`, `picar-x`). Programación de las rutas para que el coche se mueva y se detenga frente a las estaciones de las plantas.
*   **Capa 2: Visión Artificial e Identificación.** 
    Uso de la cámara frontal (ej. con OpenCV) para leer e identificar etiquetas (como "PL-003"). Si la etiqueta se reconoce, se toma y guarda la foto; si no es legible, la visita queda guardada como "pendiente de revisión".
*   **Capa 3: Backend y Base de Datos Local.** 
    Creación de una API (por ejemplo, con FastAPI) y una base de datos local en la Raspberry para mantener los expedientes separados de cada planta. Guardará la cronología de visitas, fotografías, podas y riegos.
*   **Capa 4: Interfaz Web (Aplicación de Invernadero).** 
    Desarrollo de un panel web accesible en el navegador de la red local. Contendrá: Vista General, Fichas individuales, Cronología y un Comparador de imágenes.
*   **Capa 5: Motor RAG (Consultas Inteligentes).** 
    Integración del procesamiento de lenguaje natural. Combinará los datos almacenados (mediciones, eventos) con documentos y protocolos de cultivo. Responderá a preguntas como "¿Qué ha cambiado en PL-003 desde la semana pasada?", citando fuentes precisas, abriendo fotos relacionadas y advirtiendo si faltan datos en el historial (sin emitir falsos diagnósticos automáticos).