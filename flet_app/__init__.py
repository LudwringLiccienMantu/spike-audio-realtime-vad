"""
Paquete de la aplicación Flet para transcripción en tiempo real.

Este paquete contiene:
- main.py: Aplicación principal simplificada
- app.py: Aplicación completa con todos los componentes
- ui_components.py: Componentes de UI reutilizables
- websocket_manager.py: Gestor de conexión WebSocket
- audio_capture.py: Gestor de captura de audio
"""

from .ui_components import (
    Header,
    Footer,
    StatusBar,
    CaptureButton,
    AudioSourceSelector,
    TranscriptionSection,
    TranscriptEntry,
    TranscriptionLog,
    ThemeColors,
)

from .websocket_manager import (
    WebSocketManager,
    WebSocketConfig,
    ConnectionStatus,
)

from .audio_capture import (
    AudioCaptureManager,
    MockAudioCaptureManager,
    AudioSource,
    AudioConfig,
    get_audio_manager,
)

__all__ = [
    # UI Components
    "Header",
    "Footer",
    "StatusBar",
    "CaptureButton",
    "AudioSourceSelector",
    "TranscriptionSection",
    "TranscriptEntry",
    "TranscriptionLog",
    "ThemeColors",
    # WebSocket
    "WebSocketManager",
    "WebSocketConfig",
    "ConnectionStatus",
    # Audio
    "AudioCaptureManager",
    "MockAudioCaptureManager",
    "AudioSource",
    "AudioConfig",
    "get_audio_manager",
]
