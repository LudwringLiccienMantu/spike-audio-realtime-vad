"""
Servicio de transcripción que orquesta VAD y Transcriptor.
Single Responsibility Principle (SRP): Orquesta la transcripción.
Dependency Inversion Principle (DIP): Depende de abstracciones, no de implementaciones concretas.
"""
import asyncio
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from ..interfaces import TranscriptionResult


@runtime_checkable
class ITranscriber(Protocol):
    """Protocolo para transcriptores."""
    def transcribe(self, audio_bytes: bytes) -> TranscriptionResult: ...


@runtime_checkable
class IVoiceActivityDetector(Protocol):
    """Protocolo para detectores de voz."""
    def is_speech(self, frame: bytes, sample_rate: int) -> bool: ...


@dataclass
class TranscriptionResponse:
    """Respuesta completa de transcripción."""
    text: str
    source: str
    latency_ms: float
    server_ts: float
    segments: list[dict]


class TranscriptionService:
    """
    Servicio de transcripción en tiempo real.
    
    Orquesta el proceso de transcripción utilizando:
    - Un detector de voz (VAD)
    - Un transcriptor (Whisper u otro)
    
    Las dependencias se inyectan en el constructor, permitiendo
    cambiar implementaciones sin modificar esta clase.
    """
    
    # Thread pool compartido para todas las transcripciones
    _executor: ThreadPoolExecutor | None = None
    
    def __init__(
        self,
        transcriber: ITranscriber,
        vad: IVoiceActivityDetector,
        sample_rate: int = 16000
    ):
        """
        Inicializa el servicio de transcripción.
        
        Args:
            transcriber: Implementación del transcriptor.
            vad: Implementación del detector de voz.
            sample_rate: Tasa de muestreo del audio.
        """
        self._transcriber = transcriber
        self._vad = vad
        self._sample_rate = sample_rate
        
        # Inicializar executor si no existe
        if TranscriptionService._executor is None:
            TranscriptionService._executor = ThreadPoolExecutor(max_workers=2)
    
    @property
    def transcriber(self) -> ITranscriber:
        """Transcriptor configurado."""
        return self._transcriber
    
    @property
    def vad(self) -> IVoiceActivityDetector:
        """Detector de voz configurado."""
        return self._vad
    
    def is_speech(self, frame: bytes) -> bool:
        """
        Detecta si un frame contiene voz.
        
        Args:
            frame: Frame de audio PCM.
            
        Returns:
            True si contiene voz.
        """
        return self._vad.is_speech(frame, self._sample_rate)
    
    def transcribe(self, audio_bytes: bytes, source_name: str) -> TranscriptionResponse:
        """
        Transcribe audio y genera respuesta completa.
        
        Args:
            audio_bytes: Audio en formato PCM.
            source_name: Nombre de la fuente de audio.
            
        Returns:
            TranscriptionResponse con todos los datos.
        """
        timestamp = time.time()
        
        result = self._transcriber.transcribe(audio_bytes)
        
        return TranscriptionResponse(
            text=result.text,
            source=source_name,
            latency_ms=result.latency_ms,
            server_ts=timestamp,
            segments=result.segments
        )
    
    async def transcribe_async(self, audio_bytes: bytes, source_name: str) -> TranscriptionResponse:
        """
        Versión asíncrona de transcribe.
        
        Usa run_in_executor para ejecutar Whisper en un thread separado,
        evitando bloquear el event loop de asyncio.
        """
        loop = asyncio.get_running_loop()
        
        # Ejecutar transcripción en thread pool para no bloquear
        return await loop.run_in_executor(
            TranscriptionService._executor,
            self.transcribe,
            audio_bytes,
            source_name
        )
