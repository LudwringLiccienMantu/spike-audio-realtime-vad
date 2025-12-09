"""
Implementación del transcriptor usando Faster-Whisper.
Single Responsibility Principle (SRP): Solo se encarga de transcribir.
"""
import time
import numpy as np
from faster_whisper import WhisperModel

from ..interfaces import TranscriptionResult
from ..config import TranscriberConfig
from ..logger import get_logger

logger = get_logger("transcriber")


class FasterWhisperTranscriber:
    """
    Transcriptor basado en Faster-Whisper.
    Implementa ITranscriber de forma implícita (duck typing).
    """
    
    def __init__(self, config: TranscriberConfig | None = None):
        """
        Inicializa el transcriptor.
        
        Args:
            config: Configuración del transcriptor. Si es None, usa valores por defecto.
        """
        if config is None:
            config = TranscriberConfig()
        
        self._config = config
        logger.info(
            f"Cargando modelo Whisper: {config.model_name} "
            f"(device={config.device}, compute={config.compute_type})"
        )
        self._model = WhisperModel(
            config.model_name,
            device=config.device,
            compute_type=config.compute_type
        )
        logger.info("Modelo Whisper cargado correctamente")
    
    @property
    def model_name(self) -> str:
        """Nombre del modelo cargado."""
        return self._config.model_name
    
    @property
    def language(self) -> str:
        """Idioma configurado."""
        return self._config.language
    
    def transcribe(self, audio_bytes: bytes) -> TranscriptionResult:
        """
        Transcribe audio PCM a texto.
        
        Args:
            audio_bytes: Audio en formato PCM 16-bit.
            
        Returns:
            TranscriptionResult con el texto, latencia y segmentos.
        """
        start = time.time()
        
        # Convertir PCM a float32 normalizado
        audio_np = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        
        # Transcribir
        segments, _ = self._model.transcribe(
            audio_np,
            beam_size=self._config.beam_size,
            language=self._config.language
        )
        
        # Procesar resultados
        segments_list = list(segments)
        text = "".join([seg.text for seg in segments_list])
        
        end = time.time()
        latency_ms = round((end - start) * 1000, 2)
        
        timestamps = [
            {
                "start": round(seg.start, 2),
                "end": round(seg.end, 2),
                "text": seg.text
            }
            for seg in segments_list
        ]
        
        return TranscriptionResult(
            text=text.strip(),
            latency_ms=latency_ms,
            segments=timestamps
        )
