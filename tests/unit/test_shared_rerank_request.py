from __future__ import annotations

import json

from rag_context_compressor.cli._shared import (
    HttpRerankRanker,
    OpenRouterRerankRanker,
    _normalize_rerank_base_url,
)


def test_http_rerank_ranker_trims_long_documents_before_post(monkeypatch):
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return None

        def read(self) -> bytes:
            return json.dumps({"results": []}).encode("utf-8")

    def fake_urlopen(req, timeout):
        captured["body"] = json.loads(req.data.decode("utf-8"))
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr("rag_context_compressor.cli._shared.request.urlopen", fake_urlopen)

    ranker = HttpRerankRanker("http://127.0.0.1:8009")
    long_doc = "x" * 1800
    ranker._request(query="hello", documents=[long_doc])

    assert captured["timeout"] == 30
    assert len(captured["body"]["documents"][0]) == 1200


def test_openrouter_rerank_ranker_builds_openrouter_request(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, object]:
            return {
                "results": [
                    {"index": 1, "relevance_score": 0.9, "document": {"text": "B"}},
                    {"index": 0, "relevance_score": 0.5, "document": {"text": "A"}},
                ]
            }

    def fake_post(url, headers=None, json=None, timeout=None):
        captured["url"] = url
        captured["headers"] = headers or {}
        captured["json"] = json or {}
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr("rag_context_compressor.cli._shared.requests.post", fake_post)

    ranker = OpenRouterRerankRanker(
        api_key="test-key",
        model="cohere/rerank-v3.5",
        site_url="https://example.com",
        site_name="rag-context-compressor",
    )

    result = ranker._request(query="What is the capital of France?", documents=["Paris", "London"])

    assert captured["url"] == "https://openrouter.ai/api/v1/rerank"
    assert captured["headers"]["Authorization"] == "Bearer test-key"
    assert captured["headers"]["HTTP-Referer"] == "https://example.com"
    assert captured["headers"]["X-OpenRouter-Title"] == "rag-context-compressor"
    assert captured["json"]["model"] == "cohere/rerank-v3.5"
    assert captured["json"]["query"] == "What is the capital of France?"
    assert captured["json"]["top_n"] == 2
    assert captured["timeout"] == 120.0
    assert result["results"][0]["index"] == 1


def test_openrouter_normalizes_default_local_base_url():
    assert _normalize_rerank_base_url(rerank_provider="openrouter", rerank_base_url=None) == "https://openrouter.ai/api/v1"
    assert (
        _normalize_rerank_base_url(
            rerank_provider="openrouter",
            rerank_base_url="http://127.0.0.1:8009",
        )
        == "https://openrouter.ai/api/v1"
    )
    assert _normalize_rerank_base_url(rerank_provider="http", rerank_base_url="http://127.0.0.1:8009") == "http://127.0.0.1:8009"
