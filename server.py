import asyncio
import time
import numpy as np
import webrtcvad
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from faster_whisper import WhisperModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# CARGA DEL MODELO (FasterWhisper)
# -----------------------------
model = WhisperModel("base", device="cpu", compute_type="int8")

# -----------------------------
# CONFIG VAD
# -----------------------------
vad = webrtcvad.Vad()
vad.set_mode(2)  # 0=menos estricto, 3=más estricto

FRAME_DURATION_MS = 20                # 20ms es lo recomendado para VAD
SAMPLE_RATE = 16000
FRAME_SIZE = int(SAMPLE_RATE * FRAME_DURATION_MS / 1000)


# -----------------------------
# BUFFER ADAPTATIVO Y ESTADO
# -----------------------------

# Mapeo de fuentes de audio
AUDIO_SOURCES = {
    0x00: "mixto",
    0x01: "micrófono",
    0x02: "sistema"
}


class AudioSession:
    def __init__(self, source_id=0x00):
        self.source_id = source_id
        self.source_name = AUDIO_SOURCES.get(source_id, "desconocido")
        self.buffer = bytearray()
        self.voice_buffer = bytearray()  # Buffer para acumular audio de voz
        self.silence_frames = 0
        self.voice_frames = 0
        self.dynamic_threshold = 12  # frames (~240ms)
        self.last_voice_timestamp = time.time()

    def add_audio(self, pcm_data):
        """Acumula audio en el buffer."""
        self.buffer.extend(pcm_data)

    def get_frames(self):
        """Divide el buffer en frames de 20ms."""
        frames = []
        bytes_per_frame = FRAME_SIZE * 2  # 16bit PCM

        while len(self.buffer) >= bytes_per_frame:
            frame = self.buffer[:bytes_per_frame]
            self.buffer = self.buffer[bytes_per_frame:]
            frames.append(frame)

        return frames


# -----------------------------
# TRANSCRIPCIÓN POR SILENCIO (no por chunks fijos)
# -----------------------------
async def transcribe_audio(audio_bytes, source_name="micrófono"):
    """Envuelve Whisper y registra duración real."""
    start = time.time()

    audio_np = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0

    segments, _ = model.transcribe(audio_np, beam_size=1, language="es")

    end = time.time()

    text = "".join([seg.text for seg in segments])
    latency_ms = round((end - start) * 1000, 2)

    timestamps = [
        {
            "start": round(seg.start, 2),
            "end": round(seg.end, 2),
            "text": seg.text
        }
        for seg in segments
    ]

    return text.strip(), latency_ms, timestamps


# -----------------------------
# WEBSOCKET PRINCIPAL
# -----------------------------
@app.websocket("/ws/audio")
async def websocket_audio(ws: WebSocket):
    await ws.accept()
    
    # Crear sesiones separadas para cada fuente de audio
    sessions = {
        0x00: AudioSession(0x00),  # mixto
        0x01: AudioSession(0x01),  # micrófono
        0x02: AudioSession(0x02),  # sistema
    }

    await ws.send_json({"status": "ready"})

    while True:
        msg = await ws.receive_bytes()
        
        # Extraer el identificador de fuente (primer byte)
        if len(msg) < 2:
            continue
            
        source_id = msg[0]
        audio_data = msg[1:]
        
        # Obtener o crear sesión para esta fuente
        if source_id not in sessions:
            source_id = 0x00  # fallback a mixto
        
        session = sessions[source_id]
        session.add_audio(audio_data)
        frames = session.get_frames()

        for frame in frames:
            is_speech = vad.is_speech(frame, SAMPLE_RATE)

            if is_speech:
                session.voice_frames += 1
                session.silence_frames = 0
                session.dynamic_threshold = max(8, session.dynamic_threshold - 1)
                # Acumular frame de voz en el buffer de voz
                session.voice_buffer.extend(frame)
            else:
                session.silence_frames += 1
                session.dynamic_threshold = min(20, session.dynamic_threshold + 1)
                # También acumular frames de silencio para contexto
                if session.voice_frames > 0:
                    session.voice_buffer.extend(frame)

            # ------------------------------------
            # CUANDO DETECTO SILENCIO → TRANSCRIBO
            # ------------------------------------
            if session.silence_frames >= session.dynamic_threshold and session.voice_frames > 4:

                timestamp = time.time()
                buffered_audio = bytes(session.voice_buffer)

                # Limpiar buffers
                session.voice_buffer = bytearray()
                session.voice_frames = 0
                session.silence_frames = 0

                # Solo transcribir si hay suficiente audio
                if len(buffered_audio) > 0:
                    text, latency_ms, segments_ts = await transcribe_audio(
                        buffered_audio, 
                        session.source_name
                    )

                    await ws.send_json({
                        "type": "transcript",
                        "text": text,
                        "source": session.source_name,
                        "latency_ms": latency_ms,
                        "server_ts": timestamp,
                        "segments": segments_ts
                    })

