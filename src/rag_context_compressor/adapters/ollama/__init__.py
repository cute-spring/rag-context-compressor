"""Ollama adapters built on the official REST API."""

from .client import OllamaClient, OllamaGenerateResult

__all__ = [
    "OllamaClient",
    "OllamaGenerateResult",
]
