import math

import numpy as np

from app.rag.embeddings import HashEmbeddingFunction


def cosine_similarity(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right, strict=True))


def test_embeddings_are_deterministic_and_normalized() -> None:
    embedding = HashEmbeddingFunction(dimensions=64)
    first, second = embedding(["incident response alert", "incident response alert"])
    assert np.allclose(first, second)
    assert math.isclose(sum(value * value for value in first), 1.0, rel_tol=1e-6)


def test_similar_text_has_higher_similarity() -> None:
    embedding = HashEmbeddingFunction(dimensions=128)
    query, related, unrelated = embedding(
        [
            "severity one production incident",
            "production incident severity one alert",
            "employee vacation reimbursement",
        ]
    )
    assert cosine_similarity(query, related) > cosine_similarity(query, unrelated)


def test_openai_config_reconstruction_uses_environment_key(monkeypatch) -> None:
    from pydantic import SecretStr

    from app.config import Settings
    from app.rag import embeddings

    seen = {}

    class FakeOpenAI:
        def __init__(self, *, api_key, model):
            seen.update(api_key=api_key, model=model)

    monkeypatch.setattr(
        embeddings, "get_settings", lambda: Settings(openai_api_key=SecretStr("test-secret"))
    )
    monkeypatch.setattr(embeddings, "OpenAIEmbeddings", FakeOpenAI)
    adapter = embeddings.OpenAIEmbeddingFunction.build_from_config({"model": "embedding-example"})
    assert seen == {"api_key": "test-secret", "model": "embedding-example"}
    assert adapter.get_config() == {"model": "embedding-example"}


def test_lexical_normalization_connects_remote_and_remotely() -> None:
    embedding = HashEmbeddingFunction()
    query, match, unrelated = embedding(
        ["How many remote days?", "Working remotely for three days", "Business travel receipts"]
    )
    assert cosine_similarity(query, match) > cosine_similarity(query, unrelated)
    assert embedding.get_config()["dimensions"] == 768
