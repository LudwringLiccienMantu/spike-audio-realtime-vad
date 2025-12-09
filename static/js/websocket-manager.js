/**
 * WebSocket Manager
 * Maneja la conexión WebSocket con reconexión automática
 */
class WebSocketManager {
    constructor(url, maxReconnectAttempts = 5) {
        this.url = url;
        this.maxReconnectAttempts = maxReconnectAttempts;
        this.reconnectAttempts = 0;
        this.socket = null;
        this.onMessageCallback = null;
        this.onStatusChangeCallback = null;
    }

    connect() {
        console.log('🔌 Conectando a WebSocket:', this.url);
        
        try {
            this.socket = new WebSocket(this.url);
        } catch (error) {
            console.error('❌ Error al crear WebSocket:', error);
            this.updateStatus('disconnected', '⚠️ Error al crear conexión');
            return;
        }

        this.socket.onopen = () => {
            console.log('✅ WebSocket conectado');
            this.reconnectAttempts = 0;
            this.updateStatus('connected', '✅ Conectado al servidor');
        };

        this.socket.onclose = (event) => {
            console.log('🔌 WebSocket cerrado:', event.code, event.reason);
            this.updateStatus('disconnected', '❌ Desconectado del servidor');
            this.attemptReconnect();
        };

        this.socket.onerror = (error) => {
            console.error('❌ Error en WebSocket:', error);
            this.updateStatus('disconnected', '⚠️ Error en la conexión');
        };

        this.socket.onmessage = (event) => {
            if (this.onMessageCallback) {
                const data = JSON.parse(event.data);
                this.onMessageCallback(data);
            }
        };
    }

    attemptReconnect() {
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            this.updateStatus('reconnecting', 
                `🔄 Reconectando (${this.reconnectAttempts}/${this.maxReconnectAttempts})...`);
            setTimeout(() => this.connect(), 2000);
        } else {
            this.updateStatus('disconnected', '⚠️ Error de conexión. Recarga la página.');
        }
    }

    send(data) {
        if (this.socket && this.socket.readyState === WebSocket.OPEN) {
            this.socket.send(data);
            return true;
        }
        return false;
    }

    isOpen() {
        return this.socket && this.socket.readyState === WebSocket.OPEN;
    }

    onMessage(callback) {
        this.onMessageCallback = callback;
    }

    onStatusChange(callback) {
        this.onStatusChangeCallback = callback;
    }

    updateStatus(status, message) {
        if (this.onStatusChangeCallback) {
            this.onStatusChangeCallback(status, message);
        }
    }

    close() {
        if (this.socket) {
            this.socket.close();
        }
    }
}

export default WebSocketManager;
