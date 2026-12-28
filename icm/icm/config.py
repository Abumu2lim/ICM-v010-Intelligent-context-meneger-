from dataclasses import dataclass
import os


@dataclass(slots=True)
class Settings:
    db_path: str = os.getenv("ICM_DB_PATH", "./data/icm.sqlite3")
    lm_studio_base_url: str = os.getenv(
        "ICM_LM_STUDIO_BASE_URL", "http://localhost:1234/v1"
    )
    lm_studio_model: str = os.getenv("ICM_LM_STUDIO_MODEL", "local-model")
    context_limit: int = int(os.getenv("ICM_CONTEXT_LIMIT", "86272"))
    warning_ratio: float = float(os.getenv("ICM_WARNING_RATIO", "0.65"))
    compression_ratio: float = float(os.getenv("ICM_COMPRESSION_RATIO", "0.75"))
    emergency_ratio: float = float(os.getenv("ICM_EMERGENCY_RATIO", "0.90"))
    embedding_model: str = os.getenv(
        "ICM_EMBEDDING_MODEL",
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    )
