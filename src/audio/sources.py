"""
Constantes y tipos relacionados con fuentes de audio.
"""
from enum import IntEnum


class AudioSource(IntEnum):
    """Identificadores de fuentes de audio."""
    MIXED = 0x00
    MICROPHONE = 0x01
    SYSTEM = 0x02


AUDIO_SOURCE_NAMES: dict[int, str] = {
    AudioSource.MIXED: "mixto",
    AudioSource.MICROPHONE: "micrófono",
    AudioSource.SYSTEM: "sistema",
}


def get_source_name(source_id: int) -> str:
    """Obtiene el nombre de una fuente de audio."""
    return AUDIO_SOURCE_NAMES.get(source_id, "desconocido")
