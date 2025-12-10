"""
Componentes de UI reutilizables para la aplicación Flet.

Contiene widgets personalizados que replican el diseño del CSS original.
"""
import flet as ft
from typing import Optional
from dataclasses import dataclass


@dataclass
class ThemeColors:
    """Colores del tema basados en el CSS original."""
    PRIMARY = "#007bff"
    SUCCESS = "#28a745"
    DANGER = "#dc3545"
    WARNING = "#ffc107"
    DARK = "#343a40"
    LIGHT_BG = "#f8f9fa"
    BORDER = "#dee2e6"


class StatusBar(ft.Container):
    """
    Barra de estado con estilos dinámicos.
    
    Replica el .status-bar del CSS original.
    """
    
    def __init__(self, initial_message: str = "Conectando al servidor..."):
        self._text = ft.Text(
            initial_message,
            size=14,
            weight=ft.FontWeight.W_600,
            text_align=ft.TextAlign.CENTER,
        )
        
        super().__init__(
            content=self._text,
            bgcolor=ft.Colors.GREY_200,
            padding=15,
            border_radius=8,
            alignment=ft.alignment.center,
            margin=ft.margin.only(bottom=20),
            animate=ft.animation.Animation(300, "easeOut"),
        )
    
    def update_status(self, status: str, message: str):
        """Actualiza el estado de la barra."""
        status_styles = {
            "connected": {
                "bgcolor": "#d4edda",
                "color": ThemeColors.SUCCESS,
                "border_color": ThemeColors.SUCCESS,
            },
            "capturing": {
                "bgcolor": "#cce5ff",
                "color": ThemeColors.PRIMARY,
                "border_color": ThemeColors.PRIMARY,
            },
            "disconnected": {
                "bgcolor": "#f8d7da",
                "color": ThemeColors.DANGER,
                "border_color": ThemeColors.DANGER,
            },
            "reconnecting": {
                "bgcolor": "#fff3cd",
                "color": ThemeColors.WARNING,
                "border_color": ThemeColors.WARNING,
            },
        }
        
        style = status_styles.get(status, {
            "bgcolor": ThemeColors.LIGHT_BG,
            "color": ThemeColors.DARK,
            "border_color": ThemeColors.BORDER,
        })
        
        self.bgcolor = style["bgcolor"]
        self._text.color = style["color"]
        self._text.value = message
        self.border = ft.border.all(1, style["border_color"])
        self.update()


class CaptureButton(ft.ElevatedButton):
    """
    Botón de captura con estados alternantes.
    
    Replica el .btn del CSS original.
    """
    
    def __init__(self, on_click=None):
        super().__init__(
            text="Iniciar Captura",
            icon=ft.Icons.MIC,
            on_click=on_click,
            style=ft.ButtonStyle(
                bgcolor=ThemeColors.PRIMARY,
                color=ft.Colors.WHITE,
                padding=ft.padding.symmetric(horizontal=30, vertical=15),
                shape=ft.RoundedRectangleBorder(radius=8),
                elevation=2,
                animation_duration=300,
            ),
            disabled=True,
        )
        self._is_capturing = False
    
    @property
    def is_capturing(self) -> bool:
        return self._is_capturing
    
    def set_capturing(self, capturing: bool):
        """Actualiza el estado del botón."""
        self._is_capturing = capturing
        
        if capturing:
            self.text = "Detener Captura"
            self.icon = ft.Icons.STOP
            self.style = ft.ButtonStyle(
                bgcolor=ThemeColors.DANGER,
                color=ft.Colors.WHITE,
                padding=ft.padding.symmetric(horizontal=30, vertical=15),
                shape=ft.RoundedRectangleBorder(radius=8),
                elevation=2,
            )
        else:
            self.text = "Iniciar Captura"
            self.icon = ft.Icons.MIC
            self.style = ft.ButtonStyle(
                bgcolor=ThemeColors.PRIMARY,
                color=ft.Colors.WHITE,
                padding=ft.padding.symmetric(horizontal=30, vertical=15),
                shape=ft.RoundedRectangleBorder(radius=8),
                elevation=2,
            )
        
        self.update()


class AudioSourceSelector(ft.Dropdown):
    """
    Selector de fuente de audio.
    
    Replica el .source-select del CSS original.
    """
    
    def __init__(self, on_change=None):
        super().__init__(
            label="Fuente de Audio",
            value="microphone",
            width=300,
            options=[
                ft.dropdown.Option("microphone", "Micrófono"),
                ft.dropdown.Option("system", "Audio del Sistema"),
                ft.dropdown.Option("both", "Ambos (Micrófono + Sistema)"),
            ],
            border_radius=8,
            border_color=ThemeColors.BORDER,
            focused_border_color=ThemeColors.PRIMARY,
            on_change=on_change,
        )


