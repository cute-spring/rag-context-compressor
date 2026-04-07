"""Acceptance gate thresholds for the rebuilt core path."""

from __future__ import annotations


class AcceptanceGateEvaluator:
    def thresholds(self) -> dict[str, float]:
        return {
            "token_reduction_min": 0.25,
            "filtered_better_or_tie_min": 0.80,
            "filtered_worse_max": 0.10,
        }
