"""
Punto de entrada del servidor.

Este archivo mantiene compatibilidad con la configuración existente
mientras delega toda la lógica a la nueva arquitectura modular.

Uso:
    uvicorn server:app --host 0.0.0.0 --port 8000 --reload
"""
from src.app import app

# Re-exportar app para uvicorn
__all__ = ["app"]

