from rag_context_compressor.datasets import build_default_registry
from rag_context_compressor.eval import EvaluationReport, write_report_json


def test_default_registry_contains_normalized_jsonl():
    registry = build_default_registry()

    assert "normalized_jsonl" in registry.names()


def test_write_report_json(tmp_path):
    report = EvaluationReport(
        run_name="smoke-baseline",
        dataset_name="demo",
        metrics={"answer_exact_match": 1.0},
        sample_count=1,
        notes=["initial smoke run"],
    )

    output_path = write_report_json(report, tmp_path / "report.json")

    assert output_path.exists()
    assert '"run_name": "smoke-baseline"' in output_path.read_text(encoding="utf-8")
