"""
Interfaces (Contratos) para la aplicación.
Dependency Inversion Principle (DIP): Las clases de alto nivel dependen de abstracciones.
Interface Segregation Principle (ISP): Interfaces pequeñas y específicas.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass
class TranscriptionResult:
    """Resultado de una transcripción."""
    text: str
    latency_ms: float
    segments: list[dict]


@dataclass
class VADResult:
    """Resultado de detección de voz."""
    is_speech: bool


@runtime_checkable
class ITranscriber(Protocol):
    """
    Interfaz para servicios de transcripción.
    Permite intercambiar Whisper por otro motor de transcripción.
    """
    
    def transcribe(self, audio_bytes: bytes) -> TranscriptionResult:
        """Transcribe audio a texto."""
        ...


@runtime_checkable
class IVoiceActivityDetector(Protocol):
    """
    Interfaz para detectores de actividad de voz.
    Permite intercambiar WebRTC VAD por otro detector.
    """
    
    def is_speech(self, frame: bytes, sample_rate: int) -> bool:
        """Detecta si el frame contiene voz."""
        ...


class IAudioProcessor(ABC):
    """
    Interfaz para procesadores de audio.
    Open/Closed Principle (OCP): Abierto para extensión, cerrado para modificación.
    """
    
    @abstractmethod
    def process_frame(self, frame: bytes) -> bool:
        """Procesa un frame y retorna si debe transcribir."""
        pass
    
    @abstractmethod
    def get_buffered_audio(self) -> bytes:
        """Obtiene el audio acumulado para transcribir."""
        pass
    
    @abstractmethod
    def reset(self) -> None:
        """Reinicia el estado del procesador."""
        pass


class IAudioSessionFactory(ABC):
    """Fábrica para crear sesiones de audio."""
    
    @abstractmethod
    def create_session(self, source_id: int) -> "IAudioSession":
        """Crea una nueva sesión de audio."""
        pass


class IAudioSession(ABC):
    """Interfaz para sesiones de audio."""
    
    @property
    @abstractmethod
    def source_name(self) -> str:
        """Nombre de la fuente de audio."""
        pass
    
    @abstractmethod
    def add_audio(self, pcm_data: bytes) -> None:
        """Agrega audio al buffer."""
        pass
    
    @abstractmethod
    def get_frames(self) -> list[bytes]:
        """Obtiene frames del buffer."""
        pass
    
    @abstractmethod
    def process_frame(self, frame: bytes, is_speech: bool) -> tuple[bool, bytes | None]:
        """
        Procesa un frame y retorna si hay audio listo para transcribir.
        Returns: (should_transcribe, audio_bytes)
        """
        pass
