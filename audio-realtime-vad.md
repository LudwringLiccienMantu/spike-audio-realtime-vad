# Audio Realtime VAD - Documentación Técnica Funcional

## 📋 Descripción General

**Audio Realtime VAD** es una aplicación de transcripción de audio en tiempo real que combina:

---

## 🎯 Explicación Funcional

### ¿Qué hace la aplicación?

Esta aplicación permite **convertir voz a texto en tiempo real** directamente desde el navegador web. El usuario puede:

1. **Dictar texto** usando el micrófono y ver la transcripción instantáneamente
2. **Transcribir llamadas** capturando el audio que llega por el softphone (cliente)
3. **Documentar conversaciones** capturando ambas fuentes simultáneamente (operador y cliente)

### Casos de Uso

Esta aplicación está diseñada para **centros de atención al cliente**, donde un operador atiende llamadas telefónicas y necesita:

- Transcribir automáticamente la conversación
- Identificar quién está hablando (operador vs cliente)
- Generar documentación de la llamada en tiempo real

```mermaid
graph TB
    subgraph "🎧 Centro de Atención al Cliente"
        OP[👨‍💼 Operador]
        CLI[👤 Cliente]
    end
    
    subgraph "🖥️ Sistema de Transcripción"
        MIC[🎤 Micrófono<br/>Voz del Operador]
        SYS[🔊 Audio Sistema<br/>Voz del Cliente]
        APP[Audio Realtime VAD]
    end
    
    subgraph "📝 Resultados"
        TRANS[Transcripción en Tiempo Real]
        DOC[Documentación de Llamada]
        QA[Control de Calidad]
    end
    
    OP -->|Habla| MIC
    CLI -->|Llamada telefónica| SYS
    MIC --> APP
    SYS --> APP
    APP --> TRANS
    TRANS --> DOC
    TRANS --> QA
```

### Escenario de Uso: Llamada de Soporte

```mermaid
sequenceDiagram
    participant CLI as 👤 Cliente
    participant TEL as 📞 Teléfono/Softphone
    participant SYS as 🔊 Audio Sistema
    participant OP as 👨‍💼 Operador
    participant MIC as 🎤 Micrófono
    participant APP as 📝 Transcripción
    
    Note over OP,APP: Operador inicia captura "Ambos"
    
    CLI->>TEL: "Hola, tengo un problema con mi factura"
    TEL->>SYS: Audio del cliente
    SYS->>APP: [Sistema] "Hola, tengo un problema..."
    APP->>APP: Muestra transcripción
    
    OP->>MIC: "Buenos días, ¿me puede dar su número de cliente?"
    MIC->>APP: [Micrófono] "Buenos días, ¿me puede..."
    APP->>APP: Muestra transcripción
    
    CLI->>TEL: "Sí, es el 12345678"
    TEL->>SYS: Audio del cliente
    SYS->>APP: [Sistema] "Sí, es el 12345678"
    
    OP->>MIC: "Perfecto, déjeme revisar su cuenta"
    MIC->>APP: [Micrófono] "Perfecto, déjeme revisar..."
    
    Note over APP: Toda la conversación queda documentada
```

### Beneficios para Atención al Cliente

| Beneficio | Descripción |
|-----------|-------------|
| **📝 Documentación automática** | No es necesario tomar notas manuales durante la llamada |
| **🎯 Identificación de interlocutores** | Distingue automáticamente entre operador y cliente |
| **⚡ Tiempo real** | Transcripción instantánea para verificación inmediata |
| **📊 Control de calidad** | Facilita auditorías y análisis de llamadas |
| **🔍 Búsqueda de información** | Permite buscar datos mencionados en la conversación |
| **📋 Cumplimiento normativo** | Genera registros de las interacciones con clientes |

### Configuración para Call Center

| Fuente de Audio | Captura | Etiqueta |
|-----------------|---------|----------|
| 🎤 Micrófono del operador | Headset/Auriculares | `[Operador]` |
| 🔊 Audio del sistema | Softphone/VoIP | `[Cliente]` |

**Nota:** Para este caso de uso, seleccionar **"Ambos (Micrófono + Sistema)"** permite capturar simultáneamente la voz del operador (micrófono) y la voz del cliente (audio que llega por el softphone).

