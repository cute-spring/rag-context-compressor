from __future__ import annotations

import re


MONEY_PATTERN = re.compile(r"\$?\s?([0-9]{1,3}(?:,[0-9]{3})+|[0-9]+(?:\.[0-9]+)?)")


class RuleBasedAnswerSynthesizer:
    """A small rule-based answer normalizer for baseline evaluation."""

    def synthesize(self, *, query: str, evidence_text: str) -> str:
        normalized_query = query.strip().lower()
        normalized_text = evidence_text.strip()

        if not normalized_text:
            return normalized_text

        if normalized_query.startswith("who "):
            extracted = self._extract_subject_phrase(normalized_text)
            if extracted:
                return extracted

        if self._looks_numeric_question(normalized_query):
            extracted = self._extract_money_or_number(normalized_text)
            if extracted:
                return extracted

        return normalized_text

    def _extract_subject_phrase(self, text: str) -> str | None:
        for marker in (" can ", " may ", " must ", " should "):
            if marker in text.lower():
                head = text[: text.lower().index(marker)].strip(" .,:;")
                if head:
                    return head
        return None

    def _looks_numeric_question(self, query: str) -> bool:
        keywords = ("amount", "total", "cost", "expense", "capital expenditure", "capex", "how much")
        return any(keyword in query for keyword in keywords)

    def _extract_money_or_number(self, text: str) -> str | None:
        match = MONEY_PATTERN.search(text)
        if not match:
            return None
        raw = match.group(1).replace(",", "")
        if "." in raw:
            try:
                return f"${float(raw):.2f}"
            except ValueError:
                return None
        try:
            return f"${int(raw):.2f}"
        except ValueError:
            return None
