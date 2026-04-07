"""Intent-aware window budget defaults."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class WindowBudget:
    relevance_threshold: float
    window_cap: int
    keep_neighbor_bias: str = "balanced"


class WindowBudgetPolicy:
    """Shared budget profile for the first rebuilt release."""

    def __init__(self) -> None:
        self._profiles: dict[str, WindowBudget] = {
            "INTENT_ENUMERATION": WindowBudget(0.50, 12, "balanced"),
            "INTENT_PROCEDURE": WindowBudget(0.70, 6, "higher"),
            "INTENT_INFORMATION": WindowBudget(0.60, 8, "balanced"),
            "INTENT_COMPARISON": WindowBudget(0.60, 8, "balanced"),
            "INTENT_POLICY": WindowBudget(0.65, 10, "higher"),
        }
        self._default = self._profiles["INTENT_INFORMATION"]

    def for_intent(self, intent: str) -> WindowBudget:
        return self._profiles.get(intent, self._default)
