"""
Gestor de sesiones de audio.
Single Responsibility Principle (SRP): Solo gestiona múltiples sesiones.
"""
from ..config import AudioConfig, VADConfig
from .session import AudioSession
from .sources import AudioSource


class AudioSessionManager:
    """
    Gestiona múltiples sesiones de audio por fuente.
    Actúa como Factory para crear sesiones.
    """
    
    def __init__(
        self,
        audio_config: AudioConfig | None = None,
        vad_config: VADConfig | None = None
    ):
        """
        Inicializa el gestor de sesiones.
        
        Args:
            audio_config: Configuración de audio compartida.
            vad_config: Configuración del VAD compartida.
        """
        self._audio_config = audio_config or AudioConfig()
        self._vad_config = vad_config or VADConfig()
        self._sessions: dict[int, AudioSession] = {}
        
        # Pre-crear sesiones para las fuentes conocidas
        self._initialize_default_sessions()
    
    def _initialize_default_sessions(self) -> None:
        """Inicializa sesiones para las fuentes de audio predefinidas."""
        for source in AudioSource:
            self._sessions[source] = self._create_session(source)
    
    def _create_session(self, source_id: int) -> AudioSession:
        """
        Crea una nueva sesión de audio.
        
        Args:
            source_id: Identificador de la fuente.
            
        Returns:
            Nueva instancia de AudioSession.
        """
        return AudioSession(
            source_id=source_id,
            audio_config=self._audio_config,
            vad_config=self._vad_config
        )
    
    def get_session(self, source_id: int) -> AudioSession:
        """
        Obtiene la sesión para una fuente de audio.
        
        Args:
            source_id: Identificador de la fuente.
            
        Returns:
            AudioSession para la fuente especificada.
            Si no existe, retorna la sesión MIXED.
        """
        if source_id not in self._sessions:
            return self._sessions[AudioSource.MIXED]
        return self._sessions[source_id]
    
    def reset_all(self) -> None:
        """Reinicia todas las sesiones."""
        for session in self._sessions.values():
            session.reset()
