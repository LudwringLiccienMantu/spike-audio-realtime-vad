"""
Contenedor de Inyección de Dependencias.
Centraliza la creación y configuración de todas las dependencias.

Este patrón permite:
- Cambiar implementaciones fácilmente (ej: cambiar Whisper por otro motor)
- Facilitar testing con mocks
- Mantener configuración centralizada
"""
from .config import AppConfig, config as default_config
from .transcribers import FasterWhisperTranscriber
from .vad import WebRTCVoiceDetector
from .audio import AudioSessionManager
from .services import TranscriptionService
from .logger import get_logger

logger = get_logger("container")


class DependencyContainer:
    """
    Contenedor de dependencias de la aplicación.
    
    Implementa el patrón Composition Root para crear
    y configurar todas las dependencias de la aplicación.
    """
    
    def __init__(self, config: AppConfig | None = None):
        """
        Inicializa el contenedor con la configuración dada.
        
        Args:
            config: Configuración de la aplicación. Si es None, usa la configuración por defecto.
        """
        self._config = config or default_config
        self._transcriber: FasterWhisperTranscriber | None = None
        self._vad: WebRTCVoiceDetector | None = None
        self._transcription_service: TranscriptionService | None = None
    
    @property
    def config(self) -> AppConfig:
        """Configuración de la aplicación."""
        return self._config
    
    @property
    def transcriber(self) -> FasterWhisperTranscriber:
        """
        Obtiene el transcriptor (lazy initialization).
        
        Para usar otro transcriptor, crea una subclase y
        sobrescribe esta propiedad.
        """
        if self._transcriber is None:
            logger.info("Inicializando transcriptor...")
            self._transcriber = FasterWhisperTranscriber(self._config.transcriber)
        return self._transcriber
    
    @property
    def vad(self) -> WebRTCVoiceDetector:
        """
        Obtiene el detector de voz (lazy initialization).
        
        Para usar otro VAD, crea una subclase y
        sobrescribe esta propiedad.
        """
        if self._vad is None:
            logger.info("Inicializando VAD...")
            self._vad = WebRTCVoiceDetector(self._config.vad)
        return self._vad
    
    @property
    def transcription_service(self) -> TranscriptionService:
        """Obtiene el servicio de transcripción (lazy initialization)."""
        if self._transcription_service is None:
            self._transcription_service = TranscriptionService(
                transcriber=self.transcriber,
                vad=self.vad,
                sample_rate=self._config.audio.sample_rate
            )
        return self._transcription_service
    
    def create_session_manager(self) -> AudioSessionManager:
        """
        Crea un nuevo gestor de sesiones de audio.
        
        Cada conexión WebSocket debe tener su propio gestor.
        """
        return AudioSessionManager(
            audio_config=self._config.audio,
            vad_config=self._config.vad
        )


# Instancia global del contenedor
container = DependencyContainer()


def get_container() -> DependencyContainer:
    """Obtiene el contenedor de dependencias global."""
    return container


def configure_container(config: AppConfig) -> DependencyContainer:
    """
    Configura el contenedor global con una nueva configuración.
    
    Útil para testing o reconfiguración en tiempo de ejecución.
    """
    global container
    container = DependencyContainer(config)
    return container
