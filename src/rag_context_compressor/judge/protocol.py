"""Judge request/response schema for online verification."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


class JudgeTimeoutError(RuntimeError):
    pass


@dataclass(slots=True)
class JudgeRequest:
    query: str
    intent: str
    original_chunks: list[str]
    candidate_window: str
    query_id: str | None = None
    window_mode: str = "core"
    trace: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class JudgeResponse:
    verdict: str
    judge_status: str
    window_is_adequate: str
    key_information_missing: str
    redundancy_level: str
    intent_fit: str
    adjustment_needed: str
    reason: str
    trace: dict[str, Any] = field(default_factory=dict)


class JudgeProtocol(Protocol):
    def evaluate(self, request: JudgeRequest) -> JudgeResponse:
        raise NotImplementedError


class DefaultJudge:
    def evaluate(self, request: JudgeRequest) -> JudgeResponse:
        has_content = bool(request.candidate_window.strip())
        verdict = "PASS" if has_content else "FAIL"
        judge_status = "pass" if has_content else "fail"
        return JudgeResponse(
            verdict=verdict,
            judge_status=judge_status,
            window_is_adequate="yes" if has_content else "no",
            key_information_missing="no" if has_content else "yes",
            redundancy_level="low",
            intent_fit="good",
            adjustment_needed="no",
            reason="window contains evidence" if has_content else "window is empty",
        )
