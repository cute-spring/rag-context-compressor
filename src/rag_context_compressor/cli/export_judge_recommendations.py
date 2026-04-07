"""Export standardized judge recommendations for bulk analysis."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

from ._shared import load_jsonl, write_jsonl


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rag-export-judge-recommendations")
    parser.add_argument("--input", required=True, help="Path to judge rows JSONL")
    parser.add_argument("--output-jsonl", help="Standardized per-case JSONL output")
    parser.add_argument("--output-csv", help="Flattened item-level CSV output")
    parser.add_argument("--summary-json", help="Aggregate summary JSON output")
    parser.add_argument("--summary-md", help="Aggregate human-readable Markdown report")
    args = parser.parse_args(argv)

    rows = load_jsonl(args.input)
    cases = [_normalize_case_row(row) for row in rows]

    if args.output_jsonl:
        write_jsonl(args.output_jsonl, cases)
    if args.output_csv:
        _write_csv(args.output_csv, cases)
    if args.summary_json:
        _write_summary_json(args.summary_json, cases)
    if args.summary_md:
        _write_summary_md(args.summary_md, cases)

    print(
        json.dumps(
            {
                "input": str(Path(args.input)),
                "cases": len(cases),
                "output_jsonl": args.output_jsonl,
                "output_csv": args.output_csv,
                "summary_json": args.summary_json,
                "summary_md": args.summary_md,
            },
            ensure_ascii=False,
        )
    )
    return 0


def _normalize_case_row(row: dict[str, Any]) -> dict[str, Any]:
    final_report = _pick_final_report(row)
    initial_report = _pick_initial_report(row)
    final_eval = _pick_final_evaluation(row)
    initial_eval = _pick_initial_evaluation(row)

    case = {
        "query_id": row.get("query_id", ""),
        "query": _extract_query(row),
        "is_two_pass": initial_report is not None,
        "final": {
            "provider": final_eval.get("provider", "") if final_eval else "",
            "model": final_eval.get("model", "") if final_eval else "",
            "report": final_report,
        },
        "initial": {
            "provider": initial_eval.get("provider", "") if initial_eval else "",
            "model": initial_eval.get("model", "") if initial_eval else "",
            "report": initial_report,
        },
        "decision": final_report.get("decision", ""),
        "is_good_enough": bool(final_report.get("is_good_enough", False)),
        "needs_adjustment": bool(final_report.get("needs_adjustment", False)),
        "adjustment_summary": str(final_report.get("adjustment_summary", "")),
        "overall_score": float(final_report.get("overall_score", 0.0)),
        "initial_overall_score": float(initial_report.get("overall_score", 0.0)) if initial_report else None,
        "score_delta": (
            float(final_report.get("overall_score", 0.0)) - float(initial_report.get("overall_score", 0.0))
            if initial_report
            else None
        ),
        "dimension_recommendations": _normalize_dimension_recommendations(final_report.get("dimension_recommendations")),
        "parameter_adjustments": _normalize_parameter_adjustments(final_report.get("parameter_adjustments")),
        "reason": str(final_report.get("reason", "")),
        "notes": final_report.get("notes", {}) if isinstance(final_report.get("notes"), dict) else {},
    }
    return case


def _pick_final_report(row: dict[str, Any]) -> dict[str, Any]:
    passes = row.get("passes") or {}
    critic = passes.get("critic") or {}
    report = critic.get("report") or row.get("report") or {}
    return dict(report)


def _pick_initial_report(row: dict[str, Any]) -> dict[str, Any] | None:
    passes = row.get("passes") or {}
    initial = passes.get("initial") or {}
    report = initial.get("report")
    if isinstance(report, dict):
        return dict(report)
    return None


def _pick_final_evaluation(row: dict[str, Any]) -> dict[str, Any]:
    passes = row.get("passes") or {}
    critic = passes.get("critic") or {}
    if isinstance(critic, dict):
        return dict(critic)
    evaluation = row.get("evaluation") or {}
    return dict(evaluation) if isinstance(evaluation, dict) else {}


def _pick_initial_evaluation(row: dict[str, Any]) -> dict[str, Any]:
    passes = row.get("passes") or {}
    initial = passes.get("initial") or {}
    if isinstance(initial, dict):
        return dict(initial)
    return {}


def _extract_query(row: dict[str, Any]) -> str:
    payload = row.get("payload") or {}
    if isinstance(payload, dict) and isinstance(payload.get("query"), str):
        return payload["query"]
    return str(row.get("query", ""))


def _normalize_dimension_recommendations(value: Any) -> list[dict[str, Any]]:
    if not value:
        return []
    items = value if isinstance(value, list) else [value]
    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(items):
        if isinstance(item, dict):
            normalized.append(
                {
                    "index": index,
                    "dimension": str(item.get("dimension", "")),
                    "status": str(item.get("status", "")),
                    "issue": str(item.get("issue", "")),
                    "suggested_adjustment": str(item.get("suggested_adjustment", "")),
                    "target_parameters": _as_json_text(item.get("target_parameters", [])),
                    "expected_effect": str(item.get("expected_effect", "")),
                    "priority": str(item.get("priority", "medium")),
                    "confidence": item.get("confidence"),
                }
            )
        else:
            normalized.append(
                {
                    "index": index,
                    "dimension": str(item),
                    "status": "unknown",
                    "issue": "",
                    "suggested_adjustment": "",
                    "target_parameters": "[]",
                    "expected_effect": "",
                    "priority": "medium",
                    "confidence": None,
                }
            )
    return normalized


def _normalize_parameter_adjustments(value: Any) -> list[dict[str, Any]]:
    if not value:
        return []
    items = value if isinstance(value, list) else [value]
    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(items):
        if isinstance(item, dict):
            normalized.append(
                {
                    "index": index,
                    "parameter": str(item.get("parameter", "")),
                    "direction": str(item.get("direction", "")),
                    "suggestion": str(item.get("suggestion", "")),
                    "rationale": str(item.get("rationale", "")),
                    "expected_effect": str(item.get("expected_effect", "")),
                    "priority": str(item.get("priority", "medium")),
                    "confidence": item.get("confidence"),
                }
            )
        else:
            normalized.append(
                {
                    "index": index,
                    "parameter": str(item),
                    "direction": "keep",
                    "suggestion": "",
                    "rationale": "",
                    "expected_effect": "",
                    "priority": "medium",
                    "confidence": None,
                }
            )
    return normalized


def _write_csv(path: str | Path, cases: list[dict[str, Any]]) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "kind",
        "query_id",
        "query",
        "is_two_pass",
        "decision",
        "is_good_enough",
        "needs_adjustment",
        "adjustment_summary",
        "overall_score",
        "initial_overall_score",
        "score_delta",
        "provider",
        "model",
        "item_index",
        "dimension",
        "status",
        "issue",
        "suggested_adjustment",
        "target_parameters",
        "expected_effect",
        "parameter",
        "direction",
        "suggestion",
        "rationale",
        "priority",
        "confidence",
    ]
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for case in cases:
            provider = case["final"]["provider"]
            model = case["final"]["model"]
            writer.writerow(
                {
                    "kind": "case",
                    "query_id": case["query_id"],
                    "query": case["query"],
                    "is_two_pass": case["is_two_pass"],
                    "decision": case["decision"],
                    "is_good_enough": case["is_good_enough"],
                    "needs_adjustment": case["needs_adjustment"],
                    "adjustment_summary": case["adjustment_summary"],
                    "overall_score": case["overall_score"],
                    "initial_overall_score": case["initial_overall_score"],
                    "score_delta": case["score_delta"],
                    "provider": provider,
                    "model": model,
                }
            )
            for item in case["dimension_recommendations"]:
                writer.writerow(
                    {
                        "kind": "dimension",
                        "query_id": case["query_id"],
                        "query": case["query"],
                        "is_two_pass": case["is_two_pass"],
                        "decision": case["decision"],
                        "is_good_enough": case["is_good_enough"],
                        "needs_adjustment": case["needs_adjustment"],
                        "adjustment_summary": case["adjustment_summary"],
                        "overall_score": case["overall_score"],
                        "initial_overall_score": case["initial_overall_score"],
                        "score_delta": case["score_delta"],
                        "provider": provider,
                        "model": model,
                        "item_index": item["index"],
                        "dimension": item["dimension"],
                        "status": item["status"],
                        "issue": item["issue"],
                        "suggested_adjustment": item["suggested_adjustment"],
                        "target_parameters": item["target_parameters"],
                        "expected_effect": item["expected_effect"],
                        "priority": item["priority"],
                        "confidence": item["confidence"],
                    }
                )
            for item in case["parameter_adjustments"]:
                writer.writerow(
                    {
                        "kind": "parameter",
                        "query_id": case["query_id"],
                        "query": case["query"],
                        "is_two_pass": case["is_two_pass"],
                        "decision": case["decision"],
                        "is_good_enough": case["is_good_enough"],
                        "needs_adjustment": case["needs_adjustment"],
                        "adjustment_summary": case["adjustment_summary"],
                        "overall_score": case["overall_score"],
                        "initial_overall_score": case["initial_overall_score"],
                        "score_delta": case["score_delta"],
                        "provider": provider,
                        "model": model,
                        "item_index": item["index"],
                        "parameter": item["parameter"],
                        "direction": item["direction"],
                        "suggestion": item["suggestion"],
                        "rationale": item["rationale"],
                        "expected_effect": item["expected_effect"],
                        "priority": item["priority"],
                        "confidence": item["confidence"],
                    }
                )


def _write_summary_json(path: str | Path, cases: list[dict[str, Any]]) -> None:
    summary = _build_summary(cases)
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def _build_summary(cases: list[dict[str, Any]]) -> dict[str, Any]:
    decision_counts = Counter(case["decision"] for case in cases)
    dimension_counts = Counter()
    parameter_counts = Counter()
    good_enough = 0
    needs_adjustment = 0
    total_score = 0.0
    score_deltas: list[float] = []
    dimension_priority_counts = Counter()
    parameter_priority_counts = Counter()
    dimension_stats: dict[str, dict[str, Any]] = {}
    parameter_stats: dict[str, dict[str, Any]] = {}

    for case in cases:
        total_score += float(case["overall_score"])
        if case["is_good_enough"]:
            good_enough += 1
        if case["needs_adjustment"]:
            needs_adjustment += 1
        if case["score_delta"] is not None:
            score_deltas.append(float(case["score_delta"]))
        for item in case["dimension_recommendations"]:
            key = f"{item['dimension']}:{item['status']}"
            dimension_counts[key] += 1
            dimension_priority_counts[item["priority"]] += 1
            dimension_entry = dimension_stats.setdefault(
                item["dimension"],
                {
                    "dimension": item["dimension"],
                    "case_count": 0,
                    "needs_adjustment_count": 0,
                    "ok_count": 0,
                    "score_total": 0.0,
                    "issues": Counter(),
                    "suggested_adjustments": Counter(),
                    "priority_counts": Counter(),
                    "target_parameters": Counter(),
                },
            )
            dimension_entry["case_count"] += 1
            dimension_entry["score_total"] += float(case["overall_score"])
            dimension_entry["priority_counts"][item["priority"]] += 1
            if item["status"] == "needs_adjustment":
                dimension_entry["needs_adjustment_count"] += 1
            elif item["status"] == "ok":
                dimension_entry["ok_count"] += 1
            if item["issue"]:
                dimension_entry["issues"][item["issue"]] += 1
            if item["suggested_adjustment"]:
                dimension_entry["suggested_adjustments"][item["suggested_adjustment"]] += 1
            for param in json.loads(item["target_parameters"] or "[]"):
                dimension_entry["target_parameters"][str(param)] += 1
        for item in case["parameter_adjustments"]:
            key = f"{item['parameter']}:{item['direction']}"
            parameter_counts[key] += 1
            parameter_priority_counts[item["priority"]] += 1
            parameter_entry = parameter_stats.setdefault(
                item["parameter"],
                {
                    "parameter": item["parameter"],
                    "case_count": 0,
                    "direction_counts": Counter(),
                    "suggestions": Counter(),
                    "priorities": Counter(),
                    "score_total": 0.0,
                },
            )
            parameter_entry["case_count"] += 1
            parameter_entry["direction_counts"][item["direction"]] += 1
            parameter_entry["priorities"][item["priority"]] += 1
            parameter_entry["score_total"] += float(case["overall_score"])
            if item["suggestion"]:
                parameter_entry["suggestions"][item["suggestion"]] += 1

    return {
        "case_count": len(cases),
        "good_enough_count": good_enough,
        "needs_adjustment_count": needs_adjustment,
        "decision_counts": dict(decision_counts),
        "average_final_score": (total_score / len(cases)) if cases else 0.0,
        "average_score_delta": (sum(score_deltas) / len(score_deltas)) if score_deltas else None,
        "dimension_counts": dict(dimension_counts),
        "parameter_counts": dict(parameter_counts),
        "dimension_priority_counts": dict(dimension_priority_counts),
        "parameter_priority_counts": dict(parameter_priority_counts),
        "dimension_summary": _finalize_dimension_stats(dimension_stats),
        "parameter_summary": _finalize_parameter_stats(parameter_stats),
    }


def _as_json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _write_summary_md(path: str | Path, cases: list[dict[str, Any]]) -> None:
    summary = _build_summary(cases)
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    improved_cases = sum(1 for case in cases if case["score_delta"] is not None and float(case["score_delta"]) > 0)
    unchanged_cases = sum(1 for case in cases if case["score_delta"] == 0)
    regressed_cases = sum(1 for case in cases if case["score_delta"] is not None and float(case["score_delta"]) < 0)
    with output.open("w", encoding="utf-8") as handle:
        handle.write("# Judge Recommendation Summary\n\n")
        handle.write("## Executive Summary\n\n")
        handle.write(f"- Total cases: {summary['case_count']}\n")
        handle.write(f"- Good enough: {summary['good_enough_count']}\n")
        handle.write(f"- Needs adjustment: {summary['needs_adjustment_count']}\n")
        handle.write(f"- Improved after rerank: {improved_cases}\n")
        handle.write(f"- Unchanged after rerank: {unchanged_cases}\n")
        handle.write(f"- Regressed after rerank: {regressed_cases}\n")
        handle.write(f"- Average final score: {summary['average_final_score']:.2f}\n")
        if summary["average_score_delta"] is not None:
            handle.write(f"- Average score delta: {summary['average_score_delta']:.2f}\n")
        handle.write("\n## What Changed\n\n")
        if summary["average_score_delta"] is None:
            handle.write("- No comparable initial/final score delta was available.\n")
        elif summary["average_score_delta"] > 0:
            handle.write("- Overall, the second pass improved the final score.\n")
        elif summary["average_score_delta"] < 0:
            handle.write("- Overall, the second pass regressed and needs attention.\n")
        else:
            handle.write("- Overall, the second pass did not materially change the score.\n")
        if improved_cases > regressed_cases:
            handle.write("- More cases improved than regressed.\n")
        elif regressed_cases > improved_cases:
            handle.write("- More cases regressed than improved.\n")
        else:
            handle.write("- Improvement and regression are currently balanced.\n")

        handle.write("\n## Recommended Focus\n\n")
        top_dims = [item for item in summary["dimension_summary"] if item["needs_adjustment_count"] > 0][:5]
        if top_dims:
            for item in top_dims:
                handle.write(
                    "- {dimension}: {needs_adjustment_count} cases need adjustment; top issue is `{top_issue}`; suggested adjustment is `{top_adjustment}`.\n".format(
                        dimension=item["dimension"],
                        needs_adjustment_count=item["needs_adjustment_count"],
                        top_issue=item["top_issue"] or "none",
                        top_adjustment=item["top_adjustment"] or "none",
                    )
                )
        else:
            handle.write("- No dimension needs adjustment right now.\n")

        handle.write("\n## Decision Counts\n\n")
        handle.write("| Decision | Count |\n| --- | ---: |\n")
        for decision, count in sorted(summary["decision_counts"].items()):
            handle.write(f"| {decision} | {count} |\n")

        handle.write("\n## Dimension Findings\n\n")
        handle.write(
            "| Dimension | Cases | Needs Adjustment | Avg Score | Top Issue | Suggested Adjustment | Priority |\n"
        )
        handle.write("| --- | ---: | ---: | ---: | --- | --- | --- |\n")
        for item in summary["dimension_summary"]:
            handle.write(
                "| {dimension} | {case_count} | {needs_adjustment_count} | {avg_score:.2f} | {top_issue} | {top_adjustment} | {top_priority} |\n".format(
                    dimension=item["dimension"],
                    case_count=item["case_count"],
                    needs_adjustment_count=item["needs_adjustment_count"],
                    avg_score=item["average_score"],
                    top_issue=item["top_issue"] or "-",
                    top_adjustment=item["top_adjustment"] or "-",
                    top_priority=item["top_priority"],
                )
            )

        handle.write("\n## Parameter Adjustments\n\n")
        handle.write(
            "| Parameter | Cases | Increase | Decrease | Keep | Top Suggestion | Priority |\n"
        )
        handle.write("| --- | ---: | ---: | ---: | ---: | --- | --- |\n")
        for item in summary["parameter_summary"]:
            handle.write(
                "| {parameter} | {case_count} | {increase_count} | {decrease_count} | {keep_count} | {top_suggestion} | {top_priority} |\n".format(
                    parameter=item["parameter"],
                    case_count=item["case_count"],
                    increase_count=item["increase_count"],
                    decrease_count=item["decrease_count"],
                    keep_count=item["keep_count"],
                    top_suggestion=item["top_suggestion"] or "-",
                    top_priority=item["top_priority"],
                )
            )

        handle.write("\n## Next Actions\n\n")
        if top_dims:
            for item in top_dims[:3]:
                handle.write(
                    "- Tune `{dimension}` first: {adjustment}.\n".format(
                        dimension=item["dimension"],
                        adjustment=item["top_adjustment"] or "review the current threshold and neighbor window",
                    )
                )
        else:
            handle.write("- Keep current settings and continue collecting more samples.\n")


def _finalize_dimension_stats(stats: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    finalized: list[dict[str, Any]] = []
    for item in stats.values():
        finalized.append(
            {
                "dimension": item["dimension"],
                "case_count": item["case_count"],
                "needs_adjustment_count": item["needs_adjustment_count"],
                "ok_count": item["ok_count"],
                "average_score": (item["score_total"] / item["case_count"]) if item["case_count"] else 0.0,
                "top_issue": _top_counter_key(item["issues"]),
                "top_adjustment": _top_counter_key(item["suggested_adjustments"]),
                "top_priority": _top_counter_key(item["priority_counts"]),
                "target_parameters": _counter_keys(item["target_parameters"]),
            }
        )
    finalized.sort(key=lambda item: (-item["needs_adjustment_count"], -item["case_count"], item["dimension"]))
    return finalized


def _finalize_parameter_stats(stats: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    finalized: list[dict[str, Any]] = []
    for item in stats.values():
        directions = item["direction_counts"]
        finalized.append(
            {
                "parameter": item["parameter"],
                "case_count": item["case_count"],
                "increase_count": directions.get("increase", 0),
                "decrease_count": directions.get("decrease", 0),
                "keep_count": directions.get("keep", 0),
                "average_score": (item["score_total"] / item["case_count"]) if item["case_count"] else 0.0,
                "top_suggestion": _top_counter_key(item["suggestions"]),
                "top_priority": _top_counter_key(item["priorities"]),
            }
        )
    finalized.sort(key=lambda item: (-item["case_count"], item["parameter"]))
    return finalized


def _top_counter_key(counter: Counter[str]) -> str:
    if not counter:
        return ""
    return counter.most_common(1)[0][0]


def _counter_keys(counter: Counter[str]) -> list[str]:
    return [key for key, _ in counter.most_common()]


if __name__ == "__main__":
    raise SystemExit(main())
