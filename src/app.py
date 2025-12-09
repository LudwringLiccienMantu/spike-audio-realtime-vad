"""
Aplicación FastAPI - Servidor WebSocket para transcripción en tiempo real.

Single Responsibility Principle (SRP): 
- Este módulo solo se encarga de la capa HTTP/WebSocket
- La lógica de negocio está delegada a los servicios

Dependency Inversion Principle (DIP):
- Depende de abstracciones a través del contenedor de dependencias
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .container import get_container
from .config import config
from .logger import get_logger, setup_logging

# Configurar logging al importar el módulo
setup_logging("INFO")
logger = get_logger("app")


def create_app() -> FastAPI:
    """
    Factory para crear la aplicación FastAPI.
    
    Este patrón permite:
    - Crear múltiples instancias para testing
    - Configuración flexible
    """
    app = FastAPI(
        title="Audio Realtime VAD",
        description="Servidor de transcripción de audio en tiempo real",
        version="1.0.0"
    )
    
    # Configurar CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.server.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Registrar rutas
    register_routes(app)
    
    return app


def register_routes(app: FastAPI) -> None:
    """Registra las rutas de la aplicación."""
    
    @app.websocket("/ws/audio")
    async def websocket_audio(ws: WebSocket) -> None:
        """
        WebSocket para recibir audio y enviar transcripciones.
        
        Protocolo:
        - Cliente envía: bytes con formato [source_id (1 byte)][audio_data (N bytes)]
        - Servidor envía: JSON con transcripción
        """
        await ws.accept()
        
        # Obtener dependencias del contenedor
        container = get_container()
        service = container.transcription_service
        session_manager = container.create_session_manager()
        
        # Contadores para debug
        packet_counts = {0x00: 0, 0x01: 0, 0x02: 0}
        source_names = {0x00: "mixto", 0x01: "micrófono", 0x02: "sistema"}
        
        await ws.send_json({"status": "ready"})
        logger.info("WebSocket conectado, esperando audio...")
        
        try:
            while True:
                msg = await ws.receive_bytes()
                
                # Validar mensaje mínimo
                if len(msg) < 2:
                    continue
                
                # Extraer fuente y datos de audio
                source_id = msg[0]
                audio_data = msg[1:]
                
                # Debug: contar paquetes por fuente
                if source_id in packet_counts:
                    packet_counts[source_id] += 1
                    if packet_counts[source_id] % 100 == 1:
                        logger.debug(
                            f"[{source_names.get(source_id, 'desconocido')}] "
                            f"Paquete #{packet_counts[source_id]}, {len(audio_data)} bytes"
                        )
                
                # Obtener sesión para esta fuente
                session = session_manager.get_session(source_id)
                session.add_audio(audio_data)
                
                # Procesar frames
                for frame in session.get_frames():
                    is_speech = service.is_speech(frame)
                    should_transcribe, buffered_audio = session.process_frame(frame, is_speech)
                    
                    if should_transcribe and buffered_audio:
                        logger.info(
                            f"Transcribiendo audio de [{session.source_name}], "
                            f"{len(buffered_audio)} bytes..."
                        )
                        
                        # Transcribir y enviar resultado
                        response = await service.transcribe_async(
                            buffered_audio,
                            session.source_name
                        )
                        
                        if response.text:
                            logger.info(
                                f"[{session.source_name}] \"{response.text}\" "
                                f"({response.latency_ms}ms)"
                            )
                        
                        await ws.send_json({
                            "type": "transcript",
                            "text": response.text,
                            "source": response.source,
                            "latency_ms": response.latency_ms,
                            "server_ts": response.server_ts,
                            "segments": response.segments
                        })
        
        except WebSocketDisconnect:
            logger.info("Cliente desconectado")
            session_manager.reset_all()


# Crear instancia de la aplicación
app = create_app()
