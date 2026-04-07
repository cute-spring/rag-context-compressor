"""Deterministic single-label intent classification."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class IntentClassification:
    intent: str
    secondary_intents: list[str] = field(default_factory=list)
    confidence: float = 1.0


class IntentClassifier:
    """Rule-based intent classifier with a single primary label."""

    _procedure_patterns = (
        "步骤",
        "流程",
        "怎么",
        "如何",
        "具体做法",
        "办理",
        "执行",
        "procedure",
        "steps",
        "how to",
    )
    _policy_patterns = (
        "是否",
        "能否",
        "需要",
        "审批",
        "例外",
        "规定",
        "权限",
        "适用",
        "约束",
        "allow",
        "require",
        "policy",
        "rule",
        "must",
    )
    _comparison_patterns = (
        "比较",
        "对比",
        "区别",
        "还是",
        "vs",
        "versus",
        "difference",
        "compare",
    )
    _enumeration_patterns = (
        "有哪些",
        "列出",
        "方案",
        "选项",
        "ways",
        "options",
        "alternatives",
    )

    def classify(self, query: str) -> IntentClassification:
        normalized = query.strip().lower()
        if self._matches(normalized, self._procedure_patterns):
            return IntentClassification(intent="INTENT_PROCEDURE")
        if self._matches(normalized, self._policy_patterns):
            return IntentClassification(intent="INTENT_POLICY")
        if self._matches(normalized, self._comparison_patterns):
            return IntentClassification(intent="INTENT_COMPARISON")
        if self._matches(normalized, self._enumeration_patterns):
            return IntentClassification(intent="INTENT_ENUMERATION")
        return IntentClassification(intent="INTENT_INFORMATION")

    @staticmethod
    def _matches(text: str, patterns: tuple[str, ...]) -> bool:
        return any(pattern in text for pattern in patterns)
