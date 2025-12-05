/**
 * Audio Capture Manager
 * Maneja la captura y procesamiento de audio usando AudioWorklet
 */
class AudioCaptureManager {
    constructor(webSocketManager) {
        this.ws = webSocketManager;
        this.micStream = null;
        this.systemStream = null;
        this.audioContext = null;
        this.micSource = null;
        this.systemSource = null;
        this.merger = null;
        this.processor = null;
        this.isCapturing = false;
    }

    async start(audioSource = 'microphone') {
        if (!this.ws.isOpen()) {
            throw new Error('WebSocket no está conectado');
        }

        try {
            // Crear contexto de audio
            this.audioContext = new AudioContext({ sampleRate: 16000 });

            // Capturar según la fuente seleccionada
            if (audioSource === 'microphone') {
                await this.captureMicrophone();
            } else if (audioSource === 'system') {
                await this.captureSystem();
            } else if (audioSource === 'both') {
                await this.captureBoth();
            }

            // Cargar el AudioWorklet
            await this.audioContext.audioWorklet.addModule('static/worklets/audio-processor.js');
            this.processor = new AudioWorkletNode(this.audioContext, 'audio-processor');

            // Configurar el procesador
            this.setupProcessor();

            this.isCapturing = true;
            return true;
        } catch (error) {
            console.error('Error al iniciar captura:', error);
            this.cleanup();
            throw error;
        }
    }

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

    async captureSystem() {
        this.systemStream = await navigator.mediaDevices.getDisplayMedia({
            video: {
                displaySurface: "monitor",
                width: 1,
                height: 1
            },
            audio: {
                echoCancellation: false,
                noiseSuppression: false,
                autoGainControl: false
            }
        });
        
        // Detener el video inmediatamente (solo queremos audio)
        const videoTrack = this.systemStream.getVideoTracks()[0];
        if (videoTrack) {
            videoTrack.stop();
            this.systemStream.removeTrack(videoTrack);
        }
        
        this.systemSource = this.audioContext.createMediaStreamSource(this.systemStream);
    }

    async captureBoth() {
        await this.captureMicrophone();
        await this.captureSystem();
        
        // Mezclar ambas fuentes en un solo canal usando GainNodes
        const micGain = this.audioContext.createGain();
        const sysGain = this.audioContext.createGain();
        this.merger = this.audioContext.createGain();
        
        // Volumen balanceado para cada fuente
        micGain.gain.value = 0.7;
        sysGain.gain.value = 0.7;
        
        // Conectar fuentes -> gains -> merger
        this.micSource.connect(micGain);
        this.systemSource.connect(sysGain);
        micGain.connect(this.merger);
        sysGain.connect(this.merger);
    }

    setupProcessor() {
        // Recibir datos del worklet y enviar por WebSocket
        this.processor.port.onmessage = (event) => {
            if (!this.ws.isOpen()) {
                this.stop();
                return;
            }

            try {
                // Enviar audio binario directamente
                this.ws.send(event.data);
            } catch (error) {
                console.error('Error al enviar audio:', error);
                this.stop();
            }
        };

        // Conectar la fuente apropiada al procesador
        if (this.merger) {
            // Ambas fuentes
            this.merger.connect(this.processor);
        } else if (this.micSource) {
            // Solo micrófono
            this.micSource.connect(this.processor);
        } else if (this.systemSource) {
            // Solo sistema
            this.systemSource.connect(this.processor);
        }

        this.processor.connect(this.audioContext.destination);
    }

    stop() {
        this.cleanup();
        this.isCapturing = false;
    }

    cleanup() {
        if (this.processor) {
            this.processor.disconnect();
            this.processor = null;
        }

        if (this.merger) {
            this.merger.disconnect();
            this.merger = null;
        }

        if (this.micSource) {
            this.micSource.disconnect();
            this.micSource = null;
        }

        if (this.systemSource) {
            this.systemSource.disconnect();
            this.systemSource = null;
        }

        if (this.audioContext) {
            this.audioContext.close();
            this.audioContext = null;
        }

        if (this.micStream) {
            this.micStream.getTracks().forEach(track => track.stop());
            this.micStream = null;
        }

        if (this.systemStream) {
            this.systemStream.getTracks().forEach(track => track.stop());
            this.systemStream = null;
        }
    }

    getState() {
        return this.isCapturing;
    }
}

export default AudioCaptureManager;
