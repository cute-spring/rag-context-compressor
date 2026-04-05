import json

from rag_context_compressor.cli.build_public_eval import main


def test_build_public_eval_cli_main(monkeypatch, tmp_path):
    def fake_build_public_eval_sets(*args, **kwargs):
        payload = {
            "hotpotqa_count": 2,
            "financebench_count": 1,
            "boolq_count": 1,
            "scanned_hotpotqa_count": 20,
            "scanned_financebench_count": 10,
            "scanned_boolq_count": 8,
            "regression_hotpotqa_count": 1,
            "regression_financebench_count": 1,
            "regression_boolq_count": 1,
            "mixed_regression_count": 3,
            "mixed_benchmark_count": 4,
            "sources": {"hotpotqa": {"revision": "hotpotqa-sha"}},
            "outputs": {"benchmark_mixed": "eval_data/curated/benchmark/mixed-benchmark-4.jsonl"},
        }
        return type("Summary", (), payload)()

    monkeypatch.setattr(
        "rag_context_compressor.cli.build_public_eval.build_public_eval_sets",
        fake_build_public_eval_sets,
    )

    output_file = tmp_path / "summary.json"
    exit_code = main(["--summary-output", str(output_file)])

    assert exit_code == 0
    payload = json.loads(output_file.read_text(encoding="utf-8"))
    assert payload["mixed_benchmark_count"] == 4
