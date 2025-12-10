"""
Aplicación Flet - Cliente de transcripción en tiempo real.

Esta versión usa PulseAudio para captura de audio nativa en WSL
y websockets para comunicación con el servidor.
"""
import flet as ft
import asyncio
import threading
import struct
import json
import subprocess
from typing import Optional
from datetime import datetime

# Intentar importar numpy
try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False

# Intentar importar pulsectl para PulseAudio
try:
    import pulsectl
    PULSE_AVAILABLE = True
except ImportError:
    PULSE_AVAILABLE = False
    print("⚠️ pulsectl no disponible. Instale: pip install pulsectl")

try:
    import websockets
    from websockets.exceptions import ConnectionClosed
    WEBSOCKETS_AVAILABLE = True
except ImportError:
    WEBSOCKETS_AVAILABLE = False
    print("⚠️ websockets no disponible. Instale: pip install websockets")


# Colores del CSS original
class Colors:
    PRIMARY = "#007bff"
    SUCCESS = "#28a745"
    DANGER = "#dc3545"
    WARNING = "#ffc107"
    DARK = "#343a40"
    LIGHT_BG = "#f8f9fa"
    BORDER = "#dee2e6"
    WHITE = "#ffffff"
    
    # Estados
    CONNECTED_BG = "#d4edda"
    CONNECTED_BORDER = "#28a745"
    CAPTURING_BG = "#cce5ff"
    CAPTURING_BORDER = "#007bff"
    DISCONNECTED_BG = "#f8d7da"
    DISCONNECTED_BORDER = "#dc3545"
    RECONNECTING_BG = "#fff3cd"
    RECONNECTING_BORDER = "#ffc107"


