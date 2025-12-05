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
        this.ws = new WebSocketManager('ws://localhost:8000/ws/audio');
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
            this.ui.addTranscript(data.text, data.latency_ms);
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
            
            await this.audio.start();
            
            this.ui.updateButton(true);
            this.ui.updateStatus('capturing', '🎤 Capturando audio...');
            this.ui.setButtonDisabled(false);
        } catch (error) {
            console.error('Error al iniciar captura:', error);
            this.ui.showError('Error al acceder al micrófono: ' + error.message);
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
