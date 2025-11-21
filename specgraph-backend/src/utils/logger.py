"""
Structured JSON Logging Utility - Phase 1
Spec reference: phase-1-core-infrastructure.md:242-245
"""

import logging
import json
import sys
from datetime import datetime
from typing import Any, Dict, Optional
from contextvars import ContextVar

# Context variable for request ID
request_id_var: ContextVar[Optional[str]] = ContextVar('request_id', default=None)


class JSONFormatter(logging.Formatter):
    """Format log records as JSON"""

    def __init__(
        self,
        include_timestamp: bool = True,
        include_request_id: bool = True,
    ):
        super().__init__()
        self.include_timestamp = include_timestamp
        self.include_request_id = include_request_id

    def format(self, record: logging.LogRecord) -> str:
        log_data: Dict[str, Any] = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        if self.include_timestamp:
            log_data["timestamp"] = datetime.utcnow().isoformat() + "Z"

        if self.include_request_id:
            request_id = request_id_var.get()
            if request_id:
                log_data["request_id"] = request_id

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # Add extra fields
        if hasattr(record, 'extra_fields'):
            log_data.update(record.extra_fields)

        return json.dumps(log_data)


def setup_logging(
    level: str = "INFO",
    format_type: str = "json",
    include_timestamp: bool = True,
    include_request_id: bool = True,
) -> None:
    """
    Set up application logging

    Args:
        level: Logging level (DEBUG, INFO, WARN, ERROR)
        format_type: Format type ('json' or 'text')
        include_timestamp: Include timestamp in logs
        include_request_id: Include request ID in logs
    """
    log_level = getattr(logging, level.upper(), logging.INFO)

    # Create handler
    handler = logging.StreamHandler(sys.stdout)

    # Set formatter
    if format_type == "json":
        formatter = JSONFormatter(
            include_timestamp=include_timestamp,
            include_request_id=include_request_id,
        )
    else:
        # Text format for development
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )

    handler.setFormatter(formatter)

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.handlers = []  # Clear existing handlers
    root_logger.addHandler(handler)

    # Reduce noise from third-party libraries
    logging.getLogger("neo4j").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance"""
    return logging.getLogger(name)


def set_request_id(request_id: str) -> None:
    """Set request ID in context for logging"""
    request_id_var.set(request_id)


def clear_request_id() -> None:
    """Clear request ID from context"""
    request_id_var.set(None)


def log_with_context(
    logger: logging.Logger,
    level: str,
    message: str,
    **extra_fields: Any,
) -> None:
    """
    Log a message with additional context fields

    Args:
        logger: Logger instance
        level: Log level ('debug', 'info', 'warning', 'error')
        message: Log message
        **extra_fields: Additional fields to include in log
    """
    log_func = getattr(logger, level.lower())
    record = logger.makeRecord(
        logger.name,
        getattr(logging, level.upper()),
        "(unknown file)",
        0,
        message,
        (),
        None,
    )
    record.extra_fields = extra_fields
    logger.handle(record)