class AudioCapture:
    """Captura de audio usando parec (PulseAudio) para WSL.
    
    Soporta 3 modos:
    - microphone: Captura solo del micrófono (RDPSource)
    - system: Captura solo del audio del sistema (RDPSink.monitor)
    - both: Captura de ambas fuentes simultáneamente, mezclándolas
    """
    
    def __init__(self, sample_rate: int = 16000, channels: int = 1, chunk_size: int = 1024):
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_size = chunk_size
        self.processes = []  # Lista de procesos parec
        self.is_capturing = False
        self.audio_callback = None
        self._threads = []
        self.source_type = None
        self._audio_buffers = {}  # Buffers por fuente para mezcla
        self._buffer_lock = threading.Lock()
        
    def get_sources(self) -> dict:
        """Obtiene las fuentes de audio disponibles de PulseAudio."""
        sources = {
            'microphone': None,
            'system': None
        }
        
        if PULSE_AVAILABLE:
            try:
                with pulsectl.Pulse('list-sources') as pulse:
                    for source in pulse.source_list():
                        if 'monitor' in source.name.lower():
                            sources['system'] = source.name
                        else:
                            sources['microphone'] = source.name
            except Exception as e:
                print(f"Error listando fuentes PulseAudio: {e}")
        
        # Valores por defecto para WSL/RDP
        if not sources['microphone']:
            sources['microphone'] = 'RDPSource'
        if not sources['system']:
            sources['system'] = 'RDPSink.monitor'
            
        return sources
    
    def _create_parec_process(self, device: str) -> subprocess.Popen:
        """Crea un proceso parec para capturar de un dispositivo específico."""
        cmd = [
            'parec',
            '--rate', str(self.sample_rate),
            '--channels', str(self.channels),
            '--format', 's16le',
            '--device', device,
            '--latency-msec', '30'
        ]
        
        print(f"[AudioCapture] Ejecutando: {' '.join(cmd)}")
        
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=self.chunk_size * 2
        )
        
        # Verificar que el proceso inició correctamente
        import time
        time.sleep(0.1)
        if process.poll() is not None:
            stderr = process.stderr.read().decode()
            print(f"[AudioCapture] ERROR: parec terminó inmediatamente: {stderr}")
            return None
            
        print(f"[AudioCapture] Proceso parec iniciado con PID: {process.pid}")
        return process
    
    def _capture_single_source(self, device: str, source_id: int):
        """Thread para capturar de una sola fuente."""
        print(f"[AudioCapture] Iniciando captura de {device} (source_id={source_id})")
        try:
            process = self._create_parec_process(device)
            if not process:
                print(f"[AudioCapture] No se pudo crear proceso para {device}")
                return
                
            self.processes.append(process)
            
            bytes_per_read = self.chunk_size * 2  # 16-bit = 2 bytes
            total_bytes = 0
            
            while self.is_capturing and process.poll() is None:
                audio_data = process.stdout.read(bytes_per_read)
                if audio_data and self.audio_callback:
                    total_bytes += len(audio_data)
                    if total_bytes % 32000 == 0:  # Log cada ~1 segundo
                        print(f"[AudioCapture] {device}: {total_bytes} bytes capturados")
                    self.audio_callback(audio_data, source_id)
                elif not audio_data:
                    print(f"[AudioCapture] {device}: No más datos, terminando")
                    break
            
            print(f"[AudioCapture] {device}: Captura terminada, total {total_bytes} bytes")
                    
        except Exception as e:
            print(f"[AudioCapture] Error en captura de {device}: {e}")
            import traceback
            traceback.print_exc()
    
    def _capture_mixed_sources(self, mic_device: str, sys_device: str):
        """Thread para capturar y mezclar dos fuentes de audio."""
        try:
            # Crear procesos para ambas fuentes
            mic_process = self._create_parec_process(mic_device)
            sys_process = self._create_parec_process(sys_device)
            self.processes.extend([mic_process, sys_process])
            
            bytes_per_read = self.chunk_size * 2
            
            # Threads para leer de cada fuente
            mic_buffer = []
            sys_buffer = []
            buffer_lock = threading.Lock()
            
            def read_mic():
                while self.is_capturing and mic_process.poll() is None:
                    data = mic_process.stdout.read(bytes_per_read)
                    if data:
                        with buffer_lock:
                            mic_buffer.append(data)
            
            def read_sys():
                while self.is_capturing and sys_process.poll() is None:
                    data = sys_process.stdout.read(bytes_per_read)
                    if data:
                        with buffer_lock:
                            sys_buffer.append(data)
            
            mic_thread = threading.Thread(target=read_mic, daemon=True)
            sys_thread = threading.Thread(target=read_sys, daemon=True)
            mic_thread.start()
            sys_thread.start()
            
            # Mezclar y enviar audio
            while self.is_capturing:
                mixed_data = None
                
                with buffer_lock:
                    if mic_buffer and sys_buffer:
                        # Mezclar ambos buffers
                        mic_data = mic_buffer.pop(0)
                        sys_data = sys_buffer.pop(0)
                        
                        # Convertir a numpy arrays y mezclar
                        if NUMPY_AVAILABLE:
                            mic_arr = np.frombuffer(mic_data, dtype=np.int16).astype(np.float32)
                            sys_arr = np.frombuffer(sys_data, dtype=np.int16).astype(np.float32)
                            
                            # Mezclar con pesos (50% cada uno, evitar clipping)
                            mixed = (mic_arr * 0.5 + sys_arr * 0.5).clip(-32768, 32767).astype(np.int16)
                            mixed_data = mixed.tobytes()
                        else:
                            # Sin numpy, alternar entre fuentes
                            mixed_data = mic_data
                    elif mic_buffer:
                        # Solo micrófono disponible
                        mixed_data = mic_buffer.pop(0)
                    elif sys_buffer:
                        # Solo sistema disponible
                        mixed_data = sys_buffer.pop(0)
                
                if mixed_data and self.audio_callback:
                    self.audio_callback(mixed_data, 0x00)  # 0x00 = mixto
                else:
                    threading.Event().wait(0.01)  # Pequeña espera
                    
        except Exception as e:
            print(f"Error en captura mixta: {e}")
        
    def start(self, callback, source_type: str = "microphone"):
        """Inicia la captura de audio.
        
        Args:
            callback: Función que recibe (audio_bytes, source_id)
            source_type: 'microphone', 'system', o 'both'
        """
        if self.is_capturing:
            self.stop()
        
        self.audio_callback = callback
        self.is_capturing = True
        self.source_type = source_type
        
        sources = self.get_sources()
        print(f"Fuentes detectadas: {sources}")
        print(f"Iniciando captura en modo: {source_type}")
        
        if source_type == "microphone":
            # Solo micrófono
            thread = threading.Thread(
                target=self._capture_single_source,
                args=(sources['microphone'], 0x01),
                daemon=True
            )
            self._threads.append(thread)
            thread.start()
            
        elif source_type == "system":
            # Solo audio del sistema
            thread = threading.Thread(
                target=self._capture_single_source,
                args=(sources['system'], 0x02),
                daemon=True
            )
            self._threads.append(thread)
            thread.start()
            
        elif source_type == "both":
            # Ambas fuentes mezcladas
            thread = threading.Thread(
                target=self._capture_mixed_sources,
                args=(sources['microphone'], sources['system']),
                daemon=True
            )
            self._threads.append(thread)
            thread.start()
        
    def stop(self):
        """Detiene la captura de audio."""
        self.is_capturing = False
        
        # Terminar todos los procesos
        for process in self.processes:
            try:
                process.terminate()
                process.wait(timeout=1)
            except:
                try:
                    process.kill()
                except:
                    pass
        
        self.processes.clear()
        self._threads.clear()


