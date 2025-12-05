class AudioProcessor extends AudioWorkletProcessor {
    process(inputs, outputs, parameters) {
        const input = inputs[0];
        if (input.length > 0) {
            // Siempre usar el primer canal (mono)
            const channelData = input[0];
            
            // Convertir Float32Array a Int16Array (PCM)
            const pcm = new Int16Array(channelData.length);
            for (let i = 0; i < channelData.length; i++) {
                let s = Math.max(-1, Math.min(1, channelData[i]));
                pcm[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
            }
            
            // Enviar los datos al thread principal
            this.port.postMessage(pcm.buffer, [pcm.buffer]);
        }
        
        return true;
    }
}

registerProcessor('audio-processor', AudioProcessor);
