"""
Implementación del VAD usando WebRTC.
Single Responsibility Principle (SRP): Solo se encarga de detectar voz.
"""
import webrtcvad

from ..config import VADConfig
from ..logger import get_logger

logger = get_logger("vad")


class WebRTCVoiceDetector:
    """
    Detector de actividad de voz basado en WebRTC VAD.
    Implementa IVoiceActivityDetector de forma implícita (duck typing).
    """
    
    def __init__(self, config: VADConfig | None = None):
        """
        Inicializa el detector de voz.
        
        Args:
            config: Configuración del VAD. Si es None, usa valores por defecto.
        """
        if config is None:
            config = VADConfig()
        
        self._config = config
        self._vad = webrtcvad.Vad()
        self._vad.set_mode(config.mode)
        logger.info(f"VAD inicializado con modo {config.mode}")
    
    @property
    def mode(self) -> int:
        """Modo de sensibilidad del VAD."""
        return self._config.mode
    
    def is_speech(self, frame: bytes, sample_rate: int) -> bool:
        """
        Detecta si el frame contiene voz.
        
        Args:
            frame: Frame de audio PCM.
            sample_rate: Tasa de muestreo del audio.
            
        Returns:
            True si se detecta voz, False en caso contrario.
        """
        return self._vad.is_speech(frame, sample_rate)
