from __future__ import annotations

import json

from rag_context_compressor.cli import process_evidence as process_evidence_cli


def test_process_evidence_can_attach_llm_judge(tmp_path, monkeypatch):
    samples_path = tmp_path / "samples.jsonl"
    output_path = tmp_path / "compressed.jsonl"
    judge_output_path = tmp_path / "judge.jsonl"
    samples_path.write_text(
        json.dumps(
            {
                "id": "sample-001",
                "query": "Who can apply for the reimbursement?",
                "documents": [
                    {
                        "doc_id": "doc-1",
                        "title": "Reimbursement Policy",
                        "text": "Full-time employees can apply. Contractors need approval.",
                        "passages": [
                            {"passage_id": "p1", "text": "Full-time employees can apply."},
                            {"passage_id": "p2", "text": "Contractors need approval."},
                        ],
                        "metadata": {"source": "demo-policy"},
                    }
                ],
            }
        )
        + "\n",
        encoding="utf-8",
    )

    class FakeRunner:
        def run(self, **kwargs):
            return {
                "payload": {"query_id": kwargs["query_id"]},
                "report": {
                    "overall_score": 9.0,
                    "coverage_score": 9.0,
                    "noise_reduction_score": 8.0,
                    "faithfulness_score": 9.0,
                    "compression_quality_score": 8.0,
                    "keep_critical_info": True,
                    "missing_critical_info": [],
                    "extra_noise_found": [],
                    "step_by_step_assessment": [],
                    "suggestions": [],
                    "reason": "looks good",
                    "notes": {},
                },
            }

    monkeypatch.setattr(process_evidence_cli, "build_link_level_judge_runner", lambda **kwargs: FakeRunner())

    exit_code = process_evidence_cli.main(
        [
            "--samples",
            str(samples_path),
            "--output",
            str(output_path),
            "--route-policy",
            "quality",
            "--llm-judge-base-url",
            "http://127.0.0.1:11434",
            "--llm-judge-model",
            "qwen3.5:latest",
            "--llm-judge-output",
            str(judge_output_path),
        ]
    )

    assert exit_code == 0

    compressed_rows = [json.loads(line) for line in output_path.read_text(encoding="utf-8").splitlines() if line]
    judge_rows = [json.loads(line) for line in judge_output_path.read_text(encoding="utf-8").splitlines() if line]

    assert compressed_rows[0]["llm_judge"]["overall_score"] == 9.0
    assert judge_rows[0]["report"]["overall_score"] == 9.0
