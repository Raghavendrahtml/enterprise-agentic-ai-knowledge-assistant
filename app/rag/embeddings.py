import hashlib
import math
import re
from collections.abc import Sequence

from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
from langchain_openai import OpenAIEmbeddings

from app.config import Settings, get_settings


class HashEmbeddingFunction(EmbeddingFunction[Documents]):
    """Deterministic local embeddings for demos and offline development.

    The function uses feature hashing over lowercase word tokens. It avoids external
    model downloads while preserving lexical similarity for an end-to-end MVP.
    """

    def __init__(self, dimensions: int = 384) -> None:
        self.dimensions = dimensions

    @staticmethod
    def name() -> str:
        return "enterprise-hash-embedding-v1"

    def get_config(self) -> dict[str, int]:
        return {"dimensions": self.dimensions}

    @staticmethod
    def build_from_config(config: dict[str, int]) -> "HashEmbeddingFunction":
        return HashEmbeddingFunction(dimensions=int(config.get("dimensions", 384)))

    def __call__(self, input: Documents) -> Embeddings:  # noqa: A002
        return [self._embed(text) for text in input]

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = re.findall(r"[a-z0-9_]+", text.lower())
        for token in tokens:
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            value = int.from_bytes(digest, "big")
            index = value % self.dimensions
            sign = 1.0 if (value >> 8) % 2 == 0 else -1.0
            vector[index] += sign

        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector
        return [value / norm for value in vector]


class OpenAIEmbeddingFunction(EmbeddingFunction[Documents]):
    """Chroma-compatible adapter around LangChain OpenAI embeddings."""

    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model
        self.client = OpenAIEmbeddings(api_key=api_key, model=model)

    @staticmethod
    def name() -> str:
        return "enterprise-openai-embedding-v1"

    def get_config(self) -> dict[str, str]:
        return {"model": self.model}

    @staticmethod
    def build_from_config(
        config: dict[str, str],
    ) -> "OpenAIEmbeddingFunction":
        settings = get_settings()
        key = settings.openai_api_key
        if key is None:
            raise ValueError("OPENAI_API_KEY is required to restore this embedding configuration")
        return OpenAIEmbeddingFunction(key.get_secret_value(), config["model"])

    def __call__(self, input: Documents) -> Embeddings:  # noqa: A002
        return self.client.embed_documents(list(input))

    def embed_query(self, input: Documents) -> Embeddings:  # noqa: A002
        values: Sequence[str] = input
        return [self.client.embed_query(text) for text in values]


def build_embedding_function(settings: Settings) -> EmbeddingFunction[Documents]:
    provider = settings.embedding_provider.lower()
    if provider == "openai":
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when EMBEDDING_PROVIDER=openai")
        return OpenAIEmbeddingFunction(
            api_key=settings.openai_api_key.get_secret_value(),
            model=settings.openai_embedding_model,
        )
    return HashEmbeddingFunction()
