import asyncio
import time
import numpy as np
import webrtcvad
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from faster_whisper import WhisperModel
from dotenv import load_dotenv
import os

# Cargar variables de entorno desde .env
load_dotenv()

# Imports opcionales para diarización
try:
    import torch
    # Monkey-patch torch.load para compatibilidad con PyTorch 2.6+
    _original_torch_load = torch.load
    def _patched_torch_load(*args, **kwargs):
        kwargs['weights_only'] = False
        return _original_torch_load(*args, **kwargs)
    torch.load = _patched_torch_load
    
    from pyannote.audio import Pipeline
    DIARIZATION_AVAILABLE = True
except ImportError:
    DIARIZATION_AVAILABLE = False
    print("⚠️  Módulos de diarización no disponibles. Instala con: ./install_diarization.sh")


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
# DIARIZACIÓN (pyannote)
# -----------------------------
DIARIZATION_ENABLED = False
diarization_pipeline = None

if DIARIZATION_AVAILABLE:
    try:
        # Cargar el pipeline de diarización
        # Nota: Necesitas un token de HuggingFace para usar este modelo
        # Obtén uno en: https://huggingface.co/settings/tokens
        hf_token = os.getenv('HUGGING_FACE_TOKEN')  # Obtener de .env o variable de entorno
        
        if not hf_token:
            print("⚠️  No se encontró HUGGING_FACE_TOKEN en .env")
            print("Agrega tu token en el archivo .env: HUGGING_FACE_TOKEN=tu_token")
            raise ValueError("Token de HuggingFace no configurado")
        
        # Intentar primero con 'token' (nueva API)
        try:
            diarization_pipeline = Pipeline.from_pretrained(
                "pyannote/speaker-diarization-3.1",
                use_auth_token=hf_token
            )
            DIARIZATION_ENABLED = True
            print("✅ Diarización habilitada")
        except TypeError:
            # Si falla, intentar con 'token'
            diarization_pipeline = Pipeline.from_pretrained(
                "pyannote/speaker-diarization-3.1",
                token=hf_token
            )
            DIARIZATION_ENABLED = True
            print("✅ Diarización habilitada")
        except Exception as e2:
            print(f"⚠️  Diarización no disponible: {e2}")
            print("Configura tu token de HuggingFace: export HUGGING_FACE_TOKEN='tu_token'")
            print("Y acepta los términos del modelo en: https://huggingface.co/pyannote/speaker-diarization-3.1")
            diarization_pipeline = None
    except Exception as e:
        print(f"⚠️  Diarización no disponible: {e}")
        print("Configura tu token de HuggingFace: export HUGGING_FACE_TOKEN='tu_token'")
        print("Y acepta los términos del modelo en: https://huggingface.co/pyannote/speaker-diarization-3.1")
        diarization_pipeline = None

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
class AudioSession:
    def __init__(self):
        self.buffer = bytearray()
        self.voice_buffer = bytearray()
        self.silence_frames = 0
        self.voice_frames = 0
        self.dynamic_threshold = 12  # frames (~240ms)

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
# DIARIZACIÓN DE HABLANTES
# -----------------------------
def diarize_audio(audio_np, sample_rate=16000):
    """Aplica diarización para identificar diferentes hablantes."""
    if not DIARIZATION_ENABLED or diarization_pipeline is None:
        return None
    
    try:
        # Convertir numpy array a tensor de PyTorch
        waveform = torch.from_numpy(audio_np).unsqueeze(0)
        
        # Crear un objeto de audio temporal para pyannote
        from pyannote.audio import Audio
        audio_in_memory = {
            "waveform": waveform,
            "sample_rate": sample_rate
        }
        
        # Aplicar diarización
        diarization = diarization_pipeline(audio_in_memory)
        
        # Extraer segmentos por hablante
        speaker_segments = []
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            speaker_segments.append({
                "start": round(turn.start, 2),
                "end": round(turn.end, 2),
                "speaker": speaker
            })
        
        return speaker_segments
    except Exception as e:
        print(f"Error en diarización: {e}")
        return None

# -----------------------------
# TRANSCRIPCIÓN CON DIARIZACIÓN
# -----------------------------
async def transcribe_audio(audio_bytes):
    """Envuelve Whisper y registra duración real con diarización opcional."""
    start = time.time()

    audio_np = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0

    # Transcripción con Whisper
    segments, _ = model.transcribe(audio_np, beam_size=1, language="es")

    # Diarización (si está disponible)
    speaker_segments = diarize_audio(audio_np) if DIARIZATION_ENABLED else None

    end = time.time()

    # Procesar segmentos
    transcription_segments = list(segments)
    text_parts = []
    
    for seg in transcription_segments:
        # Asignar hablante si hay diarización
        if speaker_segments:
            speaker = "?"
            # Encontrar el hablante correspondiente a este segmento
            seg_middle = (seg.start + seg.end) / 2
            for spk_seg in speaker_segments:
                if spk_seg["start"] <= seg_middle <= spk_seg["end"]:
                    speaker = spk_seg["speaker"]
                    break
            text_parts.append(f"[{speaker}] {seg.text}")
        else:
            text_parts.append(seg.text)

    text = " ".join(text_parts)
    latency_ms = round((end - start) * 1000, 2)

    timestamps = [
        {
            "start": round(seg.start, 2),
            "end": round(seg.end, 2),
            "text": seg.text,
            "speaker": None
        }
        for seg in transcription_segments
    ]

    return text.strip(), latency_ms, timestamps


# -----------------------------
# WEBSOCKET PRINCIPAL
# -----------------------------
@app.websocket("/ws/audio")
async def websocket_audio(ws: WebSocket):
    await ws.accept()
    session = AudioSession()

    await ws.send_json({"status": "ready"})

    try:
        while True:
            # Recibir audio binario
            msg = await ws.receive_bytes()
            
            session.add_audio(msg)
            frames = session.get_frames()

            for frame in frames:
                is_speech = vad.is_speech(frame, SAMPLE_RATE)

                if is_speech:
                    session.voice_frames += 1
                    session.silence_frames = 0
                    session.dynamic_threshold = max(8, session.dynamic_threshold - 1)
                    session.voice_buffer.extend(frame)
                else:
                    session.silence_frames += 1
                    session.dynamic_threshold = min(20, session.dynamic_threshold + 1)
                    if session.voice_frames > 0:
                        session.voice_buffer.extend(frame)

                # Cuando detectamos silencio después de voz -> transcribir
                if session.silence_frames >= session.dynamic_threshold and session.voice_frames > 4:
                    timestamp = time.time()
                    
                    if len(session.voice_buffer) > 0:
                        buffered_audio = bytes(session.voice_buffer)
                        
                        # Limpiar buffers
                        session.voice_buffer = bytearray()
                        session.voice_frames = 0
                        session.silence_frames = 0

                        # Transcribir
                        text, latency_ms, segments_ts = await transcribe_audio(buffered_audio)

                        if text:
                            await ws.send_json({
                                "type": "transcript",
                                "text": text,
                                "latency_ms": latency_ms,
                                "server_ts": timestamp,
                                "segments": segments_ts
                            })
    except Exception as e:
        print(f"WebSocket cerrado: {e}")

