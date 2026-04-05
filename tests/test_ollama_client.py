import respx
from httpx import Response

from rag_context_compressor.adapters.ollama import OllamaClient


@respx.mock
def test_ollama_client_generate_calls_official_endpoint():
    route = respx.post("http://127.0.0.1:11434/api/generate").mock(
        return_value=Response(
            200,
            json={
                "model": "qwen3.5:latest",
                "response": "Employees",
                "prompt_eval_count": 12,
                "eval_count": 3,
                "total_duration": 1000,
            },
        )
    )

    client = OllamaClient()
    result = client.generate(model="qwen3.5:latest", prompt="Who can apply?")

    assert route.called
    assert result.response == "Employees"
    assert result.model == "qwen3.5:latest"
