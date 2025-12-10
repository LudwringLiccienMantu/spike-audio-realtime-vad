"""
Gestor de WebSocket para la aplicación Flet.

Maneja la conexión WebSocket con reconexión automática.
"""
import asyncio
import json
from typing import Optional, Callable, Any
from dataclasses import dataclass
from enum import Enum

try:
    import websockets
    from websockets.exceptions import ConnectionClosed
    WEBSOCKETS_AVAILABLE = True
except ImportError:
    WEBSOCKETS_AVAILABLE = False
    print("⚠️ websockets no está instalado")


class ConnectionStatus(Enum):
    """Estados de conexión."""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    RECONNECTING = "reconnecting"
    CAPTURING = "capturing"


@dataclass
class WebSocketConfig:
    """Configuración del WebSocket."""
    url: str = "ws://localhost:8000/ws/audio"
    max_reconnect_attempts: int = 5
    reconnect_delay: float = 2.0


class WebSocketManager:
    """
    Gestor de conexión WebSocket.
    
    Maneja la conexión, reconexión automática y envío/recepción de mensajes.
    """
    
    def __init__(self, config: Optional[WebSocketConfig] = None):
        self.config = config or WebSocketConfig()
        self.websocket: Optional[Any] = None
        self.status = ConnectionStatus.DISCONNECTED
        self.reconnect_attempts = 0
        
        # Callbacks
        self._on_message: Optional[Callable[[dict], None]] = None
        self._on_status_change: Optional[Callable[[ConnectionStatus, str], None]] = None
        self._listen_task: Optional[asyncio.Task] = None
        self._should_reconnect = True
    
    def on_message(self, callback: Callable[[dict], None]):
        """Establece el callback para mensajes recibidos."""
        self._on_message = callback
    
    def on_status_change(self, callback: Callable[[ConnectionStatus, str], None]):
        """Establece el callback para cambios de estado."""
        self._on_status_change = callback
    
    async def connect(self) -> bool:
        """
        Conecta al servidor WebSocket.
        
        Returns:
            True si la conexión fue exitosa
        """
        if not WEBSOCKETS_AVAILABLE:
            raise RuntimeError("websockets no está instalado")
        
        self._should_reconnect = True
        self._update_status(ConnectionStatus.CONNECTING, "🔄 Conectando al servidor...")
        
        try:
            self.websocket = await websockets.connect(
                self.config.url,
                ping_interval=30,
                ping_timeout=10,
            )
            
            self.reconnect_attempts = 0
            self._update_status(ConnectionStatus.CONNECTED, "✅ Conectado al servidor")
            
            # Esperar mensaje ready
            response = await self.websocket.recv()
            data = json.loads(response)
            if data.get("status") == "ready":
                print("✅ Servidor listo")
            
            # Iniciar escucha en background
            self._listen_task = asyncio.create_task(self._listen_messages())
            
            return True
            
        except Exception as e:
            print(f"❌ Error de conexión: {e}")
            self._update_status(ConnectionStatus.DISCONNECTED, f"❌ Error: {str(e)}")
            await self._attempt_reconnect()
            return False
    
    async def _listen_messages(self):
        """Escucha mensajes del WebSocket."""
        try:
            async for message in self.websocket:
                try:
                    data = json.loads(message)
                    if self._on_message:
                        self._on_message(data)
                except json.JSONDecodeError as e:
                    print(f"⚠️ Error decodificando mensaje: {e}")
                    
        except ConnectionClosed as e:
            print(f"🔌 Conexión cerrada: {e}")
            self._update_status(ConnectionStatus.DISCONNECTED, "❌ Desconectado del servidor")
            if self._should_reconnect:
                await self._attempt_reconnect()
        except Exception as e:
            print(f"❌ Error en escucha: {e}")
            self._update_status(ConnectionStatus.DISCONNECTED, f"❌ Error: {str(e)}")
    
    async def _attempt_reconnect(self):
        """Intenta reconectar al servidor."""
        if not self._should_reconnect:
            return
            
        if self.reconnect_attempts < self.config.max_reconnect_attempts:
            self.reconnect_attempts += 1
            self._update_status(
                ConnectionStatus.RECONNECTING,
                f"🔄 Reconectando ({self.reconnect_attempts}/{self.config.max_reconnect_attempts})..."
            )
            await asyncio.sleep(self.config.reconnect_delay)
            await self.connect()
        else:
            self._update_status(
                ConnectionStatus.DISCONNECTED,
                "⚠️ Error de conexión. Reinicia la aplicación."
            )
    
    async def send(self, data: bytes) -> bool:
        """
        Envía datos binarios por el WebSocket.
        
        Args:
            data: Datos a enviar
            
        Returns:
            True si el envío fue exitoso
        """
        if not self.is_open:
            return False
        
        try:
            await self.websocket.send(data)
            return True
        except Exception as e:
            print(f"❌ Error al enviar: {e}")
            return False
    
    async def send_json(self, data: dict) -> bool:
        """
        Envía datos JSON por el WebSocket.
        
        Args:
            data: Diccionario a enviar como JSON
            
        Returns:
            True si el envío fue exitoso
        """
        if not self.is_open:
            return False
        
        try:
            await self.websocket.send(json.dumps(data))
            return True
        except Exception as e:
            print(f"❌ Error al enviar JSON: {e}")
            return False
    
    async def close(self):
        """Cierra la conexión WebSocket."""
        self._should_reconnect = False
        
        if self._listen_task:
            self._listen_task.cancel()
            try:
                await self._listen_task
            except asyncio.CancelledError:
                pass
            self._listen_task = None
        
        if self.websocket:
            try:
                await self.websocket.close()
            except Exception as e:
                print(f"⚠️ Error al cerrar conexión: {e}")
            finally:
                self.websocket = None
        
        self._update_status(ConnectionStatus.DISCONNECTED, "🔌 Desconectado")
    
    @property
    def is_open(self) -> bool:
        """Retorna True si la conexión está abierta."""
        return (
            self.websocket is not None and
            not self.websocket.closed
        )
    
    def _update_status(self, status: ConnectionStatus, message: str):
        """Actualiza el estado y notifica al callback."""
        self.status = status
        if self._on_status_change:
            self._on_status_change(status, message)
