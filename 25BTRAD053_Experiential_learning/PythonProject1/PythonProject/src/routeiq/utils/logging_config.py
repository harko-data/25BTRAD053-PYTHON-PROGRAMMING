"""Centralized logging configuration with automatic secret masking."""

import logging
import re
import sys
from typing import Optional

# Regex pattern for Google API Keys (e.g. AIzaSy...)
API_KEY_PATTERN = re.compile(r"AIza[0-9A-Za-z-_]{35}")


class SecretMaskingFilter(logging.Filter):
    """Logging filter that sanitizes accidental API credentials from log messages."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = API_KEY_PATTERN.sub("[REDACTED_API_KEY]", record.msg)
        if record.args:
            sanitized_args = []
            for arg in record.args:
                if isinstance(arg, str):
                    sanitized_args.append(API_KEY_PATTERN.sub("[REDACTED_API_KEY]", arg))
                else:
                    sanitized_args.append(arg)
            record.args = tuple(sanitized_args)
        return True


def configure_logging(level: int = logging.INFO) -> None:
    """Initialize system-wide logging with security filters and clean formatters."""
    root_logger = logging.getLogger()
    if root_logger.handlers:
        return

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    handler.setFormatter(formatter)
    handler.addFilter(SecretMaskingFilter())

    root_logger.setLevel(level)
    root_logger.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    """Return a configured logger with secret masking attached."""
    configure_logging()
    logger = logging.getLogger(name)
    logger.addFilter(SecretMaskingFilter())
    return logger
