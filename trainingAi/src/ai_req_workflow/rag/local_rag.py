from dataclasses import dataclass
from pathlib import Path
import hashlib
import math
import re


@dataclass(frozen=True)
class RetrievedChunk:
    source: str
    text: str
    score: float


def _hash_embedding(text: str, dimensions: int = 128) -> list[float]:
    vector = [0.0] * dimensions
    for token in re.findall(r"[a-zA-Z0-9_]+", text.lower()):
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:2], "big") % dimensions
        sign = 1.0 if digest[2] % 2 == 0 else -1.0
        vector[index] += sign
    norm = math.sqrt(sum(value * value for value in vector))
    return [value / norm for value in vector] if norm else vector


def _cosine(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right))


class LocalRAG:
    """Small local RAG using ChromaDB when available, otherwise JSON-like memory."""

    def __init__(self, knowledge_dir: Path, chroma_dir: Path):
        self.knowledge_dir = knowledge_dir.resolve()
        self.chroma_dir = chroma_dir.resolve()
        self._documents: list[tuple[str, str, list[float]]] = []
        self._collection = None
        self._load()

    def _load(self) -> None:
        if not self.knowledge_dir.exists():
            return
        documents = []
        for path in sorted(self.knowledge_dir.rglob("*")):
            if path.is_file() and path.suffix.lower() in {".md", ".txt"}:
                text = path.read_text(encoding="utf-8")
                relative = path.relative_to(self.knowledge_dir).as_posix()
                documents.append((relative, text, _hash_embedding(text)))
        self._documents = documents
        try:
            import chromadb

            client = chromadb.PersistentClient(path=str(self.chroma_dir))
            collection = client.get_or_create_collection("knowledge")
            if collection.count() != len(documents):
                collection.delete(where={}) if collection.count() else None
                collection.add(
                    ids=[f"doc-{index}" for index in range(len(documents))],
                    embeddings=[embedding for _, _, embedding in documents],
                    documents=[text for _, text, _ in documents],
                    metadatas=[{"source": source} for source, _, _ in documents],
                )
            self._collection = collection
        except ImportError:
            self._collection = None

    def retrieve(self, query: str, top_k: int = 3, min_score: float = 0.12) -> list[RetrievedChunk]:
        query_embedding = _hash_embedding(query)
        if self._collection is not None:
            result = self._collection.query(
                query_embeddings=[query_embedding],
                n_results=min(top_k, max(1, self._collection.count())),
                include=["documents", "metadatas", "distances"],
            )
            chunks = []
            for doc, metadata, distance in zip(
                result["documents"][0],
                result["metadatas"][0],
                result["distances"][0],
            ):
                score = 1.0 - float(distance)
                if score >= min_score:
                    chunks.append(RetrievedChunk(metadata["source"], doc, score))
            return chunks

        scored = [
            (source, text, _cosine(query_embedding, embedding))
            for source, text, embedding in self._documents
        ]
        scored.sort(key=lambda item: item[2], reverse=True)
        return [
            RetrievedChunk(source, text, score)
            for source, text, score in scored[:top_k]
            if score >= min_score
        ]

