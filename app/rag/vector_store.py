from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Any
from uuid import UUID

import chromadb
from chromadb.api.models.Collection import Collection
from chromadb.config import Settings as ChromaSettings

from app.config import Settings
from app.rag.embeddings import build_embedding_function
from app.schemas import AccessLevel, UserRole
from app.security import ROLE_ACCESS


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    document_id: UUID
    title: str
    source: str
    access_level: AccessLevel
    text: str
    score: float
    metadata: dict[str, Any]


@dataclass(frozen=True)
class KnowledgeSource:
    document_id: UUID
    title: str
    source: str
    access_level: AccessLevel


class VectorStore:
    def __init__(self, settings: Settings) -> None:
        Path(settings.chroma_path).mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=str(settings.chroma_path),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        model = (
            "hash-v1" if settings.embedding_provider == "hash" else settings.openai_embedding_model
        )
        suffix = sha256(f"{settings.embedding_provider}:{model}".encode()).hexdigest()[:12]
        self.collection: Collection = self.client.get_or_create_collection(
            name=f"{settings.chroma_collection}_{suffix}",
            embedding_function=build_embedding_function(settings),
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(
        self,
        *,
        document_id: UUID,
        title: str,
        source: str,
        access_level: AccessLevel,
        tags: list[str],
        chunks: list[str],
    ) -> None:
        ids = [f"{document_id}:{index}" for index in range(len(chunks))]
        metadata = [
            {
                "document_id": str(document_id),
                "title": title,
                "source": source,
                "access_level": access_level.value,
                "tags": ",".join(tags),
                "chunk_index": index,
            }
            for index in range(len(chunks))
        ]
        self.collection.upsert(ids=ids, documents=chunks, metadatas=metadata)

    def delete_document(self, document_id: UUID) -> None:
        self.collection.delete(where={"document_id": str(document_id)})

    def query(self, question: str, role: UserRole, top_k: int) -> list[RetrievedChunk]:
        allowed = [level.value for level in ROLE_ACCESS[role]]
        results = self.collection.query(
            query_texts=[question],
            n_results=max(top_k * 2, top_k),
            where={"access_level": {"$in": allowed}},
            include=["documents", "metadatas", "distances"],
        )

        documents = (results.get("documents") or [[]])[0]
        metadatas = (results.get("metadatas") or [[]])[0]
        distances = (results.get("distances") or [[]])[0]
        ids = (results.get("ids") or [[]])[0]

        chunks: list[RetrievedChunk] = []
        for chunk_id, text, metadata, distance in zip(
            ids, documents, metadatas, distances, strict=False
        ):
            similarity = max(0.0, min(1.0, 1.0 - float(distance)))
            chunks.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    document_id=UUID(str(metadata["document_id"])),
                    title=str(metadata["title"]),
                    source=str(metadata["source"]),
                    access_level=AccessLevel(str(metadata["access_level"])),
                    text=str(text),
                    score=similarity,
                    metadata=dict(metadata),
                )
            )
        return chunks[:top_k]

    def list_sources(self, role: UserRole) -> list[KnowledgeSource]:
        allowed = [level.value for level in ROLE_ACCESS[role]]
        results = self.collection.get(
            where={"access_level": {"$in": allowed}},
            include=["metadatas"],
        )
        unique: dict[str, KnowledgeSource] = {}
        for metadata in results.get("metadatas") or []:
            document_id = str(metadata["document_id"])
            unique[document_id] = KnowledgeSource(
                document_id=UUID(document_id),
                title=str(metadata["title"]),
                source=str(metadata["source"]),
                access_level=AccessLevel(str(metadata["access_level"])),
            )
        return sorted(unique.values(), key=lambda item: item.title.lower())

    def count(self) -> int:
        return self.collection.count()