### Flujo de Usuario

```mermaid
flowchart TD
    START([Usuario abre la aplicación]) --> CONNECT[Conexión WebSocket automática]
    CONNECT --> SELECT{Selecciona fuente de audio}
    
    SELECT -->|Micrófono| MIC[🎤 Captura voz del usuario]
    SELECT -->|Sistema| SYS[🖥️ Captura audio del sistema]
    SELECT -->|Ambos| BOTH[🎤🖥️ Captura dual]
    
    MIC --> CLICK[Click en 'Iniciar Captura']
    SYS --> CLICK
    BOTH --> CLICK
    
    CLICK --> PERMISSION{¿Permisos concedidos?}
    
    PERMISSION -->|No| ERROR[❌ Mostrar error de permisos]
    ERROR --> SELECT
    
    PERMISSION -->|Sí| CAPTURE[Capturando audio...]
    
    CAPTURE --> SPEAK[Usuario habla o reproduce audio]
    SPEAK --> DETECT{VAD detecta voz}
    
    DETECT -->|Sí| BUFFER[Acumula audio en buffer]
    BUFFER --> DETECT
    
    DETECT -->|Silencio prolongado| TRANSCRIBE[Envía a Whisper]
    TRANSCRIBE --> RESULT[Muestra transcripción en pantalla]
    RESULT --> DETECT
    
    CAPTURE --> STOP[Click en 'Detener Captura']
    STOP --> END([Fin de sesión])
```

### Interfaz de Usuario

```
┌─────────────────────────────────────────────────────────────┐
│                  Transcripción en Tiempo Real                │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────┐    │
│  │  🎤🖥️ Capturando operador y cliente...              │    │  ← Barra de estado
│  └─────────────────────────────────────────────────────┘    │
│                                                             │
│  Fuente de Audio: [Ambos (Micrófono + Sistema) ▼]          │  ← Selector de fuente
│                                                             │
│            ┌──────────────────────┐                         │
│            │   Detener Captura    │                         │  ← Botón de control
│            └──────────────────────┘                         │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐    │
│  │ Transcripciones                                     │    │
│  ├─────────────────────────────────────────────────────┤    │
│  │ [Sistema]   [642 ms] Hola, tengo un problema...    │    │  ← Cliente
│  │ [Micrófono] [598 ms] Buenos días, ¿en qué puedo... │    │  ← Operador
│  │ [Sistema]   [534 ms] Mi factura tiene un cargo...  │    │  ← Cliente
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

### Estados de la Aplicación

```mermaid
stateDiagram-v2
    [*] --> Conectando: Carga página
    
    Conectando --> Conectado: WebSocket OK
    Conectando --> Desconectado: Error de conexión
    
    Desconectado --> Reconectando: Intento automático
    Reconectando --> Conectado: Éxito
    Reconectando --> Desconectado: Falla (max 5 intentos)
    
    Conectado --> Capturando: Click "Iniciar"
    Capturando --> Conectado: Click "Detener"
    Capturando --> Desconectado: WebSocket se cierra
    
    Conectado --> Desconectado: WebSocket se cierra
```

### ¿Cómo funciona internamente?

#### 1. Captura de Audio
El navegador captura audio usando las APIs de Web Audio:
- **getUserMedia**: Para el micrófono (voz del operador)
- **getDisplayMedia**: Para el audio del sistema (voz del cliente por softphone)

**Captura Dual - Micrófono y Sistema por Separado:**

Cuando se selecciona "Ambos", el sistema crea **dos pipelines de audio independientes**, cada uno con su propio procesador:

```mermaid
graph TB
    subgraph "🎤 Pipeline Micrófono (Operador)"
        MIC_API[navigator.mediaDevices<br/>.getUserMedia]
        MIC_STREAM[MediaStream<br/>Micrófono]
        MIC_SOURCE[MediaStreamSource]
        MIC_WORKLET[AudioWorkletNode<br/>Mic Processor]
        MIC_HEADER["Header: 0x01"]
    end
    
    subgraph "🖥️ Pipeline Sistema (Cliente)"
        SYS_API[navigator.mediaDevices<br/>.getDisplayMedia]
        SYS_STREAM[MediaStream<br/>Audio Sistema]
        SYS_SOURCE[MediaStreamSource]
        SYS_WORKLET[AudioWorkletNode<br/>Sys Processor]
        SYS_HEADER["Header: 0x02"]
    end
    
    subgraph "📡 WebSocket"
        WS[Servidor Backend]
    end
    
    MIC_API --> MIC_STREAM --> MIC_SOURCE --> MIC_WORKLET
    MIC_WORKLET --> MIC_HEADER --> WS
    
    SYS_API --> SYS_STREAM --> SYS_SOURCE --> SYS_WORKLET
    SYS_WORKLET --> SYS_HEADER --> WS
