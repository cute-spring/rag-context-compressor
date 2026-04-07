"""Shared value objects for the rebuilt core pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class Passage:
    passage_id: str
    chunk_id: str
    doc_id: str
    text: str
    title: str
    position: int
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class RankedChunk:
    chunk: Chunk
    score: float
    rank: int = 0


@dataclass(slots=True)
class RankedPassage:
    passage: Passage
    score: float
    rank: int = 0


@dataclass(slots=True)
class AnswerWindowItem:
    item_id: str
    doc_id: str
    chunk_id: str
    passage_id: str
    title: str
    passage_text: str
    chunk_metadata: dict[str, Any] = field(default_factory=dict)
    passage_metadata: dict[str, Any] = field(default_factory=dict)
    user_metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class FinalWindow:
    query_id: str
    query: str
    intent: str
    window_mode: str
    window_text: str
    items: list[AnswerWindowItem] = field(default_factory=list)
    trace: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class EnhancementDecision:
    should_enhance: bool
    reason: str
    action: str
    override_window_cap: int | None = None
    override_intent: str | None = None
    override_threshold: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
