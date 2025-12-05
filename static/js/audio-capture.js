/**
 * Audio Capture Manager
 * Maneja la captura y procesamiento de audio usando AudioWorklet
 */
class AudioCaptureManager {
    constructor(webSocketManager) {
        this.ws = webSocketManager;
        this.stream = null;
        this.audioContext = null;
        this.source = null;
        this.processor = null;
        this.isCapturing = false;
    }

    async start() {
        if (!this.ws.isOpen()) {
            throw new Error('WebSocket no está conectado');
        }

        try {
            // Solicitar acceso al micrófono
            this.stream = await navigator.mediaDevices.getUserMedia({ 
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                } 
            });

            // Crear contexto de audio
            this.audioContext = new AudioContext({ sampleRate: 16000 });

            // Cargar el AudioWorklet
            await this.audioContext.audioWorklet.addModule('static/worklets/audio-processor.js');

            // Crear nodos de audio
            this.source = this.audioContext.createMediaStreamSource(this.stream);
            this.processor = new AudioWorkletNode(this.audioContext, 'audio-processor');

            // Recibir datos del worklet y enviar por WebSocket
            this.processor.port.onmessage = (event) => {
                if (!this.ws.isOpen()) {
                    this.stop();
                    return;
                }

                try {
                    this.ws.send(event.data);
                } catch (error) {
                    console.error('Error al enviar audio:', error);
                    this.stop();
                }
            };

            // Conectar nodos
            this.source.connect(this.processor);
            this.processor.connect(this.audioContext.destination);

            this.isCapturing = true;
            return true;
        } catch (error) {
            console.error('Error al iniciar captura:', error);
            this.cleanup();
            throw error;
        }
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

        if (this.source) {
            this.source.disconnect();
            this.source = null;
        }

        if (this.audioContext) {
            this.audioContext.close();
            this.audioContext = null;
        }

        if (this.stream) {
            this.stream.getTracks().forEach(track => track.stop());
            this.stream = null;
        }
    }

    getState() {
        return this.isCapturing;
    }
}

export default AudioCaptureManager;
