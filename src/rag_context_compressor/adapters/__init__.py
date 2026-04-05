"""Adapter implementations for local and external providers."""

from .rerank import RerankServiceClient, RerankServiceResult

__all__ = [
    "RerankServiceClient",
    "RerankServiceResult",
]