```

**Código de captura por fuente:**

```javascript
// 🎤 Captura de Micrófono (Operador)
async captureMicrophone() {
    this.micStream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true
        } 
    });
    this.micSource = this.audioContext.createMediaStreamSource(this.micStream);
}

// 🖥️ Captura de Sistema (Cliente - Softphone)
async captureSystem() {
    this.systemStream = await navigator.mediaDevices.getDisplayMedia({
        video: { width: 1, height: 1 },  // Mínimo requerido
        audio: true,
        systemAudio: "include"            // Chrome 105+
    });
    
    // Detener video (solo queremos audio)
    const videoTrack = this.systemStream.getVideoTracks()[0];
    videoTrack?.stop();
    
    this.systemSource = this.audioContext.createMediaStreamSource(this.systemStream);
}
```

**Configuración de procesadores duales:**

```mermaid
sequenceDiagram
    participant MIC as 🎤 Micrófono
    participant SYS as 🖥️ Sistema
    participant CTX as AudioContext
    participant WS as WebSocket
    
    Note over MIC,SYS: Usuario selecciona "Ambos"
    
    MIC->>CTX: getUserMedia()
    SYS->>CTX: getDisplayMedia()
    
    CTX->>CTX: Crea MicProcessor
    CTX->>CTX: Crea SysProcessor
    
    par Procesamiento paralelo
        loop Cada ~8ms
            MIC->>CTX: Audio chunk
            CTX->>WS: [0x01] + PCM data
        end
    and
        loop Cada ~8ms
            SYS->>CTX: Audio chunk
            CTX->>WS: [0x02] + PCM data
        end
    end
```

**Diferencias entre APIs:**

| Característica | getUserMedia (Mic) | getDisplayMedia (Sistema) |
|---------------|-------------------|---------------------------|
| Propósito | Capturar entrada de audio | Capturar salida de audio |
| Permiso requerido | Micrófono | Compartir pantalla |
| Diálogo del usuario | "Permitir micrófono" | "Compartir pantalla + audio" |
| Opciones de audio | echoCancellation, noiseSuppression | systemAudio: "include" |
| Video requerido | No | Sí (se descarta después) |
| Soporte navegadores | Todos | Chrome/Edge (no Firefox/Safari) |

**Creación de Chunks Virtuales:**

El AudioWorklet procesa el audio en tiempo real y genera "chunks" o paquetes virtuales que se envían al servidor:

```mermaid
graph LR
    subgraph "🎤 Fuente de Audio"
        STREAM[MediaStream<br/>Audio continuo]
    end
    
    subgraph "🔊 AudioContext 16kHz"
        SOURCE[MediaStreamSource]
        WORKLET[AudioWorkletNode]
    end
    
    subgraph "📦 Chunks Virtuales"
        CHUNK1[Chunk 1<br/>128 samples]
        CHUNK2[Chunk 2<br/>128 samples]
        CHUNK3[Chunk N<br/>128 samples]
    end
    
    STREAM --> SOURCE --> WORKLET
    WORKLET --> CHUNK1
    WORKLET --> CHUNK2
    WORKLET --> CHUNK3
```

**Características de los Chunks:**

| Parámetro | Valor | Descripción |
|-----------|-------|-------------|
| Sample Rate | 16,000 Hz | Frecuencia de muestreo optimizada para voz |
| Samples por Chunk | 128 | Tamaño del buffer del AudioWorklet |
| Duración por Chunk | ~8 ms | 128 / 16000 = 0.008 segundos |
| Formato entrada | Float32 | Rango -1.0 a 1.0 |
| Formato salida | Int16 PCM | Rango -32768 a 32767 |
| Bytes por Chunk | 256 + 1 | 128 samples × 2 bytes + 1 byte header |

**Proceso de conversión en el AudioWorklet:**

```javascript
// 1. Recibe audio en Float32 (-1.0 a 1.0)
const channelData = input[0];  // 128 samples

