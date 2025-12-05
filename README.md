# Audio Realtime VAD - Transcripción en Tiempo Real

Sistema de transcripción de audio en tiempo real usando VAD (Voice Activity Detection) y Whisper.

## 🏗️ Estructura del Proyecto

```
audio-realtime-vad/
├── server.py                 # Servidor backend FastAPI
├── index.html               # Página principal
├── Makefile                 # Comandos de automatización
├── requirements.txt         # Dependencias Python (si existe)
├── .venv/                   # Entorno virtual Python
└── static/
    ├── css/
    │   └── styles.css       # Estilos de la aplicación
    ├── js/
    │   ├── app.js          # Punto de entrada principal
    │   ├── websocket-manager.js  # Gestión de WebSocket
    │   ├── audio-capture.js      # Captura de audio
    │   └── ui-manager.js         # Gestión de interfaz
    └── worklets/
        └── audio-processor.js    # AudioWorklet para procesamiento
```

## 🚀 Instalación

1. **Crear y activar entorno virtual:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. **Instalar dependencias:**
```bash
pip install uvicorn fastapi websockets numpy webrtcvad faster-whisper
```

## 📝 Uso

### Comandos disponibles (Makefile):

```bash
# Ver ayuda
make help

# Activar entorno virtual manualmente
make activate

# Iniciar solo el backend (puerto 8000)
make backend

# Iniciar solo el frontend (puerto 5500)
make frontend

# Iniciar backend + frontend simultáneamente
make run
```

### Acceso:

- **Frontend:** http://localhost:5500
- **Backend API:** http://localhost:8000
- **WebSocket:** ws://localhost:8000/ws/audio

## 🎯 Características

- ✅ Detección de actividad de voz (VAD)
- ✅ Transcripción en tiempo real con Whisper
- ✅ Reconexión automática de WebSocket
- ✅ Interfaz moderna y responsive
- ✅ Arquitectura modular con ES6 modules
- ✅ AudioWorklet para mejor rendimiento

## 🛠️ Tecnologías

### Backend:
- FastAPI
- Faster-Whisper
- WebRTC VAD
- WebSockets

### Frontend:
- Vanilla JavaScript (ES6 Modules)
- Web Audio API (AudioWorklet)
- WebSocket API
- CSS3 (Variables CSS, Flexbox)

## 📦 Arquitectura

### Backend (server.py):
- Recibe audio PCM de 16kHz vía WebSocket
- Detecta voz usando WebRTC VAD
- Transcribe con Whisper cuando detecta pausa
- Envía transcripción con latencia en ms

### Frontend:
- **app.js**: Coordinador principal
- **websocket-manager.js**: Gestión de conexión WebSocket
- **audio-capture.js**: Captura y envío de audio
- **ui-manager.js**: Actualización de interfaz
- **audio-processor.js**: Worklet para procesamiento de audio

## 🔧 Configuración

### Servidor (server.py):
- Puerto: 8000
- Modelo Whisper: base
- Sample rate: 16kHz
- VAD mode: 2 (moderado)

### Cliente:
- Sample rate: 16kHz
- Buffer size: 4096
- Formato: PCM Int16

## 📄 Licencia

MIT

## 👨‍💻 Desarrollo

Creado con las mejores prácticas de desarrollo web moderno.
