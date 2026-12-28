import json
import sqlite3
from pathlib import Path
from typing import Any


SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'general',
    importance REAL NOT NULL DEFAULT 0.5,
    embedding TEXT,
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_memories_category ON memories(category);
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL DEFAULT 'Untitled',
    summary TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    token_estimate INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id, id);
CREATE TABLE IF NOT EXISTS usage_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    memory_tokens INTEGER NOT NULL DEFAULT 0,
    compression_saved_tokens INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


class SQLiteStore:
    def __init__(self, path: str):
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript(SCHEMA)

    def connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA journal_mode = WAL")
        return db

    def insert_memory(
        self, content: str, category: str, importance: float,
        embedding: list[float] | None, metadata: dict[str, Any]
    ) -> int:
        with self.connect() as db:
            cur = db.execute(
                """INSERT INTO memories(content,category,importance,embedding,metadata)
                   VALUES(?,?,?,?,?)""",
                (content, category, importance,
                 json.dumps(embedding) if embedding is not None else None,
                 json.dumps(metadata, ensure_ascii=False)),
            )
            return int(cur.lastrowid)

    def all_memories(self) -> list[sqlite3.Row]:
        with self.connect() as db:
            return db.execute("SELECT * FROM memories ORDER BY id DESC").fetchall()

    def get_memory(self, memory_id: int):
        with self.connect() as db:
            return db.execute("SELECT * FROM memories WHERE id=?", (memory_id,)).fetchone()

    def delete_memory(self, memory_id: int) -> bool:
        with self.connect() as db:
            cur = db.execute("DELETE FROM memories WHERE id=?", (memory_id,))
            return cur.rowcount > 0

    def create_conversation(self, title: str) -> int:
        with self.connect() as db:
            cur = db.execute("INSERT INTO conversations(title) VALUES(?)", (title,))
            return int(cur.lastrowid)

    def add_message(self, conversation_id: int, role: str, content: str, tokens: int):
        with self.connect() as db:
            db.execute(
                "INSERT INTO messages(conversation_id,role,content,token_estimate) VALUES(?,?,?,?)",
                (conversation_id, role, content, tokens),
            )
            db.execute(
                "UPDATE conversations SET updated_at=CURRENT_TIMESTAMP WHERE id=?",
                (conversation_id,),
            )

    def get_messages(self, conversation_id: int):
        with self.connect() as db:
            return db.execute(
                "SELECT role,content,token_estimate FROM messages WHERE conversation_id=? ORDER BY id",
                (conversation_id,),
            ).fetchall()

    def dashboard_stats(self) -> dict[str, int]:
        with self.connect() as db:
            memories = db.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
            conversations = db.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
            messages = db.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
            return {
                "memories": memories,
                "conversations": conversations,
                "messages": messages,
            }
