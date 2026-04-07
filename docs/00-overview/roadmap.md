# Roadmap

## Current State

- Python package skeleton: done
- Python high-score chunk `Chunker`: core done
- Python `Reranker`: core done
- Python `Compressor`: core path done
- Python `EvidenceAssembler`: done
- Python demo pipeline: done
- Retrieval post-processing pipeline: done
- Compressed evidence output contract: done
- Strict mode / health check for rerank integration: done
- Token stats and benchmark reports: done
- Real rerank REST integration and comparison CLI: done

## Next Work

- Finish and stabilize the core path
- Optional Small-LLM extractive compression path
- Production routing between the core path and the optional small-LLM enhancement path
- Passage-first production pipeline alignment
- Chinese enterprise evaluation sets
- upstream retrieval recall path
- CI / release automation
- richer observability and telemetry

## Later

- more adapters
- reproducible integration examples
- expanded benchmark suite
- packaging and release polish

## v1.0

- stable API
- docs
- examples
- benchmark suite
- Python-first developer experience
- main production path aligned with `Chunk Re-rank -> In-Chunk Structured Passage Split -> Passage Re-rank -> Neighbor Expansion -> downstream answer layer`
- optional small-LLM enhancement path for evidence assembly remains available after the core path is stable