class WebSocketClient:
    """Cliente WebSocket para comunicación con el servidor."""
    
    def __init__(self, url: str = "ws://localhost:8000/ws/audio"):
        self.url = url
        self.websocket = None
        self.is_connected = False
        self.on_message = None
        self.on_connect = None
        self.on_disconnect = None
        self._receive_task = None
        self._loop = None
        
    async def connect(self):
        """Conecta al servidor WebSocket."""
        if not WEBSOCKETS_AVAILABLE:
            raise RuntimeError("websockets no está disponible")
        
        try:
            self.websocket = await websockets.connect(self.url)
            self.is_connected = True
            if self.on_connect:
                self.on_connect()
            
            # Iniciar recepción de mensajes
            self._receive_task = asyncio.create_task(self._receive_loop())
            
        except Exception as e:
            self.is_connected = False
            if self.on_disconnect:
                self.on_disconnect(str(e))
            raise
    
    async def _receive_loop(self):
        """Loop de recepción de mensajes."""
        try:
            async for message in self.websocket:
                if self.on_message:
                    try:
                        data = json.loads(message)
                        self.on_message(data)
                    except json.JSONDecodeError:
                        pass
        except ConnectionClosed:
            self.is_connected = False
            if self.on_disconnect:
                self.on_disconnect("Conexión cerrada")
        except Exception as e:
            self.is_connected = False
            if self.on_disconnect:
                self.on_disconnect(str(e))
    
    async def send_audio(self, audio_data: bytes, source_id: int = 0x01):
        """Envía datos de audio al servidor."""
        if self.websocket and self.is_connected:
            try:
                # Formato: [source_id (1 byte)][audio_data (N bytes)]
                message = struct.pack('B', source_id) + audio_data
                await self.websocket.send(message)
            except Exception as e:
                print(f"Error enviando audio: {e}")
    
    async def disconnect(self):
        """Desconecta del servidor."""
        if self._receive_task:
            self._receive_task.cancel()
        if self.websocket:
            await self.websocket.close()
        self.is_connected = False


