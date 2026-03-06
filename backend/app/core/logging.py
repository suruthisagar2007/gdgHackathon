"""Logging configuration."""
import logging
import json
from pythonjsonlogger import jsonlogger
from app.core.config import settings


def setup_logging():
    """Configure application logging."""
    root_logger = logging.getLogger()
    root_logger.setLevel(settings.LOG_LEVEL)
    root_logger.handlers.clear()
    
    # JSON formatter for structured logging
    log_format = "%(timestamp)s %(level)s %(name)s %(message)s"
    json_formatter = jsonlogger.JsonFormatter(log_format)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(json_formatter)
    root_logger.addHandler(console_handler)
    
    # File handler (best effort)
    try:
        file_handler = logging.FileHandler("app.log")
        file_handler.setFormatter(json_formatter)
        root_logger.addHandler(file_handler)
    except OSError:
        # In locked/read-only environments, continue with console logging only.
        pass
    
    return root_logger
