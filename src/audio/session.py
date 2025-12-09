"""
Sesión de audio para manejar el buffer y estado de cada fuente.
Single Responsibility Principle (SRP): Solo maneja el buffering de audio.
"""
from ..config import AudioConfig, VADConfig
from .sources import get_source_name


class AudioSession:
    """
    Maneja el buffer y estado de una sesión de audio.
    Implementa IAudioSession de forma implícita.
    """
    
    def __init__(
        self,
        source_id: int,
        audio_config: AudioConfig | None = None,
        vad_config: VADConfig | None = None
    ):
        """
        Inicializa una sesión de audio.
        
        Args:
            source_id: Identificador de la fuente de audio.
            audio_config: Configuración de audio.
            vad_config: Configuración del VAD.
        """
        if audio_config is None:
            audio_config = AudioConfig()
        if vad_config is None:
            vad_config = VADConfig()
        
        self._source_id = source_id
        self._source_name = get_source_name(source_id)
        self._audio_config = audio_config
        self._vad_config = vad_config
        
        # Buffers
        self._buffer = bytearray()
        self._voice_buffer = bytearray()
        
        # Estado del VAD
        self._silence_frames = 0
        self._voice_frames = 0
        self._dynamic_threshold = vad_config.initial_silence_threshold
    
    @property
    def source_id(self) -> int:
        """Identificador de la fuente."""
        return self._source_id
    
    @property
    def source_name(self) -> str:
        """Nombre de la fuente de audio."""
        return self._source_name
    
    def add_audio(self, pcm_data: bytes) -> None:
        """
        Agrega audio al buffer.
        
        Args:
            pcm_data: Datos de audio PCM.
        """
        self._buffer.extend(pcm_data)
    
    def get_frames(self) -> list[bytes]:
        """
        Extrae frames del buffer.
        
        Returns:
            Lista de frames de audio.
        """
        frames = []
        bytes_per_frame = self._audio_config.bytes_per_frame
        
        while len(self._buffer) >= bytes_per_frame:
            frame = bytes(self._buffer[:bytes_per_frame])
            self._buffer = self._buffer[bytes_per_frame:]
            frames.append(frame)
        
        return frames
    
    def process_frame(self, frame: bytes, is_speech: bool) -> tuple[bool, bytes | None]:
        """
        Procesa un frame de audio según el estado del VAD.
        
        Args:
            frame: Frame de audio.
            is_speech: Si el frame contiene voz.
            
        Returns:
            Tupla (should_transcribe, audio_bytes).
            audio_bytes es None si no hay audio para transcribir.
        """
        if is_speech:
            self._voice_frames += 1
            self._silence_frames = 0
            self._dynamic_threshold = max(
                self._vad_config.min_silence_threshold,
                self._dynamic_threshold - 1
            )
            self._voice_buffer.extend(frame)
        else:
            self._silence_frames += 1
            self._dynamic_threshold = min(
                self._vad_config.max_silence_threshold,
                self._dynamic_threshold + 1
            )
            # Agregar frames de silencio para contexto si hay voz acumulada
            if self._voice_frames > 0:
                self._voice_buffer.extend(frame)
        
        # Verificar si hay suficiente silencio para transcribir
        should_transcribe = (
            self._silence_frames >= self._dynamic_threshold and
            self._voice_frames > self._vad_config.min_voice_frames
        )
        
        if should_transcribe:
            audio_bytes = bytes(self._voice_buffer)
            self._reset_buffers()
            return True, audio_bytes if audio_bytes else None
        
        return False, None
    
    def _reset_buffers(self) -> None:
        """Reinicia los buffers y contadores."""
        self._voice_buffer = bytearray()
        self._voice_frames = 0
        self._silence_frames = 0
    
    def reset(self) -> None:
        """Reinicia completamente la sesión."""
        self._buffer = bytearray()
        self._reset_buffers()
        self._dynamic_threshold = self._vad_config.initial_silence_threshold
