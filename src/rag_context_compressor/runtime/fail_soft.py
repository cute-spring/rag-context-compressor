"""Fail-soft handling for judge timeouts and degraded windows."""

from __future__ import annotations

from typing import Any

from ..judge.protocol import JudgeResponse, JudgeTimeoutError


def fail_soft_response(*, error: Exception, trace: dict[str, Any]) -> JudgeResponse:
    if not isinstance(error, JudgeTimeoutError):
        reason = str(error)
    else:
        reason = "judge timeout"
    return JudgeResponse(
        verdict="DEGRADED",
        judge_status="timeout",
        window_is_adequate="unknown",
        key_information_missing="unknown",
        redundancy_level="unknown",
        intent_fit="unknown",
        adjustment_needed="yes",
        reason=reason,
        trace=trace,
    )
