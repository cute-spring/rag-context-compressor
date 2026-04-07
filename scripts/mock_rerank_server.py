#!/usr/bin/env python3
"""Minimal local rerank server for CI and report generation."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


_TOKEN_PATTERN = re.compile(r"[A-Za-z0-9]+|[\u4e00-\u9fff]")


def _tokenize(text: str) -> set[str]:
    return {token.lower() for token in _TOKEN_PATTERN.findall(text)}


def _score(query: str, document: str, index: int) -> float:
    query_tokens = _tokenize(query)
    document_tokens = _tokenize(document)
    overlap = len(query_tokens & document_tokens)
    length_penalty = min(len(document_tokens), 200) / 1000.0
    return float(overlap * 10 - length_penalty - index * 0.001)


def _rank(query: str, documents: list[str]) -> list[dict[str, Any]]:
    scored = []
    for index, document in enumerate(documents):
        scored.append((index, _score(query, document, index)))
    scored.sort(key=lambda item: item[1], reverse=True)
    return [{"index": index, "relevance_score": score} for index, score in scored]


@dataclass
class _RequestPayload:
    query: str
    documents: list[str]


class _Handler(BaseHTTPRequestHandler):
    def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:  # noqa: N802
        if self.path.rstrip("/") != "/rerank":
            self._send_json({"error": "not found"}, status=404)
            return

        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length).decode("utf-8")
        try:
            body = json.loads(raw_body or "{}")
            payload = _RequestPayload(
                query=str(body.get("query", "")),
                documents=[str(document) for document in body.get("documents", [])],
            )
        except Exception as exc:  # pragma: no cover - defensive
            self._send_json({"error": f"invalid request: {exc}"}, status=400)
            return

        results = _rank(payload.query, payload.documents)
        response = {
            "model": "mock-reranker",
            "object": "list",
            "usage": {
                "prompt_tokens": sum(len(_tokenize(payload.query)) + len(_tokenize(document)) for document in payload.documents),
                "total_tokens": sum(len(_tokenize(payload.query)) + len(_tokenize(document)) for document in payload.documents),
            },
            "results": results,
        }
        self._send_json(response)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A003
        return


def main() -> int:
    parser = argparse.ArgumentParser(prog="mock-rerank-server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8009)
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), _Handler)
    print(f"mock rerank server listening on http://{args.host}:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
