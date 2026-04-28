import sys, os, atexit
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, PROJECT_ROOT)

from qdrant_client import QdrantClient
from backend.config import settings


COLLECTION_NAME = "product_kb"


class VectorStore:
    def __init__(self):
        local_path = os.path.join(PROJECT_ROOT, "qdrant_data")
        if os.path.isdir(local_path):
            self.client = QdrantClient(path=local_path)
            self._verify_collection()
        else:
            self.client = QdrantClient(
                host=settings.qdrant_host,
                port=settings.qdrant_port,
            )
            self._verify_collection()
        atexit.register(self.client.close)

    def _verify_collection(self):
        names = [c.name for c in self.client.get_collections().collections]
        if COLLECTION_NAME not in names:
            raise RuntimeError(
                f"Qdrant 集合 {COLLECTION_NAME} 不存在，请先运行 data_pipeline/embed_and_index.py"
            )

    def search(self, query_vector: list, top_k: int = 10) -> list[dict]:
        results = self.client.query_points(
            collection_name=COLLECTION_NAME,
            query=query_vector,
            limit=top_k,
            with_payload=True,
        )
        formatted = []
        for p in results.points:
            formatted.append({
                "sku_id": p.payload.get("sku_id", ""),
                "chunk_type": p.payload.get("chunk_type", ""),
                "content": p.payload.get("content", ""),
                "score": round(p.score, 4),
                "price": p.payload.get("price", 0.0),
                "brand": p.payload.get("brand", ""),
            })
        return formatted


if __name__ == "__main__":
    from backend.models.embedding import EmbeddingModel

    embedder = EmbeddingModel()
    store = VectorStore()

    query = "拍照好的手机"
    vec = embedder.encode(query)
    results = store.search(vec, top_k=5)

    print(f"查询: {query}\n")
    print(f"{'score':<8} {'brand':<8} {'type':<8} content")
    print("-" * 60)
    for r in results:
        print(f"{r['score']:<8.4f} {r['brand']:<8} {r['chunk_type']:<8} {r['content'][:50]}")

    print(f"\ntop_k 验证: 返回 {len(results)} 条 (请求 5)")
