# Diarización de Hablantes en Audio Realtime VAD

## ¿Qué es la Diarización?

La **diarización de hablantes** (Speaker Diarization) es una técnica de procesamiento de audio que responde a la pregunta: **"¿Quién habló cuándo?"**. Consiste en segmentar una grabación de audio y agrupar los segmentos según la identidad del hablante.

## Implementación en esta Aplicación

### Tecnología Utilizada

| Componente | Tecnología | Descripción |
|------------|------------|-------------|
| Modelo de Diarización | `pyannote/speaker-diarization-3.1` | Pipeline preentrenado de HuggingFace |
| Framework | PyAnnote Audio | Librería especializada en diarización |
| Backend | PyTorch | Motor de deep learning |

### Arquitectura del Pipeline

```
Audio Input (16kHz PCM)
         │
         ▼
┌─────────────────────┐
│   Segmentación      │  ← Detecta cambios de hablante
│   (Neural Network)  │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│   Embedding         │  ← Extrae características de voz
│   (Speaker Vectors) │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│   Clustering        │  ← Agrupa segmentos por hablante
│   (PLDA/Cosine)     │
└─────────────────────┘
         │
         ▼
    Speaker Labels
    [SPEAKER_00, SPEAKER_01, ...]
```

### Código de Implementación

```python
def diarize_audio(audio_np, sample_rate=16000):
    """Aplica diarización para identificar diferentes hablantes."""
    if not DIARIZATION_ENABLED or diarization_pipeline is None:
        return None
    
    # Convertir numpy array a tensor de PyTorch
    waveform = torch.from_numpy(audio_np).unsqueeze(0)
    
    # Crear objeto de audio para pyannote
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
```

## Impacto en la Latencia

### Comparativa de Tiempos de Procesamiento

| Modo | Latencia Típica | Factor |
|------|-----------------|--------|
| Solo Transcripción (Whisper) | 200-500 ms | 1x |
| Transcripción + Diarización | 2000-5000 ms | **~10x** |

### ¿Por qué la Diarización es tan Lenta?

1. **Múltiples Modelos en Serie**
   - Modelo de segmentación neural
   - Modelo de extracción de embeddings
   - Algoritmo de clustering

2. **Análisis Global del Audio**
   - La diarización requiere analizar **todo el contexto** del audio
   - No puede procesar frame por frame como el VAD
   - Necesita comparar segmentos entre sí para determinar si son del mismo hablante

3. **Operaciones Computacionalmente Intensivas**
   - Forward pass de múltiples redes neuronales
   - Cálculo de distancias coseno entre embeddings
   - Clustering jerárquico o PLDA

### Gráfico de Latencia

```
Latencia (ms)
     │
5000 │                              ████████████
     │                              ████████████
4000 │                              ████████████
     │                              ████████████
3000 │                              ████████████
     │                              ████████████
2000 │                              ████████████
     │                              ████████████
1000 │                              ████████████
     │  ████████                    ████████████
 500 │  ████████                    ████████████
     │  ████████                    ████████████
   0 └──────────────────────────────────────────
         Solo           Transcripción +
       Whisper           Diarización
```

## Casos de Uso Recomendados

### ✅ Diarización Recomendada Para:

| Caso de Uso | Razón |
|-------------|-------|
| Grabaciones de reuniones | Post-procesamiento, no tiempo real |
| Transcripción de podcasts | Calidad sobre velocidad |
| Análisis de llamadas | Identificar agente vs cliente |
| Subtitulado de videos | Proceso offline |
| Investigación forense | Precisión crítica |

### ❌ Diarización NO Recomendada Para:

| Caso de Uso | Razón |
|-------------|-------|
| Transcripción en tiempo real | Latencia inaceptable |
| Asistentes de voz | Respuesta inmediata requerida |
| Subtítulos en vivo | Delay visible para usuarios |
| Dictado de texto | Interrupción del flujo de trabajo |

## Configuración en la Aplicación

### Habilitar Diarización

Para activar la diarización (sacrificando latencia):

```python
# En server.py, línea ~178
# Cambiar de:
speaker_segments = None

# A:
speaker_segments = diarize_audio(audio_np) if DIARIZATION_ENABLED else None
```

### Requisitos

1. **Token de HuggingFace**: Configurar en `.env`
   ```
   HUGGING_FACE_TOKEN=hf_xxxxxxxxxxxx
   ```

2. **Aceptar términos de modelos**:
   - https://huggingface.co/pyannote/speaker-diarization-3.1
   - https://huggingface.co/pyannote/speaker-diarization-community-1

3. **Dependencias**:
   ```bash
   pip install pyannote.audio torch torchaudio
   ```

## Alternativas para Tiempo Real

Para aplicaciones en tiempo real donde se necesita identificar hablantes, considerar:

1. **Diarización por turnos**: Asumir que cada segmento de voz es un hablante diferente
2. **Embeddings pre-calculados**: Registrar voces conocidas y comparar en tiempo real
3. **Fuentes separadas**: Usar canales de audio diferentes para cada hablante
4. **Identificación post-hoc**: Transcribir en tiempo real, diarizar después

## Conclusión

La diarización es una técnica poderosa para identificar hablantes, pero su costo computacional (~10x más latencia) la hace **incompatible con aplicaciones de tiempo real**. 

En esta aplicación, la diarización está **deshabilitada por defecto** para mantener una latencia baja (~200-500ms), pero puede habilitarse para procesamiento offline donde la calidad es más importante que la velocidad.

---

*Documento generado para el proyecto Audio Realtime VAD*  
*Última actualización: Diciembre 2025*
