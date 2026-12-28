from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class MemoryRecord:
    id: int
    content: str
    category: str
    importance: float
    created_at: str
    metadata: dict[str, Any] = field(default_factory=dict)
    score: float | None = None


@dataclass(slots=True)
class ContextResult:
    messages: list[dict[str, str]]
    text: str
    estimated_tokens: int
    memory_ids: list[int]
    compression_applied: bool
    warnings: list[str] = field(default_factory=list)
