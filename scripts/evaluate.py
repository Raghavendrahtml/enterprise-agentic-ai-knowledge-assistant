"""Reproducible offline retrieval benchmark on a synthetic, isolated corpus."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import NAMESPACE_URL, uuid5

from app.config import Settings
from app.rag.chunking import chunk_text
from app.rag.vector_store import VectorStore
from app.schemas import AccessLevel, UserRole

# Expected document source, not a generated answer quality label.
CASES = [
    ("How quickly must a severity-one alert be acknowledged?", "incident_response"),
    ("When should the incident owner schedule a post-incident review?", "incident_response"),
    ("How many remote days are allowed each week?", "remote_work_policy"),
    ("What are the core collaboration hours for remote work?", "remote_work_policy"),
    ("Who can read restricted information?", "security_policy"),
    ("How is enterprise information classified?", "security_policy"),
    ("What training must a new employee complete before requesting access?", "employee_onboarding"),
    ("When should a new hire enroll in multi-factor authentication?", "employee_onboarding"),
    ("When must a business travel reimbursement request be submitted?", "travel_expenses"),
    ("What receipts are required for expenses?", "travel_expenses"),
    ("What approvals and regression tests must a production release have?", "release_process"),
    ("When should the release owner initiate a rollback?", "release_process"),
    ("Where should an employee report a broken company device?", "it_support"),
    ("What should I do when my company device is lost?", "it_support"),
    ("How long are restricted operational records retained after closure?", "data_retention"),
    ("What happens when a legal hold suspends deletion?", "data_retention"),
]


def main() -> None:
    dataset = Path(__file__).resolve().parents[1] / "app" / "static" / "samples.json"
    samples = json.loads(dataset.read_text(encoding="utf-8"))
    with TemporaryDirectory(prefix="rag-evaluation-") as temp:
        settings = Settings(
            app_env="development",
            chroma_path=Path(temp),
            embedding_provider="hash",
            llm_provider="mock",
            chroma_collection="evaluation",
            top_k=4,
        )
        store = VectorStore(settings)
        for sample in samples:
            chunks = chunk_text(sample["content"], settings.chunk_size, settings.chunk_overlap)
            store.add_chunks(
                document_id=uuid5(NAMESPACE_URL, sample["source"]),
                title=sample["title"],
                source=sample["source"],
                access_level=AccessLevel(sample["access_level"]),
                tags=sample["tags"],
                chunks=[chunk.text for chunk in chunks],
            )

        hits = 0
        reciprocal_rank = 0.0
        first_hits = 0
        for question, expected in CASES:
            results = store.query(question, UserRole.ADMIN, settings.top_k)
            source = f"sample:{expected}.txt"
            rank = next((i for i, chunk in enumerate(results, 1) if chunk.source == source), None)
            hits += rank is not None
            first_hits += rank == 1
            reciprocal_rank += 0.0 if rank is None else 1.0 / rank
            print(f"{'HIT' if rank else 'MISS'} rank={rank}: {question}")

        forbidden = 0
        for role, levels in [
            (UserRole.VIEWER, {AccessLevel.PUBLIC}),
            (UserRole.ANALYST, {AccessLevel.PUBLIC, AccessLevel.INTERNAL}),
        ]:
            for question, _ in CASES:
                forbidden += sum(
                    chunk.access_level not in levels for chunk in store.query(question, role, 4)
                )
        report = {
            "documents": len(samples),
            "questions": len(CASES),
            "top_k": settings.top_k,
            "hit_rate_at_4": round(hits / len(CASES), 3),
            "hit_rate_at_1": round(first_hits / len(CASES), 3),
            "mean_reciprocal_rank_at_4": round(reciprocal_rank / len(CASES), 3),
            "forbidden_chunk_count": forbidden,
            "note": "Synthetic retrieval-only benchmark; not an answer-accuracy measurement.",
        }
        print(json.dumps(report, indent=2))
        if forbidden:
            raise SystemExit("Access filtering failure")


if __name__ == "__main__":
    main()
