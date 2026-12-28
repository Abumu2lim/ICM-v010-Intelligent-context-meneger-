import json
from .embeddings import EmbeddingProvider
from .models import MemoryRecord
from .storage import SQLiteStore


class MemoryEngine:
    def __init__(self, store: SQLiteStore, embeddings: EmbeddingProvider | None):
        self.store = store
        self.embeddings = embeddings

    def add(self, content: str, category="general", importance=0.5, metadata=None) -> int:
        if not content.strip():
            raise ValueError("Memory content cannot be empty")
        importance = max(0.0, min(1.0, float(importance)))
        vector = self.embeddings.encode(content) if self.embeddings else None
        return self.store.insert_memory(
            content, category, importance, vector, metadata or {}
        )

    def search(self, query: str, limit=8, category: str | None = None):
        query_vector = self.embeddings.encode(query) if self.embeddings else None
        rows = self.store.all_memories()
        candidates = []
        for row in rows:
            if category and row["category"] != category:
                continue
            score = 0.0
            if query_vector and row["embedding"]:
                stored = json.loads(row["embedding"])
                score = self.embeddings.cosine(query_vector, stored)
            else:
                # Lightweight lexical fallback if embeddings are unavailable.
                q = set(query.lower().split())
                words = set(row["content"].lower().split())
                score = len(q & words) / max(1, len(q))
            # Small importance prior; similarity remains dominant.
            score = 0.90 * score + 0.10 * float(row["importance"])
            candidates.append((score, row))
        candidates.sort(key=lambda item: item[0], reverse=True)
        return [
            MemoryRecord(
                id=row["id"], content=row["content"], category=row["category"],
                importance=row["importance"], created_at=row["created_at"],
                metadata=json.loads(row["metadata"]), score=score,
            )
            for score, row in candidates[:limit]
        ]
