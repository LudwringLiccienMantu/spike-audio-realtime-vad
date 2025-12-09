"""
Configuración centralizada de logging.
Provee loggers consistentes para toda la aplicación.
"""
import logging
import sys
from typing import Optional


# Formato de logs
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(level: str = "INFO") -> None:
    """
    Configura el logging global de la aplicación.
    
    Args:
        level: Nivel de logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    log_level = getattr(logging, level.upper(), logging.INFO)
    
    # Configurar el logger raíz
    logging.basicConfig(
        level=log_level,
        format=LOG_FORMAT,
        datefmt=LOG_DATE_FORMAT,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Reducir verbosidad de librerías externas
    logging.getLogger("uvicorn").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("faster_whisper").setLevel(logging.WARNING)


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    Obtiene un logger con el nombre especificado.
    
    Args:
        name: Nombre del logger. Si es None, usa el nombre del módulo.
        
    Returns:
        Logger configurado.
    """
    logger = logging.getLogger(name or __name__)
    return logger


# Logger principal de la aplicación
logger = get_logger("audio-vad")


class LoggerMixin:
    """
    Mixin que provee un logger a cualquier clase.
    
    Uso:
        class MyClass(LoggerMixin):
            def my_method(self):
                self.logger.info("Mensaje")
    """
    
    @property
    def logger(self) -> logging.Logger:
        if not hasattr(self, "_logger"):
            self._logger = get_logger(self.__class__.__name__)
        return self._logger
