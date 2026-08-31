"""Centralized logger for the test framework.

Ensures request/response logging is consistent and never leaks secrets
(passwords, tokens, card numbers) into log output or Allure attachments.
"""
import logging
import sys

from config.settings import get_config

_SENSITIVE_KEYS = {"password", "access_token", "authorization", "card_number", "hashed_password"}


def _redact(data):
    """Recursively redact sensitive keys from dicts before logging."""
    if isinstance(data, dict):
        return {
            k: ("***REDACTED***" if k.lower() in _SENSITIVE_KEYS else _redact(v))
            for k, v in data.items()
        }
    if isinstance(data, list):
        return [_redact(item) for item in data]
    return data


def get_logger(name: str) -> logging.Logger:
    config = get_config()
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(getattr(logging, config.log_level.upper(), logging.INFO))
    return logger


def redact(data):
    return _redact(data)
