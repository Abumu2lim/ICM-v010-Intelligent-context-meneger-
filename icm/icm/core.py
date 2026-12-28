from .config import Settings
from .storage import SQLiteStore
from .tokenizer import TokenCounter
from .embeddings import EmbeddingProvider
from .memory import MemoryEngine
from .compression import ExtractiveCompressor
from .context import ContextBuilder


class ICM:
    def __init__(self, db_path: str | None = None, settings: Settings | None = None,
                 enable_embeddings: bool = True):
        self.settings = settings or Settings()
        if db_path:
            self.settings.db_path = db_path
        self.store = SQLiteStore(self.settings.db_path)
        self.counter = TokenCounter()
        self.embeddings = (
            EmbeddingProvider(self.settings.embedding_model) if enable_embeddings else None
        )
        self.memory = MemoryEngine(self.store, self.embeddings)
        self.compressor = ExtractiveCompressor(self.counter)
        self.context = ContextBuilder(self.counter, self.memory, self.compressor)

    def add_memory(self, content, category="general", importance=0.5, metadata=None):
        return self.memory.add(content, category, importance, metadata)

    def search_memory(self, query, limit=8, category=None):
        return self.memory.search(query, limit, category)

    def build_context(self, query, messages, token_budget=12000,
                      memory_limit=6, keep_recent=6):
        return self.context.build(
            query, messages, token_budget, memory_limit, keep_recent
        )

    def stats(self):
        return self.store.dashboard_stats()
