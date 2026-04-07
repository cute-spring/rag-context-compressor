from __future__ import annotations

from pathlib import Path

from rag_context_compressor.cli import evaluate_rerank, export_judge_recommendations, process_evidence
from rag_context_compressor.cli import two_pass_report


def test_two_pass_report_cli_runs_all_stages(tmp_path, monkeypatch):
    calls: list[tuple[str, list[str]]] = []

    def fake_process_main(argv):
        calls.append(("process", list(argv)))
        return 0

    def fake_evaluate_main(argv):
        calls.append(("evaluate", list(argv)))
        return 0

    def fake_export_main(argv):
        calls.append(("export", list(argv)))
        return 0

    monkeypatch.setattr(process_evidence, "main", fake_process_main)
    monkeypatch.setattr(evaluate_rerank, "main", fake_evaluate_main)
    monkeypatch.setattr(export_judge_recommendations, "main", fake_export_main)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-deepseek")

    exit_code = two_pass_report.main([str(tmp_path / "report")])

    assert exit_code == 0
    assert [call[0] for call in calls] == ["process", "evaluate", "export"]

    process_args = calls[0][1]
    evaluate_args = calls[1][1]
    export_args = calls[2][1]

    assert process_args[0] == "--samples"
    assert "--llm-judge-mode" not in process_args
    assert evaluate_args[0] == "--samples"
    assert "--llm-judge-critic-provider" in evaluate_args
    assert export_args[0] == "--input"
    assert Path(export_args[1]).name == "two-pass-judge.jsonl"
