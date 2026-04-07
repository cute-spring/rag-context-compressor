from __future__ import annotations

import csv
import json

from rag_context_compressor.cli import export_judge_recommendations as exporter


def test_export_judge_recommendations_writes_jsonl_csv_and_summary(tmp_path):
    input_path = tmp_path / "judge.jsonl"
    output_jsonl = tmp_path / "normalized.jsonl"
    output_csv = tmp_path / "recommendations.csv"
    summary_json = tmp_path / "summary.json"
    summary_md = tmp_path / "summary.md"

    input_path.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "query_id": "sample-001",
                        "payload": {"query": "Who can apply?"},
                        "passes": {
                            "initial": {
                                "provider": "openrouter",
                                "model": "qwen/qwen3.6-plus:free",
                                "report": {
                                    "overall_score": 6.0,
                                    "coverage_score": 6.0,
                                    "noise_reduction_score": 7.0,
                                    "faithfulness_score": 7.0,
                                    "compression_quality_score": 6.5,
                                    "keep_critical_info": True,
                                    "missing_critical_info": ["exception clause"],
                                    "extra_noise_found": ["duplicate sentence"],
                                    "step_by_step_assessment": [],
                                    "suggestions": ["increase neighbor window"],
                                    "reason": "initial pass",
                                    "notes": {},
                                },
                            },
                            "critic": {
                                "provider": "deepseek",
                                "model": "deepseek-chat",
                                "report": {
                                    "overall_score": 8.5,
                                    "coverage_score": 8.0,
                                    "noise_reduction_score": 9.0,
                                    "faithfulness_score": 9.0,
                                    "compression_quality_score": 8.5,
                                    "keep_critical_info": True,
                                    "missing_critical_info": [],
                                    "extra_noise_found": [],
                                    "step_by_step_assessment": [],
                                    "suggestions": [],
                                    "is_good_enough": True,
                                    "needs_adjustment": False,
                                    "decision": "keep",
                                    "adjustment_summary": "already good",
                                    "dimension_recommendations": [
                                        {
                                            "dimension": "coverage",
                                            "status": "ok",
                                            "issue": "",
                                            "suggested_adjustment": "keep current threshold",
                                            "target_parameters": [],
                                            "expected_effect": "stable output",
                                            "priority": "low",
                                            "confidence": 0.9,
                                        },
                                        {
                                            "dimension": "noise_reduction",
                                            "status": "needs_adjustment",
                                            "issue": "still some duplicate text",
                                            "suggested_adjustment": "raise relevance_threshold",
                                            "target_parameters": ["relevance_threshold"],
                                            "expected_effect": "remove duplicates",
                                            "priority": "high",
                                            "confidence": 0.95,
                                        },
                                    ],
                                    "parameter_adjustments": [
                                        {
                                            "parameter": "relevance_threshold",
                                            "direction": "increase",
                                            "suggestion": "raise by 0.05",
                                            "rationale": "noise remains",
                                            "expected_effect": "fewer duplicates",
                                            "priority": "high",
                                            "confidence": 0.95,
                                        }
                                    ],
                                    "reason": "critic pass",
                                    "notes": {"stage": "critic"},
                                },
                            },
                        },
                    }
                )
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    exit_code = exporter.main(
        [
            "--input",
            str(input_path),
            "--output-jsonl",
            str(output_jsonl),
            "--output-csv",
            str(output_csv),
            "--summary-json",
            str(summary_json),
            "--summary-md",
            str(summary_md),
        ]
    )

    assert exit_code == 0

    normalized_rows = [json.loads(line) for line in output_jsonl.read_text(encoding="utf-8").splitlines() if line]
    assert normalized_rows[0]["query_id"] == "sample-001"
    assert normalized_rows[0]["is_two_pass"] is True
    assert normalized_rows[0]["decision"] == "keep"
    assert normalized_rows[0]["dimension_recommendations"][1]["dimension"] == "noise_reduction"
    assert normalized_rows[0]["parameter_adjustments"][0]["parameter"] == "relevance_threshold"

    csv_rows = list(csv.DictReader(output_csv.open("r", encoding="utf-8")))
    assert csv_rows[0]["kind"] == "case"
    assert csv_rows[1]["kind"] == "dimension"
    assert csv_rows[1]["dimension"] == "coverage"
    assert csv_rows[2]["kind"] == "dimension"
    assert csv_rows[3]["kind"] == "parameter"
    assert csv_rows[3]["parameter"] == "relevance_threshold"

    summary = json.loads(summary_json.read_text(encoding="utf-8"))
    assert summary["case_count"] == 1
    assert summary["good_enough_count"] == 1
    assert summary["dimension_counts"]["noise_reduction:needs_adjustment"] == 1
    assert summary["parameter_counts"]["relevance_threshold:increase"] == 1
    assert summary["dimension_summary"][0]["dimension"] == "noise_reduction"
    assert summary["parameter_summary"][0]["parameter"] == "relevance_threshold"

    md = summary_md.read_text(encoding="utf-8")
    assert "# Judge Recommendation Summary" in md
    assert "## Executive Summary" in md
    assert "## Recommended Focus" in md
    assert "## Dimension Findings" in md
    assert "## Next Actions" in md
    assert "noise_reduction" in md
    assert "relevance_threshold" in md
