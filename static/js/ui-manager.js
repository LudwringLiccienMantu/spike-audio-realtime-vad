/**
 * UI Manager
 * Maneja las actualizaciones de la interfaz de usuario
 */
class UIManager {
    constructor() {
        this.statusBar = document.getElementById('status-bar');
        this.toggleButton = document.getElementById('toggle-button');
        this.transcriptionLog = document.getElementById('transcription-log');
    }

    updateStatus(status, message) {
        this.statusBar.textContent = message;
        
        // Remover todas las clases de estado
        this.statusBar.classList.remove('connected', 'capturing', 'disconnected', 'reconnecting');
        
        // Agregar la clase correspondiente
        this.statusBar.classList.add(status);
    }

    updateButton(isCapturing) {
        if (isCapturing) {
            this.toggleButton.textContent = 'Detener Captura';
            this.toggleButton.classList.remove('btn-primary');
            this.toggleButton.classList.add('btn-danger');
        } else {
            this.toggleButton.textContent = 'Iniciar Captura';
            this.toggleButton.classList.remove('btn-danger');
            this.toggleButton.classList.add('btn-primary');
        }
    }

    addTranscript(text, latency, source = null) {
        const entry = document.createElement('div');
        entry.className = 'transcript-entry';
        
        // Agregar etiqueta de fuente si está disponible
        if (source) {
            const sourceSpan = document.createElement('span');
            sourceSpan.className = `transcript-source source-${source.replace('ó', 'o')}`;
            sourceSpan.textContent = `[${source.charAt(0).toUpperCase() + source.slice(1)}]`;
            entry.appendChild(sourceSpan);
        }
        
        const timeSpan = document.createElement('span');
        timeSpan.className = 'transcript-time';
        timeSpan.textContent = `[${latency} ms]`;
        
        const textSpan = document.createElement('span');
        textSpan.className = 'transcript-text';
        textSpan.textContent = text;
        
        entry.appendChild(timeSpan);
        entry.appendChild(textSpan);
        
        this.transcriptionLog.appendChild(entry);
        
        // Auto-scroll al final
        this.transcriptionLog.scrollTop = this.transcriptionLog.scrollHeight;
    }

    clearTranscripts() {
        this.transcriptionLog.innerHTML = '';
    }

    showError(message) {
        alert(message);
    }

    setButtonDisabled(disabled) {
        this.toggleButton.disabled = disabled;
    }
}

export default UIManager;