class TranscriptionApp:
    """Aplicación principal de transcripción en tiempo real."""
    
    def __init__(self, page: ft.Page):
        self.page = page
        self.is_capturing = False
        self._page_ready = False
        
        # Componentes de audio y WebSocket
        self.audio_capture = AudioCapture() if PULSE_AVAILABLE else None
        self.ws_client = WebSocketClient()
        self._loop = None
        self._ws_thread = None
        
        # Configurar callbacks
        if self.ws_client:
            self.ws_client.on_message = self.on_ws_message
            self.ws_client.on_connect = self.on_ws_connect
            self.ws_client.on_disconnect = self.on_ws_disconnect
        
        # Configurar la página
        self.setup_page()
        
        # Crear componentes UI
        self.create_ui()
        
        # Iniciar conexión WebSocket
        self.start_websocket()
    
    def setup_page(self):
        """Configura la página principal con estilos del CSS original."""
        self.page.title = "Transcripción en Tiempo Real"
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.page.bgcolor = Colors.WHITE
        self.page.padding = 32  # 2rem del CSS
        
        # Configurar ventana
        self.page.window.width = 1000
        self.page.window.height = 750
        self.page.window.min_width = 600
        self.page.window.min_height = 500
        
        # Tema con colores del CSS
        self.page.theme = ft.Theme(
            color_scheme=ft.ColorScheme(
                primary=Colors.PRIMARY,
                on_primary=Colors.WHITE,
                error=Colors.DANGER,
            ),
            font_family="Segoe UI, -apple-system, BlinkMacSystemFont, Roboto, sans-serif",
        )
    
    def start_websocket(self):
        """Inicia la conexión WebSocket en un thread separado."""
        def ws_thread():
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            try:
                self._loop.run_until_complete(self.ws_client.connect())
                self._loop.run_forever()
            except Exception as e:
                print(f"Error en WebSocket: {e}")
                self.page.run_thread(lambda: self.update_status("disconnected", f"❌ Error: {e}"))
        
        self._ws_thread = threading.Thread(target=ws_thread, daemon=True)
        self._ws_thread.start()
    
    def on_ws_message(self, data: dict):
        """Callback cuando llega un mensaje del servidor."""
        # Ignorar mensajes de status
        if data.get("status"):
            print(f"Status: {data.get('status')}")
            return
        
        if data.get("type") == "transcript":
            text = data.get("text", "").strip()
            latency = data.get("latency_ms", 0)
            source = data.get("source", "micrófono")
            
            # Solo procesar si hay texto real
            if not text:
                return
            
            print(f"Transcripción: [{source}] '{text}' ({latency}ms)")
            
            # Actualizar UI en el thread principal usando closure seguro
            def update_ui(t=text, l=latency, s=source):
                try:
                    self.add_transcript(t, l, s)
                except Exception as e:
                    print(f"Error actualizando UI: {e}")
            
            self.page.run_thread(update_ui)
    
    def on_ws_connect(self):
        """Callback cuando se conecta al servidor."""
        self.page.run_thread(lambda: self.update_status("connected", "✅ Conectado al servidor"))
    
    def on_ws_disconnect(self, reason: str):
        """Callback cuando se desconecta del servidor."""
        self.page.run_thread(lambda: self.update_status("disconnected", f"❌ Desconectado: {reason}"))
    
    def create_ui(self):
        """Crea la interfaz replicando exactamente el HTML original."""
        
        # ===== HEADER =====
        self.header = ft.Container(
            content=ft.Text(
                "Transcripción en Tiempo Real",
                size=32,  # 2rem
                weight=ft.FontWeight.W_600,
                color=Colors.DARK,
                text_align=ft.TextAlign.CENTER,
            ),
            alignment=ft.alignment.center,
            margin=ft.margin.only(bottom=32),  # 2rem
        )
        
        # ===== STATUS BAR =====
        self.status_text = ft.Text(
            "Conectando al servidor...",
            size=14,
            weight=ft.FontWeight.W_600,
            text_align=ft.TextAlign.CENTER,
            color=Colors.DARK,
        )
        
        self.status_bar = ft.Container(
            content=self.status_text,
            bgcolor=Colors.RECONNECTING_BG,
            padding=16,
            border_radius=8,
            border=ft.border.all(1, Colors.RECONNECTING_BORDER),
            alignment=ft.alignment.center,
            margin=ft.margin.only(bottom=24),
            width=float("inf"),
        )
        
        # ===== CONTROLES =====
        # Selector de fuente de audio
        self.audio_source_label = ft.Text(
            "Fuente de Audio:",
            size=14,
            weight=ft.FontWeight.W_500,
            color=Colors.DARK,
        )
        
        self.audio_source_dropdown = ft.Dropdown(
            value="microphone",
            width=250,
            options=[
                ft.dropdown.Option("microphone", "Micrófono"),
                ft.dropdown.Option("system", "Audio del Sistema"),
                ft.dropdown.Option("both", "Ambos (Micrófono + Sistema)"),
            ],
            border_radius=8,
            border_color=Colors.BORDER,
            focused_border_color=Colors.PRIMARY,
            bgcolor=Colors.WHITE,
            text_size=14,
        )
        
        self.audio_source_row = ft.Row(
            controls=[
                self.audio_source_label,
                self.audio_source_dropdown,
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=8,
        )
        
        # Nota informativa sobre audio del sistema
        self.audio_info = ft.Container(
            content=ft.Text(
                "ℹ️ Audio del Sistema: Solo captura apps que reproducen audio en WSL/Linux",
                size=11,
                color="#6c757d",
                italic=True,
                text_align=ft.TextAlign.CENTER,
            ),
            margin=ft.margin.only(top=8),
            visible=False,
        )
        
        # Evento para mostrar/ocultar info
        def on_source_change(e):
            self.audio_info.visible = e.control.value in ["system", "both"]
            self.audio_info.update()
        
        self.audio_source_dropdown.on_change = on_source_change
        
        # Botón de captura
        self.toggle_button = ft.ElevatedButton(
            text="Iniciar Captura",
            on_click=self.toggle_capture,
            style=ft.ButtonStyle(
                bgcolor={
                    ft.ControlState.DEFAULT: Colors.PRIMARY,
                    ft.ControlState.HOVERED: "#0056b3",
                },
                color=Colors.WHITE,
                padding=ft.padding.symmetric(horizontal=32, vertical=12),
                shape=ft.RoundedRectangleBorder(radius=8),
                elevation=2,
            ),
            height=48,
        )
        
        # Botón de limpiar
        self.clear_button = ft.OutlinedButton(
            text="Limpiar",
            on_click=lambda e: self.clear_transcripts(),
            style=ft.ButtonStyle(
                color=Colors.DARK,
                padding=ft.padding.symmetric(horizontal=24, vertical=12),
                shape=ft.RoundedRectangleBorder(radius=8),
                side=ft.BorderSide(1, Colors.BORDER),
            ),
            height=48,
        )
        
        # Botón de prueba de audio del sistema
        self.test_audio_button = ft.TextButton(
            text="🔊 Probar Audio",
            on_click=self.play_test_audio,
            style=ft.ButtonStyle(
                color=Colors.PRIMARY,
            ),
        )
        
        self.buttons_row = ft.Row(
            controls=[self.toggle_button, self.clear_button, self.test_audio_button],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=16,
        )
        
        # Contenedor de controles
        self.controls_container = ft.Container(
            content=ft.Column(
                controls=[
                    self.audio_source_row,
                    self.audio_info,
                    ft.Container(height=16),
                    self.buttons_row,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bgcolor=Colors.WHITE,
            padding=24,
            border_radius=12,
            border=ft.border.all(1, Colors.BORDER),
            margin=ft.margin.only(bottom=24),
        )
        
        # ===== TRANSCRIPTION LOG =====
        self.empty_placeholder = ft.Text(
            "Las transcripciones aparecerán aquí...",
            size=14,
            color="#868e96",
            italic=True,
            text_align=ft.TextAlign.CENTER,
        )
        
        self.transcription_list = ft.ListView(
            controls=[
                ft.Container(
                    content=self.empty_placeholder,
                    padding=20,
                )
            ],
            spacing=8,
            height=350,
            auto_scroll=True,
        )
        
        self.transcription_container = ft.Container(
            content=self.transcription_list,
            bgcolor=Colors.WHITE,
            padding=16,
            border_radius=12,
            border=ft.border.all(1, Colors.BORDER),
        )
        
        # ===== FOOTER =====
        self.footer = ft.Container(
            content=ft.Text(
                "Audio: 16kHz mono PCM • WebSocket • Whisper Faster",
                size=12,
                color="#868e96",
                text_align=ft.TextAlign.CENTER,
            ),
            alignment=ft.alignment.center,
            margin=ft.margin.only(top=24),
        )
        
        # Info de disponibilidad de audio
        audio_status = "✅ Audio PulseAudio disponible" if PULSE_AVAILABLE else "❌ pulsectl no instalado"
        ws_status = "✅ WebSocket disponible" if WEBSOCKETS_AVAILABLE else "❌ websockets no instalado"
        
        self.tech_info = ft.Container(
            content=ft.Text(
                f"{audio_status} | {ws_status}",
                size=11,
                color=Colors.SUCCESS if PULSE_AVAILABLE and WEBSOCKETS_AVAILABLE else Colors.DANGER,
                text_align=ft.TextAlign.CENTER,
            ),
            alignment=ft.alignment.center,
            margin=ft.margin.only(top=8),
        )
        
        # ===== LAYOUT PRINCIPAL =====
        main_content = ft.Container(
            content=ft.Column(
                controls=[
                    self.header,
                    self.status_bar,
                    self.controls_container,
                    self.transcription_container,
                    self.footer,
                    self.tech_info,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=0,
            ),
            width=800,
            expand=True,
        )
        
        # Centrar contenido
        self.page.add(
            ft.Row(
                controls=[main_content],
                alignment=ft.MainAxisAlignment.CENTER,
                expand=True,
            )
        )
        
        # Marcar que la página está lista para actualizaciones
        self._page_ready = True
    
    def update_status(self, status: str, message: str):
        """Actualiza la barra de estado con los estilos del CSS."""
        status_styles = {
            "connected": {
                "bgcolor": Colors.CONNECTED_BG,
                "color": Colors.SUCCESS,
                "border": Colors.CONNECTED_BORDER,
            },
            "capturing": {
                "bgcolor": Colors.CAPTURING_BG,
                "color": Colors.PRIMARY,
                "border": Colors.CAPTURING_BORDER,
            },
            "disconnected": {
                "bgcolor": Colors.DISCONNECTED_BG,
                "color": Colors.DANGER,
                "border": Colors.DISCONNECTED_BORDER,
            },
            "reconnecting": {
                "bgcolor": Colors.RECONNECTING_BG,
                "color": Colors.WARNING,
                "border": Colors.RECONNECTING_BORDER,
            },
        }
        
        style = status_styles.get(status, {
            "bgcolor": Colors.LIGHT_BG,
            "color": Colors.DARK,
            "border": Colors.BORDER,
        })
        
        self.status_bar.bgcolor = style["bgcolor"]
        self.status_bar.border = ft.border.all(1, style["border"])
        self.status_text.color = style["color"]
        self.status_text.value = message
        
        # Solo actualizar si ya está agregado a la página
        if hasattr(self, '_page_ready') and self._page_ready:
            self.status_bar.update()
    
    def update_button(self, is_capturing: bool):
        """Actualiza el estado del botón."""
        if is_capturing:
            self.toggle_button.text = "Detener Captura"
            self.toggle_button.style = ft.ButtonStyle(
                bgcolor={
                    ft.ControlState.DEFAULT: Colors.DANGER,
                    ft.ControlState.HOVERED: "#c82333",
                },
                color=Colors.WHITE,
                padding=ft.padding.symmetric(horizontal=32, vertical=12),
                shape=ft.RoundedRectangleBorder(radius=8),
                elevation=2,
            )
        else:
            self.toggle_button.text = "Iniciar Captura"
            self.toggle_button.style = ft.ButtonStyle(
                bgcolor={
                    ft.ControlState.DEFAULT: Colors.PRIMARY,
                    ft.ControlState.HOVERED: "#0056b3",
                },
                color=Colors.WHITE,
                padding=ft.padding.symmetric(horizontal=32, vertical=12),
                shape=ft.RoundedRectangleBorder(radius=8),
                elevation=2,
            )
        
        # Solo actualizar si ya está agregado a la página
        if hasattr(self, '_page_ready') and self._page_ready:
            self.toggle_button.update()
    
    def toggle_capture(self, e):
        """Alterna el estado de captura."""
        if self.is_capturing:
            self.stop_capture()
        else:
            self.start_capture()
    
    def start_capture(self):
        """Inicia la captura de audio."""
        if not PULSE_AVAILABLE:
            self.show_error("pulsectl no está instalado. Ejecute: pip install pulsectl")
            return
        
        if not self.audio_capture:
            self.show_error("El capturador de audio no está inicializado")
            return
        
        if not self.ws_client.is_connected:
            self.show_error("No hay conexión con el servidor WebSocket")
            return
        
        audio_source = self.audio_source_dropdown.value
        print(f"[TranscriptionApp] Fuente de audio seleccionada: '{audio_source}'")
        
        audio_packets_received = [0]  # Lista para poder modificar en el closure
        
        def on_audio_data(audio_bytes, source_id):
            """Callback cuando hay datos de audio.
            
            Args:
                audio_bytes: Datos de audio en formato s16le
                source_id: ID de la fuente (0x00=mixto, 0x01=mic, 0x02=sistema)
            """
            audio_packets_received[0] += 1
            if audio_packets_received[0] <= 5:
                print(f"[Callback] Paquete #{audio_packets_received[0]}: {len(audio_bytes)} bytes, source_id={hex(source_id)}, loop={self._loop is not None}, connected={self.ws_client.is_connected}")
            
            if self._loop and self.ws_client.is_connected:
                asyncio.run_coroutine_threadsafe(
                    self.ws_client.send_audio(audio_bytes, source_id),
                    self._loop
                )
            elif audio_packets_received[0] <= 5:
                print(f"[Callback] No enviando: loop={self._loop}, connected={self.ws_client.is_connected}")
        
        try:
            self.audio_capture.start(on_audio_data, audio_source)
            self.is_capturing = True
            self.update_button(True)
            
            # Mensajes según la fuente
            status_messages = {
                "microphone": "🎤 Capturando micrófono...",
                "system": "🖥️ Capturando audio del sistema...",
                "both": "🎤🖥️ Capturando micrófono y sistema...",
            }
            
            self.update_status("capturing", status_messages.get(audio_source, "🎤 Capturando..."))
            
        except Exception as e:
            self.show_error(f"Error al iniciar captura: {e}")
    
    def stop_capture(self):
        """Detiene la captura de audio."""
        if self.audio_capture:
            self.audio_capture.stop()
        
        self.is_capturing = False
        self.update_button(False)
        
        if self.ws_client.is_connected:
            self.update_status("connected", "✅ Conectado al servidor")
        else:
            self.update_status("disconnected", "❌ Desconectado")
    
    def play_test_audio(self, e):
        """Reproduce un audio de prueba para verificar captura del sistema."""
        def play():
            try:
                # Usar espeak para decir un texto de prueba
                subprocess.run(
                    ['espeak', '-v', 'es', 'Probando audio del sistema, uno dos tres'],
                    capture_output=True,
                    timeout=10
                )
            except FileNotFoundError:
                # Si no hay espeak, usar paplay con ruido
                try:
                    subprocess.run(
                        ['paplay', '--raw', '--rate=16000', '--channels=1', '--format=s16le'],
                        input=b'\x00\x10' * 8000,  # Tono simple
                        capture_output=True,
                        timeout=5
                    )
                except:
                    print("No se pudo reproducir audio de prueba")
            except Exception as ex:
                print(f"Error reproduciendo audio: {ex}")
        
        # Ejecutar en thread separado
        threading.Thread(target=play, daemon=True).start()
        
        # Mostrar notificación
        self.page.snack_bar = ft.SnackBar(
            content=ft.Text("🔊 Reproduciendo audio de prueba..."),
            bgcolor=Colors.PRIMARY,
        )
        self.page.snack_bar.open = True
        self.page.update()
    
    def add_transcript(self, text: str, latency_ms: int, source: Optional[str] = None):
        """Añade una transcripción al log con el estilo del CSS original."""
        # Eliminar placeholder si existe
        if len(self.transcription_list.controls) == 1:
            first = self.transcription_list.controls[0]
            if hasattr(first, 'content') and first.content == self.empty_placeholder:
                self.transcription_list.controls.clear()
        
        # Colores para badges de fuente
        source_styles = {
            "micrófono": {"bgcolor": "#d4edda", "color": "#155724"},
            "sistema": {"bgcolor": "#cce5ff", "color": "#004085"},
            "mixto": {"bgcolor": "#fff3cd", "color": "#856404"},
        }
        
        row_controls = []
        
        # Badge de fuente
        if source:
            style = source_styles.get(source.lower(), {"bgcolor": "#e9ecef", "color": "#495057"})
            row_controls.append(
                ft.Container(
                    content=ft.Text(
                        f"[{source.capitalize()}]",
                        size=13,
                        weight=ft.FontWeight.W_600,
                        color=style["color"],
                    ),
                    bgcolor=style["bgcolor"],
                    padding=ft.padding.symmetric(horizontal=5, vertical=2),
                    border_radius=3,
                )
            )
        
        # Latencia
        row_controls.append(
            ft.Text(
                f"[{latency_ms} ms]",
                size=14,
                weight=ft.FontWeight.W_600,
                color=Colors.PRIMARY,
            )
        )
        
        # Texto
        row_controls.append(
            ft.Text(
                text,
                size=15,
                color=Colors.DARK,
                expand=True,
            )
        )
        
        # Timestamp
        timestamp = datetime.now().strftime("%H:%M:%S")
        row_controls.append(
            ft.Text(
                timestamp,
                size=12,
                color="#868e96",
            )
        )
        
        # Crear item (sin animación para evitar problemas de compatibilidad)
        transcript_item = ft.Container(
            content=ft.Row(
                controls=row_controls,
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bgcolor=Colors.LIGHT_BG,
            padding=ft.padding.symmetric(horizontal=12, vertical=10),
            border_radius=6,
            border=ft.border.all(1, Colors.BORDER),
        )
        
        self.transcription_list.controls.append(transcript_item)
        
        if self._page_ready:
            self.transcription_list.update()
    
    def clear_transcripts(self):
        """Limpia las transcripciones."""
        self.transcription_list.controls.clear()
        self.transcription_list.controls.append(
            ft.Container(
                content=self.empty_placeholder,
                padding=20,
            )
        )
        if self._page_ready:
            self.transcription_list.update()
    
    def show_error(self, message: str):
        """Muestra un mensaje de error."""
        dlg = ft.AlertDialog(
            title=ft.Text("Error", color=Colors.DANGER),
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
    """Punto de entrada de la aplicación Flet."""
    TranscriptionApp(page)


if __name__ == "__main__":
    ft.app(target=main)
