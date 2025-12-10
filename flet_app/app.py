"""
Aplicación Flet completa con captura de audio real.

Esta versión integra todos los componentes:
- UI con componentes personalizados
- WebSocket para comunicación con el servidor
- Captura de audio real (si sounddevice está disponible)
"""
import flet as ft
import asyncio
from typing import Optional

from ui_components import (
    Header, Footer, StatusBar, CaptureButton,
    AudioSourceSelector, TranscriptionSection, ThemeColors
)
from websocket_manager import WebSocketManager, WebSocketConfig, ConnectionStatus
from audio_capture import get_audio_manager, AudioSource, AudioConfig


class TranscriptionApp:
    """Aplicación principal de transcripción en tiempo real."""
    
    def __init__(self, page: ft.Page):
        self.page = page
        
        # Gestores
        self.ws_manager = WebSocketManager(WebSocketConfig(
            url="ws://localhost:8000/ws/audio",
            max_reconnect_attempts=5,
        ))
        
        self.audio_manager = get_audio_manager(AudioConfig(
            sample_rate=16000,
            channels=1,
            blocksize=1024,
        ))
        
        # Estado
        self.is_capturing = False
        
        # Configurar
        self.setup_page()
        self.create_ui()
        self.setup_callbacks()
        
        # Conectar al servidor
        self.page.run_task(self.connect)
    
    def setup_page(self):
        """Configura la página."""
        self.page.title = "Transcripción en Tiempo Real"
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.page.padding = 20
        self.page.window.width = 900
        self.page.window.height = 700
        self.page.window.min_width = 600
        self.page.window.min_height = 500
        
        self.page.theme = ft.Theme(
            color_scheme=ft.ColorScheme(
                primary=ThemeColors.PRIMARY,
                on_primary=ft.Colors.WHITE,
            ),
            font_family="Segoe UI",
        )
    
    def create_ui(self):
        """Crea la interfaz de usuario."""
        # Componentes
        self.header = Header()
        self.status_bar = StatusBar()
        self.audio_selector = AudioSourceSelector()
        self.capture_button = CaptureButton(on_click=self.toggle_capture)
        self.transcription_section = TranscriptionSection()
        self.footer = Footer()
        
        # Controles
        controls_container = ft.Container(
            content=ft.Column(
                controls=[
                    self.audio_selector,
                    ft.Container(height=15),
                    self.capture_button,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            alignment=ft.alignment.center,
            margin=ft.margin.only(bottom=20),
        )
        
        # Layout principal
        self.page.add(
            ft.Column(
                controls=[
                    self.header,
                    self.status_bar,
                    controls_container,
                    self.transcription_section,
                    self.footer,
                ],
                expand=True,
            )
        )
    
    def setup_callbacks(self):
        """Configura los callbacks."""
        # WebSocket callbacks
        self.ws_manager.on_status_change(self.on_ws_status_change)
        self.ws_manager.on_message(self.on_ws_message)
        
        # Audio callback
        self.audio_manager.set_callback(self.on_audio_data)
    
    def on_ws_status_change(self, status: ConnectionStatus, message: str):
        """Maneja cambios de estado del WebSocket."""
        status_map = {
            ConnectionStatus.CONNECTED: "connected",
            ConnectionStatus.DISCONNECTED: "disconnected",
            ConnectionStatus.CONNECTING: "reconnecting",
            ConnectionStatus.RECONNECTING: "reconnecting",
            ConnectionStatus.CAPTURING: "capturing",
        }
        
        self.status_bar.update_status(status_map.get(status, "disconnected"), message)
        
        # Habilitar/deshabilitar botón
        if status == ConnectionStatus.CONNECTED:
            self.capture_button.disabled = False
            self.capture_button.update()
        elif status == ConnectionStatus.DISCONNECTED:
            self.capture_button.disabled = True
            self.capture_button.update()
            if self.is_capturing:
                self.stop_capture()
    
    def on_ws_message(self, data: dict):
        """Maneja mensajes del WebSocket."""
        if data.get("type") == "transcript" and data.get("text"):
            self.transcription_section.add_transcript(
                text=data["text"],
                latency_ms=data.get("latency_ms", 0),
                source=data.get("source"),
            )
    
    def on_audio_data(self, audio_bytes: bytes, source_id: int):
        """Maneja datos de audio capturados."""
        if not self.ws_manager.is_open:
            return
        
        # Crear paquete con header de fuente
        header = bytes([source_id])
        packet = header + audio_bytes
        
        # Enviar por WebSocket (async)
        asyncio.create_task(self.ws_manager.send(packet))
    
    async def connect(self):
        """Conecta al servidor WebSocket."""
        await self.ws_manager.connect()
    
    def toggle_capture(self, e):
        """Alterna el estado de captura."""
        if self.is_capturing:
            self.stop_capture()
        else:
            self.start_capture()
    
    def start_capture(self):
        """Inicia la captura de audio."""
        source_value = self.audio_selector.value
        source_map = {
            "microphone": AudioSource.MICROPHONE,
            "system": AudioSource.SYSTEM,
            "both": AudioSource.BOTH,
        }
        source = source_map.get(source_value, AudioSource.MICROPHONE)
        
        # Mensajes de estado
        status_messages = {
            AudioSource.MICROPHONE: "🎤 Capturando audio...",
            AudioSource.SYSTEM: "🖥️ Capturando audio del sistema...",
            AudioSource.BOTH: "🎤🖥️ Capturando micrófono y sistema...",
        }
        
        try:
            # Iniciar captura en un task
            asyncio.create_task(self._start_capture_async(source))
            
            self.is_capturing = True
            self.capture_button.set_capturing(True)
            self.status_bar.update_status("capturing", status_messages[source])
            
        except Exception as e:
            self.show_error(f"Error al iniciar captura: {e}")
    
    async def _start_capture_async(self, source: AudioSource):
        """Inicia la captura de audio de forma asíncrona."""
        try:
            await self.audio_manager.start(source)
        except Exception as e:
            self.page.run_task(lambda: self._handle_capture_error(str(e)))
    
    def _handle_capture_error(self, error_msg: str):
        """Maneja errores de captura."""
        self.show_error(f"Error de captura: {error_msg}")
        self.stop_capture()
    
    def stop_capture(self):
        """Detiene la captura de audio."""
        self.audio_manager.stop()
        self.is_capturing = False
        self.capture_button.set_capturing(False)
        
        if self.ws_manager.is_open:
            self.status_bar.update_status("connected", "✅ Conectado al servidor")
    
    def show_error(self, message: str):
        """Muestra un diálogo de error."""
        dlg = ft.AlertDialog(
            title=ft.Text("Error"),
            content=ft.Text(message),
            actions=[
                ft.TextButton("Cerrar", on_click=lambda e: self.close_dialog(dlg)),
            ],
        )
        
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()
    
    def close_dialog(self, dlg: ft.AlertDialog):
        """Cierra un diálogo."""
        dlg.open = False
        self.page.update()


def main(page: ft.Page):
    """Punto de entrada de la aplicación."""
    TranscriptionApp(page)


if __name__ == "__main__":
    ft.app(target=main)
