"""Contract builders for downstream answer windows."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict
from typing import Any

from .types import FinalWindow


class AnswerWindowBuilder:
    def build(self, window: FinalWindow) -> dict[str, Any]:
        return {
            "contract_version": "answer-window.v2",
            "query_id": window.query_id,
            "query": window.query,
            "intent": window.intent,
            "window_mode": window.window_mode,
            "window_text": window.window_text,
            "items": [asdict(item) for item in window.items],
            "trace": deepcopy(window.trace),
        }
