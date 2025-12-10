"""
Gestor de captura de audio para la aplicación Flet.

Este módulo maneja la captura de audio desde diferentes fuentes:
- Micrófono
- Audio del sistema
- Ambos combinados

Utiliza sounddevice para la captura de audio.
"""
import asyncio
import numpy as np
from typing import Optional, Callable
from dataclasses import dataclass
from enum import Enum

try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except ImportError:
    SOUNDDEVICE_AVAILABLE = False
    print("⚠️ sounddevice no está instalado. La captura de audio no funcionará.")


class AudioSource(Enum):
    """Tipos de fuentes de audio."""
    MICROPHONE = "microphone"
    SYSTEM = "system"
    BOTH = "both"


@dataclass
class AudioConfig:
    """Configuración de audio."""
    sample_rate: int = 16000
    channels: int = 1
    dtype: str = "int16"
    blocksize: int = 1024  # Tamaño del buffer


class AudioCaptureManager:
    """
    Gestor de captura de audio.
    
    Maneja la captura de audio desde micrófono y/o audio del sistema
    y envía los datos a través de un callback.
    """
    
    def __init__(self, config: Optional[AudioConfig] = None):
        self.config = config or AudioConfig()
        self.is_capturing = False
        self.stream: Optional[sd.InputStream] = None
        self.on_audio_data: Optional[Callable[[bytes, int], None]] = None
        self._current_source: Optional[AudioSource] = None
    
    def set_callback(self, callback: Callable[[bytes, int], None]):
        """
        Establece el callback para los datos de audio.
        
        Args:
            callback: Función que recibe (audio_data: bytes, source_id: int)
        """
        self.on_audio_data = callback
    
    async def start(self, source: AudioSource = AudioSource.MICROPHONE) -> bool:
        """
        Inicia la captura de audio.
        
        Args:
            source: Fuente de audio a capturar
            
        Returns:
            True si la captura inició correctamente
        """
        if not SOUNDDEVICE_AVAILABLE:
            raise RuntimeError("sounddevice no está instalado")
        
        if self.is_capturing:
            return True
        
        self._current_source = source
        
        try:
            # Determinar el source_id según la fuente
            source_id = self._get_source_id(source)
            
            # Crear callback para el stream
            def audio_callback(indata, frames, time, status):
                if status:
                    print(f"⚠️ Estado del stream: {status}")
                
                if self.on_audio_data:
                    # Convertir a bytes
                    audio_bytes = indata.tobytes()
                    # Llamar al callback en el thread principal
                    asyncio.get_event_loop().call_soon_threadsafe(
                        self.on_audio_data, audio_bytes, source_id
                    )
            
            # Configurar y abrir el stream
            self.stream = sd.InputStream(
                samplerate=self.config.sample_rate,
                channels=self.config.channels,
                dtype=self.config.dtype,
                blocksize=self.config.blocksize,
                callback=audio_callback,
            )
            
            self.stream.start()
            self.is_capturing = True
            print(f"✅ Captura de audio iniciada: {source.value}")
            return True
            
        except Exception as e:
            print(f"❌ Error al iniciar captura: {e}")
            self.is_capturing = False
            raise
    
    def stop(self):
        """Detiene la captura de audio."""
        if self.stream:
            try:
                self.stream.stop()
                self.stream.close()
            except Exception as e:
                print(f"⚠️ Error al detener stream: {e}")
            finally:
                self.stream = None
        
        self.is_capturing = False
        self._current_source = None
        print("🔇 Captura de audio detenida")
    
    def _get_source_id(self, source: AudioSource) -> int:
        """Obtiene el ID de fuente para el protocolo."""
        mapping = {
            AudioSource.MICROPHONE: 0x01,
            AudioSource.SYSTEM: 0x02,
            AudioSource.BOTH: 0x00,
        }
        return mapping.get(source, 0x00)
    
    @staticmethod
    def list_devices() -> list:
        """Lista los dispositivos de audio disponibles."""
        if not SOUNDDEVICE_AVAILABLE:
            return []
        
        devices = []
        for i, device in enumerate(sd.query_devices()):
            if device['max_input_channels'] > 0:
                devices.append({
                    'id': i,
                    'name': device['name'],
                    'channels': device['max_input_channels'],
                    'sample_rate': device['default_samplerate'],
                })
        return devices
    
    @property
    def state(self) -> bool:
        """Retorna el estado de captura."""
        return self.is_capturing


class MockAudioCaptureManager:
    """
    Gestor de captura de audio simulado para pruebas.
    
    Genera audio sintético cuando sounddevice no está disponible.
    """
    
    def __init__(self, config: Optional[AudioConfig] = None):
        self.config = config or AudioConfig()
        self.is_capturing = False
        self.on_audio_data: Optional[Callable[[bytes, int], None]] = None
        self._task: Optional[asyncio.Task] = None
    
    def set_callback(self, callback: Callable[[bytes, int], None]):
        """Establece el callback para los datos de audio."""
        self.on_audio_data = callback
    
    async def start(self, source: AudioSource = AudioSource.MICROPHONE) -> bool:
        """Inicia la generación de audio simulado."""
        if self.is_capturing:
            return True
        
        self.is_capturing = True
        source_id = {
            AudioSource.MICROPHONE: 0x01,
            AudioSource.SYSTEM: 0x02,
            AudioSource.BOTH: 0x00,
        }.get(source, 0x00)
        
        # Iniciar tarea de generación de audio
        self._task = asyncio.create_task(self._generate_audio(source_id))
        print(f"✅ Captura de audio simulada iniciada: {source.value}")
        return True
    
    async def _generate_audio(self, source_id: int):
        """Genera audio sintético (silencio con ruido)."""
        while self.is_capturing:
            # Generar ruido blanco simulado
            samples = np.random.randint(
                -100, 100,
                size=self.config.blocksize,
                dtype=np.int16
            )
            
            if self.on_audio_data:
                self.on_audio_data(samples.tobytes(), source_id)
            
            # Simular tasa de muestreo
            await asyncio.sleep(self.config.blocksize / self.config.sample_rate)
    
    def stop(self):
        """Detiene la generación de audio."""
        self.is_capturing = False
        if self._task:
            self._task.cancel()
            self._task = None
        print("🔇 Captura de audio simulada detenida")
    
    @property
    def state(self) -> bool:
        return self.is_capturing


def get_audio_manager(config: Optional[AudioConfig] = None):
    """
    Factory para obtener el gestor de audio apropiado.
    
    Retorna MockAudioCaptureManager si sounddevice no está disponible.
    """
    if SOUNDDEVICE_AVAILABLE:
        return AudioCaptureManager(config)
    else:
        print("⚠️ Usando gestor de audio simulado")
        return MockAudioCaptureManager(config)
