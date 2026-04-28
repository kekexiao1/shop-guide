import time, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import numpy as np
from sentence_transformers import SentenceTransformer
from backend.config import settings


class EmbeddingModel:
    def __init__(self, model_path: str = None):
        path = model_path or settings.embedding_model_path
        self.model = SentenceTransformer(path)

    def encode(self, text: str) -> list[float]:
        vec = self.model.encode(text, normalize_embeddings=True)
        return vec.tolist()

    def encode_batch(self, texts: list[str]) -> list[list[float]]:
        vecs = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return [v.tolist() for v in vecs]