// 2. Convierte a Int16 PCM (-32768 a 32767)
const pcm = new Int16Array(channelData.length);
for (let i = 0; i < channelData.length; i++) {
    let s = Math.max(-1, Math.min(1, channelData[i]));
    pcm[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
}

// 3. Envía al hilo principal
this.port.postMessage(pcm.buffer);
```

**Estructura del paquete enviado por WebSocket:**

```
┌─────────────┬────────────────────────────────────┐
│ Header      │ Audio Data                         │
│ (1 byte)    │ (256 bytes = 128 samples × 2)      │
├─────────────┼────────────────────────────────────┤
│ 0x01 = Mic  │ PCM Int16 Little-Endian            │
│ 0x02 = Sys  │                                    │
│ 0x00 = Mix  │                                    │
└─────────────┴────────────────────────────────────┘
Total: 257 bytes por chunk (~8ms de audio)
```

**Flujo temporal de chunks:**

```
Tiempo (ms):  0     8     16    24    32    40    ...
              │     │     │     │     │     │
Chunks:       ├──1──┼──2──┼──3──┼──4──┼──5──┼──...
              │     │     │     │     │     │
WebSocket:    ●─────●─────●─────●─────●─────●─────
              257B  257B  257B  257B  257B  257B
```

#### 2. Procesamiento en el Navegador
El audio se procesa usando **AudioWorklet** a 16kHz:
- Convierte de Float32 a Int16 (PCM)
- Agrega un byte de identificación de fuente
- Envía paquetes cada ~8ms por WebSocket

#### 3. Detección de Voz (VAD - Voice Activity Detection)
El servidor analiza cada frame de audio:
- Si detecta **voz**: acumula en un buffer
- Si detecta **silencio prolongado**: envía el buffer a transcribir

**Configuración del VAD:**

| Parámetro | Valor | Descripción |
|-----------|-------|-------------|
| `mode` | 2 | Sensibilidad del detector (0=menos estricto, 3=más estricto) |
| `min_voice_frames` | 4 | Frames mínimos de voz para considerar habla válida |
| `initial_silence_threshold` | 12 | Frames de silencio iniciales antes de transcribir |
| `min_silence_threshold` | 8 | Umbral mínimo de silencio (se adapta dinámicamente) |
| `max_silence_threshold` | 20 | Umbral máximo de silencio |

**Umbral dinámico de silencio:**

El sistema ajusta automáticamente el umbral de silencio según el patrón de habla:

```mermaid
graph LR
    subgraph "Umbral Dinámico"
        VOZ[Detecta VOZ] -->|threshold - 1| MIN[Mínimo: 8 frames]
        SIL[Detecta SILENCIO] -->|threshold + 1| MAX[Máximo: 20 frames]
    end
```

- **Habla continua**: El umbral baja (respuesta más rápida)
- **Habla pausada**: El umbral sube (evita cortes prematuros)

**Fórmula de decisión:**
```
¿Transcribir? = (silence_frames >= dynamic_threshold) AND (voice_frames > min_voice_frames)
```

Esto asegura que:
1. Haya suficiente silencio para confirmar fin de frase
2. Haya suficiente voz para evitar transcribir ruido

#### 4. Transcripción
Whisper procesa el audio acumulado:
- Convierte el buffer PCM a formato de audio
- Ejecuta el modelo de IA para generar texto
- Retorna el texto con timestamps

#### 5. Respuesta al Usuario
El servidor envía la transcripción:
- Texto transcrito
- Fuente del audio (micrófono/sistema)
- Latencia de procesamiento
- Timestamps de cada segmento

### Identificación de Fuentes de Audio

Cada transcripción indica de dónde proviene el audio, permitiendo identificar al interlocutor:

| Etiqueta | Color | Interlocutor | Fuente |
|----------|-------|--------------|--------|
| `[Micrófono]` | 🟢 Verde | Operador | Headset/Auriculares |
| `[Sistema]` | 🔵 Azul | Cliente | Softphone/VoIP |
| `[Mixto]` | ⚪ Gris | Ambos | Combinado |

**Ejemplo de transcripción:**
```
[Sistema]   [642 ms] Hola, tengo un problema con mi factura
[Micrófono] [598 ms] Buenos días, ¿me puede dar su número de cliente?
[Sistema]   [512 ms] Sí, es el 12345678
[Micrófono] [687 ms] Perfecto, déjeme revisar su cuenta
```

### Requisitos para el Operador

| Requisito | Descripción |
|-----------|-------------|
| Permiso de micrófono | ✅ Requerido para capturar voz del operador |
| Permiso de pantalla | ✅ Requerido para capturar audio del cliente |
| Marcar "Compartir audio" | ✅ Importante al seleccionar pantalla |
| Navegador | Chrome o Edge (recomendado) |
| Headset | Auriculares con micrófono para mejor calidad |

### Limitaciones Conocidas

1. **Audio del sistema**: Solo funciona en Chrome/Edge (no Firefox/Safari)
2. **Idioma**: Optimizado para español (configurable)
3. **Latencia**: ~500-900ms típico para frases cortas
4. **Precisión**: Depende de la calidad del audio y ruido ambiente

---

**Audio Realtime VAD** es una aplicación de transcripción de audio en tiempo real que combina:
- **Voice Activity Detection (VAD)** para detectar cuándo hay voz
- **Faster-Whisper** para transcribir el audio a texto
- **WebSocket** para comunicación bidireccional en tiempo real

La aplicación soporta múltiples fuentes de audio:
- 🎤 **Micrófono**: Captura audio del dispositivo de entrada
- 🖥️ **Sistema**: Captura audio reproducido en el sistema (altavoces)
- 🎤🖥️ **Ambos**: Captura simultánea con identificación de fuente

---

## 🏗️ Arquitectura General

```mermaid
graph TB
    subgraph Frontend["🌐 Frontend (Browser)"]
        UI[UI Manager]
        WS_CLIENT[WebSocket Client]
        AUDIO[Audio Capture Manager]
        WORKLET[AudioWorklet Processor]
    end
    
    subgraph Backend["🐍 Backend (Python)"]
        FASTAPI[FastAPI Server]
        CONTAINER[Dependency Container]
        SERVICE[Transcription Service]
        VAD[WebRTC VAD]
        WHISPER[Faster-Whisper]
        SESSION[Audio Session Manager]
    end
    
    UI --> AUDIO
    AUDIO --> WORKLET
    WORKLET --> WS_CLIENT
    WS_CLIENT <-->|WebSocket| FASTAPI
    FASTAPI --> CONTAINER
    CONTAINER --> SERVICE
    SERVICE --> VAD
    SERVICE --> WHISPER
    FASTAPI --> SESSION
```

---

## 📁 Estructura del Proyecto

```
audio-realtime-vad/
├── server.py                    # Punto de entrada del servidor
├── http_server.py              # Servidor HTTP para frontend
├── index.html                  # Página principal
├── Makefile                    # Comandos de ejecución
├── requirements.txt            # Dependencias Python
├── .env                        # Variables de entorno
│
├── src/                        # Código fuente backend
│   ├── __init__.py
│   ├── app.py                  # Aplicación FastAPI
│   ├── config.py               # Configuración centralizada
│   ├── container.py            # Contenedor de dependencias (DI)
│   ├── interfaces.py           # Interfaces/Contratos (Protocolos)
│   ├── logger.py               # Sistema de logging
│   │
│   ├── audio/                  # Módulo de gestión de audio
│   │   ├── session.py          # Sesión de audio individual
│   │   ├── session_manager.py  # Gestor de múltiples sesiones
│   │   └── sources.py          # Definición de fuentes de audio
│   │
│   ├── services/               # Servicios de negocio
│   │   └── transcription_service.py
│   │
│   ├── transcribers/           # Implementaciones de transcriptores
│   │   └── faster_whisper_transcriber.py
│   │
│   └── vad/                    # Implementaciones de VAD
│       └── webrtc_vad.py
│
└── static/                     # Archivos estáticos frontend
    ├── css/
    │   └── styles.css
    ├── js/
    │   ├── app.js              # Punto de entrada frontend
    │   ├── audio-capture.js    # Captura de audio
    │   ├── websocket-manager.js
    │   └── ui-manager.js
    └── worklets/
        └── audio-processor.js  # AudioWorklet para PCM
```

---

## 🔄 Flujo de Datos

### Flujo Completo de Transcripción

```mermaid
sequenceDiagram
    participant User as 👤 Usuario
    participant Browser as 🌐 Browser
    participant AudioWorklet as 🎵 AudioWorklet
    participant WebSocket as 📡 WebSocket
    participant FastAPI as 🐍 FastAPI
    participant VAD as 🎙️ VAD
    participant Whisper as 🤖 Whisper
    
    User->>Browser: Inicia captura
    Browser->>Browser: Solicita permisos de audio
    Browser->>AudioWorklet: Crea AudioContext (16kHz)
    
    loop Cada 128 samples (~8ms)
        AudioWorklet->>AudioWorklet: Convierte Float32 → PCM Int16
        AudioWorklet->>WebSocket: Envía [source_id][audio_data]
        WebSocket->>FastAPI: Binary message
        FastAPI->>FastAPI: Extrae source_id y audio
        FastAPI->>VAD: ¿Es voz?
        
        alt Es voz
            FastAPI->>FastAPI: Acumula en buffer
        else Es silencio prolongado
            FastAPI->>Whisper: Transcribe audio acumulado
            Whisper-->>FastAPI: Texto + latencia
            FastAPI-->>WebSocket: JSON response
            WebSocket-->>Browser: Actualiza UI
        end
    end
```

### Protocolo de Mensajes WebSocket

```mermaid
graph LR
    subgraph "Cliente → Servidor"
        A[1 byte: source_id] --> B[N bytes: audio PCM]
    end
    
    subgraph "Servidor → Cliente"
        C[JSON Response]
    end
```

**Source IDs:**
| ID | Hex | Nombre |
|----|-----|--------|
| 0 | `0x00` | Mixto |
| 1 | `0x01` | Micrófono |
| 2 | `0x02` | Sistema |

**Estructura de Respuesta JSON:**
```json
{
    "type": "transcript",
    "text": "Texto transcrito",
    "source": "micrófono",
    "latency_ms": 642.31,
    "server_ts": 1702135200.123,
    "segments": [
        {"start": 0.0, "end": 1.5, "text": "Texto"}
    ]
}
```

---

## 🧱 Arquitectura SOLID

La aplicación implementa los principios SOLID para facilitar el mantenimiento y la extensibilidad.

### Diagrama de Clases

```mermaid
classDiagram
    class ITranscriber {
        <<Protocol>>
        +transcribe(audio_bytes) TranscriptionResult
    }
    
    class IVoiceActivityDetector {
        <<Protocol>>
        +is_speech(frame, sample_rate) bool
    }
    
    class TranscriptionService {
        -_transcriber: ITranscriber
        -_vad: IVoiceActivityDetector
        -_executor: ThreadPoolExecutor
        +is_speech(frame) bool
        +transcribe(audio_bytes, source_name) TranscriptionResponse
        +transcribe_async(audio_bytes, source_name) TranscriptionResponse
    }
    
    class FasterWhisperTranscriber {
        -_model: WhisperModel
        -_config: TranscriberConfig
        +transcribe(audio_bytes) TranscriptionResult
    }
    
    class WebRTCVoiceDetector {
        -_vad: webrtcvad.Vad
        -_config: VADConfig
        +is_speech(frame, sample_rate) bool
    }
    
    class DependencyContainer {
        -_config: AppConfig
        -_transcriber: FasterWhisperTranscriber
        -_vad: WebRTCVoiceDetector
        +transcriber() FasterWhisperTranscriber
        +vad() WebRTCVoiceDetector
        +transcription_service() TranscriptionService
        +create_session_manager() AudioSessionManager
    }
    
    ITranscriber <|.. FasterWhisperTranscriber
    IVoiceActivityDetector <|.. WebRTCVoiceDetector
    TranscriptionService --> ITranscriber
    TranscriptionService --> IVoiceActivityDetector
    DependencyContainer --> FasterWhisperTranscriber
    DependencyContainer --> WebRTCVoiceDetector
    DependencyContainer --> TranscriptionService
```

### Principios Aplicados

| Principio | Aplicación |
|-----------|------------|
| **S** - Single Responsibility | Cada clase tiene una única responsabilidad (ej: `WebRTCVoiceDetector` solo detecta voz) |
| **O** - Open/Closed | Se pueden agregar nuevos transcriptores sin modificar `TranscriptionService` |
| **L** - Liskov Substitution | `FasterWhisperTranscriber` puede reemplazarse por cualquier `ITranscriber` |
| **I** - Interface Segregation | Interfaces pequeñas: `ITranscriber`, `IVoiceActivityDetector` |
| **D** - Dependency Inversion | `TranscriptionService` depende de abstracciones, no de implementaciones |

---

## 🎵 Gestión de Sesiones de Audio

### Diagrama de Estado VAD

```mermaid
stateDiagram-v2
    [*] --> Idle: Inicio
    
    Idle --> Listening: Audio recibido
    
    Listening --> VoiceDetected: VAD detecta voz
    Listening --> Listening: Sin voz
    
    VoiceDetected --> Accumulating: Continúa voz
    VoiceDetected --> SilenceCount: Silencio detectado
    
    Accumulating --> Accumulating: Más voz
    Accumulating --> SilenceCount: Silencio detectado
    
    SilenceCount --> Accumulating: Voz detectada
    SilenceCount --> Transcribe: Silencio >= threshold
    
    Transcribe --> Listening: Buffer limpio
    
    note right of VoiceDetected
        min_voice_frames = 4
        (evita falsos positivos)
    end note
    
    note right of SilenceCount
        dynamic_threshold adapta
        entre 8 y 20 frames
    end note
```

### Flujo de Sesiones Múltiples

```mermaid
graph TB
    subgraph "AudioSessionManager"
        SM[Session Manager]
        
        subgraph "Sessions"
            S0[Session 0x00<br/>Mixto]
            S1[Session 0x01<br/>Micrófono]
            S2[Session 0x02<br/>Sistema]
        end
    end
    
    PACKET[Paquete Audio] --> SM
    SM -->|source_id = 0x01| S1
    SM -->|source_id = 0x02| S2
    SM -->|source_id = 0x00| S0
    
    S1 --> BUFFER1[Buffer + VAD State]
    S2 --> BUFFER2[Buffer + VAD State]
    S0 --> BUFFER0[Buffer + VAD State]
```

---

## 🔧 Configuración

### Variables de Entorno (.env)

```bash
# Audio
AUDIO_SAMPLE_RATE=16000
AUDIO_FRAME_DURATION_MS=20

# VAD
VAD_MODE=2  # 0=menos estricto, 3=más estricto

# Whisper
WHISPER_MODEL=base
WHISPER_DEVICE=cpu
WHISPER_COMPUTE_TYPE=int8
WHISPER_LANGUAGE=es

# Servidor
SERVER_HOST=0.0.0.0
SERVER_PORT=8000
```

### Modelos de Whisper Disponibles

| Modelo | Parámetros | RAM (CPU) | Velocidad | Precisión |
|--------|------------|-----------|-----------|-----------|
| tiny | 39M | ~1GB | Muy rápido | Baja |
| base | 74M | ~1GB | Rápido | Media |
| small | 244M | ~2GB | Medio | Buena |
| medium | 769M | ~5GB | Lento | Muy buena |
| large-v3 | 1550M | ~10GB | Muy lento | Excelente |

---

## 🖥️ Frontend

### Arquitectura de Módulos

```mermaid
graph TB
    subgraph "Frontend Modules"
        APP[app.js<br/>Main Entry]
        WS[websocket-manager.js<br/>Conexión WebSocket]
        AUDIO[audio-capture.js<br/>Captura de Audio]
        UI[ui-manager.js<br/>Interfaz de Usuario]
        WORKLET[audio-processor.js<br/>AudioWorklet]
    end
    
    APP --> WS
    APP --> AUDIO
    APP --> UI
    AUDIO --> WORKLET
    AUDIO --> WS
```

### Flujo de Captura de Audio

```mermaid
graph LR
    subgraph "Fuentes de Audio"
        MIC[🎤 getUserMedia]
        SYS[🖥️ getDisplayMedia]
    end
    
    subgraph "AudioContext (16kHz)"
        MIC_SRC[MediaStreamSource]
        SYS_SRC[MediaStreamSource]
        PROC_MIC[AudioWorkletNode<br/>Mic Processor]
        PROC_SYS[AudioWorkletNode<br/>Sys Processor]
    end
    
    MIC --> MIC_SRC --> PROC_MIC
    SYS --> SYS_SRC --> PROC_SYS
    
    PROC_MIC -->|0x01 + PCM| WS[WebSocket]
    PROC_SYS -->|0x02 + PCM| WS
```

### AudioWorklet Processing

```javascript
// Conversión Float32 → Int16 PCM
const pcm = new Int16Array(channelData.length);
for (let i = 0; i < channelData.length; i++) {
    let s = Math.max(-1, Math.min(1, channelData[i]));
    pcm[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
}
```

---

## 🚀 Ejecución

### Comandos Make

```bash
# Iniciar backend + frontend
make run

# Solo backend (FastAPI en puerto 8000)
make backend

# Solo frontend (HTTP en puerto 5500)
make frontend
```

### Puertos

| Servicio | Puerto | Descripción |
|----------|--------|-------------|
| Backend (FastAPI) | 8000 | WebSocket + API |
| Frontend (HTTP) | 5500 | Archivos estáticos |

---

## 📊 Rendimiento

### Latencia Típica

| Componente | Latencia |
|------------|----------|
| AudioWorklet → WebSocket | ~1-5 ms |
| WebSocket → Server | ~1-10 ms |
| VAD Processing | ~1 ms |
| Whisper (base, CPU) | ~400-800 ms |
| **Total (frase corta)** | **~500-900 ms** |

### Optimizaciones Implementadas

1. **Thread Pool Executor**: Whisper se ejecuta en threads separados para no bloquear el event loop
2. **Lazy Loading**: Componentes se cargan solo cuando se necesitan
3. **Buffer Adaptativo**: El threshold de silencio se ajusta dinámicamente
4. **Audio Sampling**: 16kHz reduce el volumen de datos sin perder calidad para speech

---

## 🔌 Extensibilidad

### Agregar un Nuevo Transcriptor

1. Implementar la interfaz `ITranscriber`:

```python
from src.interfaces import TranscriptionResult

class MyTranscriber:
    def transcribe(self, audio_bytes: bytes) -> TranscriptionResult:
        # Implementación
        return TranscriptionResult(
            text="...",
            latency_ms=0.0,
            segments=[]
        )
```

2. Modificar `DependencyContainer`:

```python
@property
def transcriber(self) -> MyTranscriber:
    if self._transcriber is None:
        self._transcriber = MyTranscriber(self._config.transcriber)
    return self._transcriber
```

### Agregar un Nuevo VAD

1. Implementar la interfaz `IVoiceActivityDetector`:

```python
class MyVAD:
    def is_speech(self, frame: bytes, sample_rate: int) -> bool:
        # Implementación
        return True
```

2. Modificar `DependencyContainer` de forma similar.

---

## 📝 Logging

El sistema usa el módulo `logging` de Python con formato estructurado:

```
2025-12-09 15:45:46 | INFO     | container            | Inicializando transcriptor...
2025-12-09 15:45:46 | INFO     | transcriber          | Cargando modelo Whisper: base
2025-12-09 15:45:47 | INFO     | app                  | [micrófono] "Hola" (642.31ms)
```

### Loggers Disponibles

| Logger | Descripción |
|--------|-------------|
| `app` | Servidor WebSocket |
| `container` | Inyección de dependencias |
| `transcriber` | Whisper |
| `vad` | Voice Activity Detection |

---

## 🛠️ Tecnologías Utilizadas

### Backend
- **Python 3.11+**
- **FastAPI** - Framework web async
- **Uvicorn** - Servidor ASGI
- **Faster-Whisper** - Transcripción de audio
- **WebRTC VAD** - Detección de actividad de voz
- **NumPy** - Procesamiento de audio

### Frontend
- **JavaScript ES6+** (módulos nativos)
- **Web Audio API** - AudioContext, AudioWorklet
- **WebSocket API** - Comunicación en tiempo real
- **Screen Capture API** - Captura de audio del sistema

---

## 📄 Licencia

Este proyecto es de uso interno/educativo.

---

*Documentación generada el 10 de Diciembre de 2025*
