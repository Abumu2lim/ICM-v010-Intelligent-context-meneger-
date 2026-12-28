import numpy as np


class EmbeddingProvider:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self._model = None

    def _load(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise RuntimeError(
                    "Install semantic dependencies: pip install -e '.[semantic]'"
                ) from exc
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def encode(self, text: str) -> list[float]:
        vector = self._load().encode(text, normalize_embeddings=True)
        return np.asarray(vector, dtype=np.float32).tolist()

    @staticmethod
    def cosine(a: list[float], b: list[float]) -> float:
        av, bv = np.asarray(a, dtype=np.float32), np.asarray(b, dtype=np.float32)
        denom = float(np.linalg.norm(av) * np.linalg.norm(bv))
        return float(np.dot(av, bv) / denom) if denom else 0.0
