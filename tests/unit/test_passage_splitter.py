from rag_context_compressor.core.splitter import PassageSplitter
from rag_context_compressor.core.types import Chunk


def test_passage_splitter_splits_chunk_into_structured_passages():
    splitter = PassageSplitter()
    chunk = Chunk(
        chunk_id="chunk-1",
        doc_id="doc-1",
        title="Policy",
        text="Employees can apply. Contractors need approval.",
        metadata={},
    )

    passages = splitter.split([chunk])

    assert len(passages) == 2
    assert passages[0].passage_id == "chunk-1:p0"
    assert passages[1].text == "Contractors need approval."
