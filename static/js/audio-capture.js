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
        this.micProcessor = null;
        this.sysProcessor = null;
        this.separateChannels = false;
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
            
            // Crear procesador solo si no es modo dual
            if (!this.separateChannels) {
                this.processor = new AudioWorkletNode(this.audioContext, 'audio-processor');
            }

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
        try {
            this.systemStream = await navigator.mediaDevices.getDisplayMedia({
                video: {
                    displaySurface: "monitor",
                    width: 1,
                    height: 1
                },
                audio: true,  // Solicitar audio del sistema
                systemAudio: "include",  // Chrome 105+
                selfBrowserSurface: "exclude",
                surfaceSwitching: "exclude"
            });
            
            // Verificar que hay audio track disponible
            const audioTracks = this.systemStream.getAudioTracks();
            console.log('Audio tracks del sistema:', audioTracks.length, audioTracks);
            
            if (audioTracks.length === 0) {
                throw new Error('No se pudo capturar audio del sistema. Asegúrate de marcar "Compartir audio del sistema" en el diálogo.');
            }
            
            // Detener el video inmediatamente (solo queremos audio)
            const videoTrack = this.systemStream.getVideoTracks()[0];
            if (videoTrack) {
                videoTrack.stop();
                this.systemStream.removeTrack(videoTrack);
            }
            
            this.systemSource = this.audioContext.createMediaStreamSource(this.systemStream);
            console.log('✅ Audio del sistema capturado correctamente');
            
        } catch (error) {
            console.error('Error capturando audio del sistema:', error);
            throw new Error('Error al capturar audio del sistema: ' + error.message);
        }
    }

    async captureBoth() {
        await this.captureMicrophone();
        await this.captureSystem();
        
        // En modo "both", usamos procesadores separados para cada fuente
        // Se configurarán en setupProcessor()
        this.separateChannels = true;
    }

    setupProcessor() {
        if (this.separateChannels) {
            // Modo dual: procesadores separados para cada fuente
            this.setupDualProcessors();
        } else {
            // Modo single: un solo procesador
            this.setupSingleProcessor();
        }
    }

    async setupDualProcessors() {
        // Crear procesador para micrófono
        this.micProcessor = new AudioWorkletNode(this.audioContext, 'audio-processor');
        let micPacketCount = 0;
        this.micProcessor.port.onmessage = (event) => {
            if (!this.ws.isOpen()) {
                this.stop();
                return;
            }
            micPacketCount++;
            if (micPacketCount % 50 === 1) {
                console.log(`[MIC] Paquete #${micPacketCount}, tamaño: ${event.data.byteLength} bytes`);
            }
            // Enviar con prefijo de fuente
            const header = new Uint8Array([0x01]); // 0x01 = micrófono
            const audioData = new Uint8Array(event.data);
            const combined = new Uint8Array(header.length + audioData.length);
            combined.set(header);
            combined.set(audioData, header.length);
            this.ws.send(combined.buffer);
        };
        this.micSource.connect(this.micProcessor);
        this.micProcessor.connect(this.audioContext.destination);
        console.log('✅ Procesador de micrófono configurado');

        // Crear procesador para sistema
        this.sysProcessor = new AudioWorkletNode(this.audioContext, 'audio-processor');
        let sysPacketCount = 0;
        this.sysProcessor.port.onmessage = (event) => {
            if (!this.ws.isOpen()) {
                this.stop();
                return;
            }
            sysPacketCount++;
            if (sysPacketCount % 50 === 1) {
                console.log(`[SISTEMA] Paquete #${sysPacketCount}, tamaño: ${event.data.byteLength} bytes`);
            }
            // Enviar con prefijo de fuente
            const header = new Uint8Array([0x02]); // 0x02 = sistema
            const audioData = new Uint8Array(event.data);
            const combined = new Uint8Array(header.length + audioData.length);
            combined.set(header);
            combined.set(audioData, header.length);
            this.ws.send(combined.buffer);
        };
        this.systemSource.connect(this.sysProcessor);
        this.sysProcessor.connect(this.audioContext.destination);
        console.log('✅ Procesador de sistema configurado');
    }

    setupSingleProcessor() {
        let packetCount = 0;
        const sourceType = this.micSource ? 'MIC' : (this.systemSource ? 'SISTEMA' : 'DESCONOCIDO');
        
        // Recibir datos del worklet y enviar por WebSocket
        this.processor.port.onmessage = (event) => {
            if (!this.ws.isOpen()) {
                this.stop();
                return;
            }

            try {
                packetCount++;
                if (packetCount % 50 === 1) {
                    console.log(`[${sourceType}] Paquete #${packetCount}, tamaño: ${event.data.byteLength} bytes`);
                }
                
                // Enviar con prefijo según la fuente activa
                let sourceId = 0x00; // default/mixed
                if (this.micSource && !this.systemSource) {
                    sourceId = 0x01; // micrófono
                } else if (this.systemSource && !this.micSource) {
                    sourceId = 0x02; // sistema
                }
                
                const header = new Uint8Array([sourceId]);
                const audioData = new Uint8Array(event.data);
                const combined = new Uint8Array(header.length + audioData.length);
                combined.set(header);
                combined.set(audioData, header.length);
                this.ws.send(combined.buffer);
            } catch (error) {
                console.error('Error al enviar audio:', error);
                this.stop();
            }
        };

        // Conectar la fuente apropiada al procesador
        if (this.merger) {
            // Ambas fuentes
            this.merger.connect(this.processor);
            console.log('✅ Procesador conectado a merger (ambas fuentes)');
        } else if (this.micSource) {
            // Solo micrófono
            this.micSource.connect(this.processor);
            console.log('✅ Procesador conectado a micrófono');
        } else if (this.systemSource) {
            // Solo sistema
            this.systemSource.connect(this.processor);
            console.log('✅ Procesador conectado a sistema');
        } else {
            console.error('❌ No hay fuente de audio disponible para conectar');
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

        if (this.micProcessor) {
            this.micProcessor.disconnect();
            this.micProcessor = null;
        }

        if (this.sysProcessor) {
            this.sysProcessor.disconnect();
            this.sysProcessor = null;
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

        this.separateChannels = false;
    }

    getState() {
        return this.isCapturing;
    }
}

export default AudioCaptureManager;