class TranscriptEntry(ft.Container):
    """
    Entrada de transcripción individual.
    
    Replica el .transcript-entry del CSS original.
    """
    
    def __init__(
        self,
        text: str,
        latency_ms: int,
        source: Optional[str] = None
    ):
        source_styles = {
            "micrófono": {"bgcolor": "#d4edda", "color": "#155724"},
            "sistema": {"bgcolor": "#cce5ff", "color": "#004085"},
            "mixto": {"bgcolor": "#fff3cd", "color": "#856404"},
        }
        
        controls = []
        
        # Badge de fuente
        if source:
            style = source_styles.get(source.lower(), {"bgcolor": "#e9ecef", "color": "#495057"})
            controls.append(
                ft.Container(
                    content=ft.Text(
                        f"[{source.capitalize()}]",
                        size=12,
                        weight=ft.FontWeight.W_600,
                        color=style["color"],
                    ),
                    bgcolor=style["bgcolor"],
                    padding=ft.padding.symmetric(horizontal=6, vertical=2),
                    border_radius=3,
                )
            )
        
        # Latencia
        controls.append(
            ft.Text(
                f"[{latency_ms} ms]",
                size=13,
                weight=ft.FontWeight.W_600,
                color=ThemeColors.PRIMARY,
            )
        )
        
        # Texto
        controls.append(
            ft.Text(
                text,
                size=14,
                color=ThemeColors.DARK,
                expand=True,
            )
        )
        
        super().__init__(
            content=ft.Row(
                controls=controls,
                spacing=10,
            ),
            bgcolor=ThemeColors.LIGHT_BG,
            padding=10,
            border_radius=4,
            border=ft.border.only(left=ft.BorderSide(3, ThemeColors.PRIMARY)),
            margin=ft.margin.only(bottom=8),
        )


class TranscriptionLog(ft.Container):
    """
    Log de transcripciones con scroll automático.
    
    Replica el .transcription-log del CSS original.
    """
    
    def __init__(self):
        self._list_view = ft.ListView(
            expand=True,
            spacing=0,
            padding=10,
            auto_scroll=True,
        )
        
        self._placeholder = ft.Text(
            "Las transcripciones aparecerán aquí...",
            color="#6c757d",
            italic=True,
            size=14,
        )
        
        self._list_view.controls.append(
            ft.Container(
                content=self._placeholder,
                padding=20,
                alignment=ft.alignment.center,
            )
        )
        
        super().__init__(
            content=self._list_view,
            bgcolor=ft.Colors.WHITE,
            border=ft.border.all(1, ThemeColors.BORDER),
            border_radius=8,
            padding=0,
            expand=True,
        )
        
        self._has_entries = False
    
    def add_entry(self, text: str, latency_ms: int, source: Optional[str] = None):
        """Añade una nueva transcripción."""
        if not self._has_entries:
            self._list_view.controls.clear()
            self._has_entries = True
        
        entry = TranscriptEntry(text, latency_ms, source)
        self._list_view.controls.append(entry)
        self._list_view.update()
    
    def clear(self):
        """Limpia todas las transcripciones."""
        self._list_view.controls.clear()
        self._list_view.controls.append(
            ft.Container(
                content=self._placeholder,
                padding=20,
                alignment=ft.alignment.center,
            )
        )
        self._has_entries = False
        self._list_view.update()


class TranscriptionSection(ft.Container):
    """
    Sección completa de transcripciones.
    
    Replica el .transcription-section del CSS original.
    """
    
    def __init__(self):
        self.log = TranscriptionLog()
        
        # Botón para limpiar
        clear_button = ft.IconButton(
            icon=ft.Icons.DELETE_OUTLINE,
            tooltip="Limpiar transcripciones",
            on_click=lambda e: self.log.clear(),
        )
        
        super().__init__(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text(
                                "Transcripciones",
                                size=18,
                                weight=ft.FontWeight.W_600,
                                color=ThemeColors.DARK,
                            ),
                            ft.Container(expand=True),
                            clear_button,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Container(height=10),
                    self.log,
                ],
                expand=True,
            ),
            bgcolor=ThemeColors.LIGHT_BG,
            border_radius=8,
            padding=15,
            expand=True,
        )
    
    def add_transcript(self, text: str, latency_ms: int, source: Optional[str] = None):
        """Añade una transcripción al log."""
        self.log.add_entry(text, latency_ms, source)


class Header(ft.Container):
    """Header de la aplicación."""
    
    def __init__(self, title: str = "Transcripción en Tiempo Real"):
        super().__init__(
            content=ft.Text(
                title,
                size=28,
                weight=ft.FontWeight.W_600,
                text_align=ft.TextAlign.CENTER,
                color=ThemeColors.DARK,
            ),
            alignment=ft.alignment.center,
            margin=ft.margin.only(bottom=20),
        )


class Footer(ft.Container):
    """Footer de la aplicación."""
    
    def __init__(self, text: str = "Sistema de transcripción de audio con VAD y Whisper"):
        super().__init__(
            content=ft.Text(
                text,
                size=12,
                color="#6c757d",
                text_align=ft.TextAlign.CENTER,
            ),
            alignment=ft.alignment.center,
            margin=ft.margin.only(top=20),
            border=ft.border.only(top=ft.BorderSide(1, ThemeColors.BORDER)),
            padding=ft.padding.only(top=15),
        )
