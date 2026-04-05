from unittest.mock import MagicMock, patch

from rag_context_compressor.adapters import RerankServiceClient


def test_rerank_service_client_parses_score_array():
    mock_response = MagicMock()
    mock_response.read.return_value = b"[0.9, 0.1, 0.7]"
    mock_response.__enter__.return_value = mock_response
    mock_response.__exit__.return_value = None

    with patch("urllib.request.urlopen", return_value=mock_response) as mocked_urlopen:
        client = RerankServiceClient()
        results = client.rerank(
            query="什么是RAG",
            documents=[
                "RAG是检索增强生成",
                "大语言模型是LLM",
                "RAG通过检索提高准确性",
            ],
        )

    assert mocked_urlopen.called
    assert results[0].index == 0
    assert results[0].score == 0.9


def test_rerank_service_client_parses_actual_service_shape():
    mock_response = MagicMock()
    mock_response.read.return_value = (
        b'{"model":"bge-reranker-v2-m3.Q4_K_M.gguf","object":"list","usage":{"prompt_tokens":42,"total_tokens":42},'
        b'"results":[{"index":0,"relevance_score":5.593122482299805},{"index":2,"relevance_score":1.3321266174316406},{"index":1,"relevance_score":-7.009249210357666}]}'
    )
    mock_response.__enter__.return_value = mock_response
    mock_response.__exit__.return_value = None

    with patch("urllib.request.urlopen", return_value=mock_response):
        client = RerankServiceClient()
        results = client.rerank(
            query="什么是RAG",
            documents=[
                "RAG是检索增强生成",
                "大语言模型是LLM",
                "RAG通过检索提高准确性",
            ],
        )

    assert results[0].index == 0
    assert results[0].score == 5.593122482299805
    assert results[1].index == 2
    assert results[2].index == 1
