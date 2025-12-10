# Aplicación Flet - Transcripción en Tiempo Real

Esta es una versión en **Flet** de la aplicación de transcripción de audio en tiempo real, que replica la funcionalidad del frontend HTML/CSS/JavaScript original.

## Estructura

```
flet_app/
├── __init__.py           # Exportaciones del paquete
├── main.py               # Aplicación simplificada (standalone)
├── app.py                # Aplicación completa con módulos
├── ui_components.py      # Componentes de UI reutilizables
├── websocket_manager.py  # Gestor de conexión WebSocket
├── audio_capture.py      # Gestor de captura de audio
└── requirements.txt      # Dependencias
```

## Instalación

```bash
# Crear entorno virtual (opcional)
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# o
.venv\Scripts\activate     # Windows

# Instalar dependencias
pip install -r flet_app/requirements.txt
```

## Ejecución

### Versión simplificada (main.py)
```bash
python flet_app/main.py
```

### Versión completa con módulos (app.py)
```bash
cd flet_app
python app.py
```

### Ejecutar como aplicación web
```bash
flet run flet_app/main.py --web
```

### Ejecutar como aplicación de escritorio
```bash
flet run flet_app/main.py
```

## Características

### UI Components
- **Header**: Título de la aplicación
- **StatusBar**: Barra de estado con colores dinámicos
- **AudioSourceSelector**: Selector de fuente de audio
- **CaptureButton**: Botón de inicio/parada de captura
- **TranscriptionSection**: Sección de transcripciones con scroll
- **TranscriptEntry**: Entrada individual de transcripción
- **Footer**: Pie de página

### WebSocket Manager
- Conexión automática al servidor
- Reconexión automática con backoff
- Manejo de estados de conexión
- Envío de datos binarios y JSON

### Audio Capture
- Captura de audio del micrófono
- Soporte para múltiples fuentes (con sounddevice)
- Mock manager para pruebas sin hardware

## Configuración

### Cambiar URL del servidor WebSocket
```python
from websocket_manager import WebSocketConfig

config = WebSocketConfig(
    url="ws://tu-servidor:8000/ws/audio",
    max_reconnect_attempts=5,
)
```

### Cambiar configuración de audio
```python
from audio_capture import AudioConfig

config = AudioConfig(
    sample_rate=16000,
    channels=1,
    blocksize=1024,
)
```

## Comparación con Frontend Original

| Componente HTML/CSS/JS | Componente Flet |
|------------------------|-----------------|
| `index.html` | `main.py` / `app.py` |
| `styles.css` | `ui_components.py` |
| `app.js` | `app.py` |
| `websocket-manager.js` | `websocket_manager.py` |
| `audio-capture.js` | `audio_capture.py` |
| `ui-manager.js` | `ui_components.py` |

## Requisitos del Sistema

- Python 3.8+
- Para captura de audio real: sounddevice + PortAudio
  - Linux: `sudo apt install libportaudio2`
  - macOS: `brew install portaudio`
  - Windows: Instalado automáticamente con sounddevice

## Notas

1. **Captura de audio del sistema**: La captura de audio del sistema (loopback) es más compleja y depende del sistema operativo. En la versión web original, esto se logra con `getDisplayMedia()`, pero en una aplicación de escritorio requiere configuración específica de cada SO.

2. **Permisos**: La aplicación de escritorio necesita permisos de acceso al micrófono del sistema operativo.

3. **Servidor**: Asegúrate de que el servidor WebSocket (`server.py`) esté corriendo antes de iniciar la aplicación Flet.
