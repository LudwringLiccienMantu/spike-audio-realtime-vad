/**
 * App Main
 * Punto de entrada principal de la aplicación
 */
import WebSocketManager from './websocket-manager.js';
import AudioCaptureManager from './audio-capture.js';
import UIManager from './ui-manager.js';

class TranscriptionApp {
    constructor() {
        this.ui = new UIManager();
        // Usar el mismo host pero con puerto 8000 para WebSocket
        const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsHost = window.location.hostname;
        const wsUrl = `${wsProtocol}//${wsHost}:8000/ws/audio`;
        console.log('WebSocket URL:', wsUrl);
        
        this.ws = new WebSocketManager(wsUrl);
        this.audio = new AudioCaptureManager(this.ws);
        
        this.initialize();
    }

    initialize() {
        // Configurar callbacks del WebSocket
        this.ws.onStatusChange((status, message) => {
            this.ui.updateStatus(status, message);
            
            // Si se desconecta mientras captura, detener
            if (status === 'disconnected' && this.audio.getState()) {
                this.stopCapture();
            }
        });

        this.ws.onMessage((data) => {
            this.handleMessage(data);
        });

        // Configurar botón de toggle
        const toggleButton = document.getElementById('toggle-button');
        toggleButton.addEventListener('click', () => this.toggleCapture());

        // Conectar WebSocket
        this.ws.connect();
    }

    handleMessage(data) {
        if (data.type === 'transcript' && data.text) {
            this.ui.addTranscript(data.text, data.latency_ms, data.source);
        }
    }

    async toggleCapture() {
        if (this.audio.getState()) {
            this.stopCapture();
        } else {
            await this.startCapture();
        }
    }

    async startCapture() {
        try {
            this.ui.setButtonDisabled(true);
            
            // Obtener la fuente de audio seleccionada
            const audioSource = document.getElementById('audio-source').value;
            
            await this.audio.start(audioSource);
            
            this.ui.updateButton(true);
            
            // Actualizar el mensaje según la fuente
            let statusMessage = '🎤 Capturando audio...';
            if (audioSource === 'system') {
                statusMessage = '🖥️ Capturando audio del sistema...';
            } else if (audioSource === 'both') {
                statusMessage = '🎤🖥️ Capturando micrófono y sistema...';
            }
            
            this.ui.updateStatus('capturing', statusMessage);
            this.ui.setButtonDisabled(false);
        } catch (error) {
            console.error('Error al iniciar captura:', error);
            let errorMsg = 'Error al acceder al audio: ' + error.message;
            if (error.name === 'NotAllowedError') {
                errorMsg = 'Permiso denegado. Por favor, permite el acceso al audio.';
            }
            this.ui.showError(errorMsg);
            this.ui.setButtonDisabled(false);
        }
    }

    stopCapture() {
        this.audio.stop();
        this.ui.updateButton(false);
        
        // Restaurar estado de conexión
        if (this.ws.isOpen()) {
            this.ui.updateStatus('connected', '✅ Conectado al servidor');
        }
    }
}

// Inicializar la aplicación cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', () => {
    new TranscriptionApp();
});
