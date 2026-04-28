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


if __name__ == "__main__":
    model = EmbeddingModel()

    texts = ["苹果手机", "iPhone", "洗发水", "宏观经济", "量子物理"]
    vecs = {t: model.encode(t) for t in texts}

    sim_12 = float(np.dot(vecs["苹果手机"], vecs["iPhone"]))
    sim_13 = float(np.dot(vecs["苹果手机"], vecs["洗发水"]))
    sim_14 = float(np.dot(vecs["苹果手机"], vecs["宏观经济"]))

    print(f"「苹果手机」vs「iPhone」    余弦相似度: {sim_12:.4f}  (应 > 0.7)")
    print(f"「苹果手机」vs「洗发水」    余弦相似度: {sim_13:.4f}  (应 < 0.3)")
    print(f"「苹果手机」vs「宏观经济」  余弦相似度: {sim_14:.4f}  (明显更低)")

    t0 = time.time()
    batch_texts = [f"测试文本{i}" for i in range(10)]
    batch_vecs = model.encode_batch(batch_texts)
    elapsed = time.time() - t0
    print(f"\n批量编码 10 条耗时: {elapsed:.3f}s  (应 < 5s)")
    print(f"向量维度: {len(batch_vecs[0])}  (应为 1024)")
