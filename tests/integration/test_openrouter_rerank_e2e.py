from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from rag_context_compressor.cli import evaluate_rerank


def _read_env_value(name: str) -> str | None:
    value = os.environ.get(name)
    if value and value != "mock":
        return value

    env_path = Path(__file__).resolve().parents[2] / ".env"
    if not env_path.exists():
        return None

    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, raw_value = line.split("=", 1)
        if key == name and raw_value:
            return raw_value.strip().strip('"').strip("'")
    return None


@pytest.mark.external_api
def test_openrouter_rerank_e2e_generates_real_outputs(tmp_path):
    api_key = _read_env_value("OPENROUTER_API_KEY")
    if not api_key:
        pytest.skip("OPENROUTER_API_KEY is not available")

    samples_path = tmp_path / "samples.jsonl"
    samples = Path("eval_data/normalized/demo-smoke.jsonl").read_text(encoding="utf-8").splitlines()
    samples_path.write_text("\n".join(line for line in samples if line.strip()[:1]) + "\n", encoding="utf-8")

    output_dir = tmp_path / "openrouter-rerank"
    exit_code = evaluate_rerank.main(
        [
            "--samples",
            str(samples_path),
            "--output-dir",
            str(output_dir),
            "--rerank-provider",
            "openrouter",
            "--rerank-base-url",
            "https://openrouter.ai/api/v1",
            "--rerank-model",
            "cohere/rerank-v3.5",
            "--rerank-api-key",
            api_key,
            "--rerank-site-url",
            "https://example.com",
            "--rerank-site-name",
            "rag-context-compressor-tests",
            "--dataset-name",
            "demo-smoke",
            "--run-prefix",
            "openrouter-e2e",
        ]
    )

    assert exit_code == 0

    lexical_path = output_dir / "openrouter-e2e-lexical.jsonl"
    rerank_path = output_dir / "openrouter-e2e-rerank.jsonl"
    report_path = output_dir / "openrouter-e2e-report.json"

    assert lexical_path.exists()
    assert rerank_path.exists()
    assert report_path.exists()

    lexical_rows = [json.loads(line) for line in lexical_path.read_text(encoding="utf-8").splitlines() if line]
    rerank_rows = [json.loads(line) for line in rerank_path.read_text(encoding="utf-8").splitlines() if line]
    report = json.loads(report_path.read_text(encoding="utf-8"))

    assert len(lexical_rows) == 1
    assert len(rerank_rows) == 1
    assert report["sample_count"] == 1
    assert rerank_rows[0]["trace"]["rerank_applied"] is True
    assert rerank_rows[0]["retrieved_doc_ids"]
