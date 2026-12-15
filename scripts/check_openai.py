"""Opt-in paid provider sanity check using only fictional text, never user documents."""

import argparse
import os
from uuid import uuid4

from app.config import Settings
from app.rag.embeddings import build_embedding_function
from app.rag.vector_store import RetrievedChunk
from app.schemas import AccessLevel
from app.services.llm import build_llm


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-paid-api", action="store_true")
    args = parser.parse_args()
    if not args.allow_paid_api:
        parser.error("Pass --allow-paid-api explicitly to authorize paid provider requests")
    if not os.getenv("OPENAI_API_KEY"):
        parser.error("Set OPENAI_API_KEY securely in your shell environment (never commit it)")
    settings = Settings(llm_provider="openai", embedding_provider="openai", _env_file=None)
    text = "Fictional demo policy: employees may work remotely up to three days per week."
    embeddings = build_embedding_function(settings)([text])
    assert len(embeddings) == 1 and len(embeddings[0]) > 0
    chunk = RetrievedChunk(
        chunk_id="synthetic-check",
        document_id=uuid4(),
        title="Fictional Remote Work Policy",
        source="synthetic:provider-check",
        access_level=AccessLevel.PUBLIC,
        text=text,
        score=1.0,
        metadata={},
    )
    answer = build_llm(settings).generate(
        "How many days per week may employees work remotely?", [chunk], []
    )
    print("Provider embedding dimensions:", len(embeddings[0]))
    print("Provider answer:", answer)
    assert ("three" in answer.lower() or "3" in answer) and "[1]" in answer
    print("Live provider smoke passed on one fictional example.")


if __name__ == "__main__":
    main()
