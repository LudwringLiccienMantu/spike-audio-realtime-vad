"""
Configuración centralizada de la aplicación.
Single Responsibility Principle (SRP): Esta clase solo maneja configuración.
"""
from dataclasses import dataclass, field
from typing import Literal
import os
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class AudioConfig:
    """Configuración de audio."""
    sample_rate: int = 16000
    frame_duration_ms: int = 20
    
    @property
    def frame_size(self) -> int:
        return int(self.sample_rate * self.frame_duration_ms / 1000)
    
    @property
    def bytes_per_frame(self) -> int:
        return self.frame_size * 2  # 16-bit PCM


@dataclass(frozen=True)
class VADConfig:
    """Configuración del Voice Activity Detector."""
    mode: int = 2  # 0=menos estricto, 3=más estricto
    min_voice_frames: int = 4
    initial_silence_threshold: int = 12
    min_silence_threshold: int = 8
    max_silence_threshold: int = 20


@dataclass(frozen=True)
class TranscriberConfig:
    """Configuración del transcriptor."""
    model_name: str = "base"
    device: Literal["cpu", "cuda", "auto"] = "cpu"
    compute_type: str = "int8"
    language: str = "es"
    beam_size: int = 1


@dataclass(frozen=True)
class ServerConfig:
    """Configuración del servidor."""
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = field(default_factory=lambda: ["*"])


@dataclass
class AppConfig:
    """Configuración global de la aplicación."""
    audio: AudioConfig = field(default_factory=AudioConfig)
    vad: VADConfig = field(default_factory=VADConfig)
    transcriber: TranscriberConfig = field(default_factory=TranscriberConfig)
    server: ServerConfig = field(default_factory=ServerConfig)
    
    @classmethod
    def from_env(cls) -> "AppConfig":
        """Carga configuración desde variables de entorno."""
        return cls(
            audio=AudioConfig(
                sample_rate=int(os.getenv("AUDIO_SAMPLE_RATE", "16000")),
                frame_duration_ms=int(os.getenv("AUDIO_FRAME_DURATION_MS", "20")),
            ),
            vad=VADConfig(
                mode=int(os.getenv("VAD_MODE", "2")),
            ),
            transcriber=TranscriberConfig(
                model_name=os.getenv("WHISPER_MODEL", "base"),
                device=os.getenv("WHISPER_DEVICE", "cpu"),
                compute_type=os.getenv("WHISPER_COMPUTE_TYPE", "int8"),
                language=os.getenv("WHISPER_LANGUAGE", "es"),
            ),
            server=ServerConfig(
                host=os.getenv("SERVER_HOST", "0.0.0.0"),
                port=int(os.getenv("SERVER_PORT", "8000")),
            ),
        )


# Instancia global de configuración
config = AppConfig.from_env()
