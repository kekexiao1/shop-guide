"""检索模块单元测试"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from unittest.mock import patch, MagicMock

from backend.core.retriever import ProductRetriever, RRF_K


class TestProductRetriever:

    def _make_dense_result(self, sku_id, chunk_type="title", content=""):
        return {
            "sku_id": sku_id,
            "chunk_type": chunk_type,
            "content": content or f"chunk of {sku_id}",
            "score": 0.9,
            "price": 3999.0,
            "brand": "小米",
        }

    def _make_sparse_result(self, sku_id, title="", price=3999):
        return {
            "sku_id": sku_id,
            "title": title or f"product {sku_id}",
            "category": "手机",
            "brand": "小米",
            "price": price,
            "params": "屏幕:6.1英寸",
            "detail": "detail text",
            "rating": 4.5,
        }

    @patch("backend.core.retriever.EmbeddingModel")
    @patch("backend.core.retriever.VectorStore")
    @patch("backend.core.retriever.ProductDB")
    def test_retrieve_rrf_fusion(self, mock_db, mock_vs, mock_emb):
        mock_emb.return_value.encode.return_value = [0.1] * 1024
        mock_vs.return_value.search.return_value = [
            self._make_dense_result("sku-1"),
            self._make_dense_result("sku-2"),
            self._make_dense_result("sku-3"),
        ]
        mock_db.return_value.search_by_keyword.return_value = [
            self._make_sparse_result("sku-1"),
            self._make_sparse_result("sku-3"),
        ]
        mock_db.return_value.get_products_by_skus.return_value = [
            self._make_sparse_result("sku-1", title="小米14 256GB", price=3999),
            self._make_sparse_result("sku-2", title="iPhone 15 128GB", price=5999),
            self._make_sparse_result("sku-3", title="vivo X100 256GB", price=3999),
        ]

        retriever = ProductRetriever()
        results = retriever.retrieve("拍照好的手机", top_k=3)

        assert len(results) <= 3
        assert results[0]["sku_id"] == "sku-1"
        assert "match_score" in results[0]
        assert "title" in results[0]
        assert "price" in results[0]
        assert results[0]["price"] == 3999.0

    @patch("backend.core.retriever.EmbeddingModel")
    @patch("backend.core.retriever.VectorStore")
    @patch("backend.core.retriever.ProductDB")
    def test_retrieve_empty(self, mock_db, mock_vs, mock_emb):
        mock_emb.return_value.encode.return_value = [0.1] * 1024
        mock_vs.return_value.search.return_value = []
        mock_db.return_value.search_by_keyword.return_value = []
        mock_db.return_value.get_products_by_skus.return_value = []

        retriever = ProductRetriever()
        results = retriever.retrieve("不存在的商品", top_k=10)

        assert results == []

    @patch("backend.core.retriever.EmbeddingModel")
    @patch("backend.core.retriever.VectorStore")
    @patch("backend.core.retriever.ProductDB")
    def test_top_k_respected(self, mock_db, mock_vs, mock_emb):
        mock_emb.return_value.encode.return_value = [0.1] * 1024
        mock_vs.return_value.search.return_value = [
            self._make_dense_result(f"sku-{i}") for i in range(20)
        ]
        mock_db.return_value.search_by_keyword.return_value = []
        mock_db.return_value.get_products_by_skus.side_effect = lambda ids: [
            self._make_sparse_result(sid, title=f"product {sid}") for sid in ids
        ]

        retriever = ProductRetriever()
        results = retriever.retrieve("测试", top_k=5)
        assert len(results) == 5

    @patch("backend.core.retriever.EmbeddingModel")
    @patch("backend.core.retriever.VectorStore")
    @patch("backend.core.retriever.ProductDB")
    def test_match_score_descending(self, mock_db, mock_vs, mock_emb):
        mock_emb.return_value.encode.return_value = [0.1] * 1024
        mock_vs.return_value.search.return_value = [
            self._make_dense_result(f"sku-{i}") for i in range(5)
        ]
        mock_db.return_value.search_by_keyword.return_value = []
        mock_db.return_value.get_products_by_skus.side_effect = lambda ids: [
            self._make_sparse_result(sid) for sid in ids
        ]

        retriever = ProductRetriever()
        results = retriever.retrieve("测试", top_k=5)

        scores = [r["match_score"] for r in results]
        assert scores == sorted(scores, reverse=True), "match_score 应降序排列"

    @patch("backend.core.retriever.EmbeddingModel")
    @patch("backend.core.retriever.VectorStore")
    @patch("backend.core.retriever.ProductDB")
    def test_retrieve_returns_required_fields(self, mock_db, mock_vs, mock_emb):
        mock_emb.return_value.encode.return_value = [0.1] * 1024
        mock_vs.return_value.search.return_value = [self._make_dense_result("sku-1")]
        mock_db.return_value.search_by_keyword.return_value = []
        mock_db.return_value.get_products_by_skus.return_value = [
            self._make_sparse_result("sku-1", title="测试商品", price=3999)
        ]

        retriever = ProductRetriever()
        results = retriever.retrieve("测试")

        r = results[0]
        required = ["sku_id", "title", "price", "brand", "category", "params", "detail", "match_score"]
        for field in required:
            assert field in r, f"缺少字段 {field}"
