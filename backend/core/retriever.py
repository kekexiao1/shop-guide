import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.models.embedding import EmbeddingModel
from backend.models.vector_store import VectorStore
from backend.models.database import ProductDB


RRF_K = 60


class ProductRetriever:
    def __init__(self):
        self.embedder = EmbeddingModel()
        self.vector_store = VectorStore()
        self.product_db = ProductDB()

    def retrieve(self, query: str, top_k: int = 10) -> list[dict]:
        query_vec = self.embedder.encode(query)

        dense_results = self.vector_store.search(query_vec, top_k=50)
        sparse_results = self.product_db.search_by_keyword(query, limit=50)

        rrf_scores = {}
        for rank, item in enumerate(dense_results):
            rrf_scores[item["sku_id"]] = (
                rrf_scores.get(item["sku_id"], 0) + 1 / (RRF_K + rank + 1)
            )
        for rank, item in enumerate(sparse_results):
            rrf_scores[item["sku_id"]] = (
                rrf_scores.get(item["sku_id"], 0) + 1 / (RRF_K + rank + 1)
            )

        ranked = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)
        top_sku_ids = [sku_id for sku_id, _ in ranked[:top_k]]

        products = self.product_db.get_products_by_skus(top_sku_ids)
        product_map = {p["sku_id"]: p for p in products}

        result = []
        for sku_id in top_sku_ids:
            p = product_map.get(sku_id)
            if p:
                result.append({
                    "sku_id": sku_id,
                    "title": p["title"],
                    "price": float(p["price"]),
                    "brand": p["brand"],
                    "category": p["category"],
                    "params": p["params"],
                    "detail": p["detail"],
                    "match_score": round(rrf_scores[sku_id], 4),
                })
        return result



