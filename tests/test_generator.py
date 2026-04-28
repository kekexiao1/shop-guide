"""生成模块单元测试"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from unittest.mock import patch, MagicMock, PropertyMock

from backend.core.generator import extract_citations, strip_thinking
from backend.utils.intent import (
    INTENT_RECOMMEND, INTENT_COMPARE,
    INTENT_ATTRIBUTE, INTENT_REVIEW,
)

SAMPLE_PRODUCTS = [
    {
        "sku_id": "001", "title": "小米14 256GB", "price": 3999.0, "brand": "小米",
        "params": "屏幕:6.36英寸|CPU:骁龙8 Gen3|摄像头:5000万|电池:4610mAh",
        "detail": "小米14 旗舰手机",
    },
    {
        "sku_id": "002", "title": "iPhone 15 128GB", "price": 5999.0, "brand": "Apple",
        "params": "屏幕:6.1英寸|CPU:A16|摄像头:4800万|电池:3349mAh",
        "detail": "Apple iPhone 15",
    },
]


class TestExtractCitations:
    def test_extract(self):
        result = extract_citations("[1] 推荐小米14 [2] 推荐iPhone")
        assert "[1]" in result
        assert "[2]" in result

    def test_extract_duplicates(self):
        assert len(extract_citations("[1] test [1] test")) == 1

    def test_extract_none(self):
        assert extract_citations("没有引用") == []


class TestStripThinking:
    def test_strip_recommend(self):
        stripped = strip_thinking("分析思考...\n📸 **为您精选**")
        assert stripped.startswith("📸")

    def test_strip_compare(self):
        stripped = strip_thinking("分析思考...\n⚖️ **为您对比**")
        assert stripped.startswith("⚖️")

    def test_strip_no_marker(self):
        text = "这里没有任何标记"
        assert strip_thinking(text) == text

    def test_strip_review(self):
        assert strip_thinking("思考...🗣️ **口碑总结**").startswith("🗣️")

    def test_strip_attribute(self):
        assert strip_thinking("思考...🔍 **属性分析**").startswith("🔍")


class TestAnswerGenerator:

    @patch("backend.core.generator.LLMService")
    def test_generate_recommend(self, mock_llm_cls):
        mock_llm = MagicMock()
        mock_llm.generate.return_value = "📸 **为您精选** 推荐商品..."
        mock_llm.model = "TestModel"
        mock_llm_cls.return_value = mock_llm

        from backend.core.generator import AnswerGenerator
        generator = AnswerGenerator()
        result = generator.generate(
            "推荐一款手机", SAMPLE_PRODUCTS, intent=INTENT_RECOMMEND
        )

        assert result["intent"] == INTENT_RECOMMEND
        assert "📸" in result["answer"]
        assert result["model"] == "TestModel"

    @patch("backend.core.generator.LLMService")
    def test_generate_compare(self, mock_llm_cls):
        mock_llm = MagicMock()
        mock_llm.generate.return_value = "⚖️ **为您对比分析** 对比内容..."
        mock_llm.model = "TestModel"
        mock_llm_cls.return_value = mock_llm

        from backend.core.generator import AnswerGenerator
        generator = AnswerGenerator()
        result = generator.generate(
            "iPhone 15 和小米 14 哪个好", SAMPLE_PRODUCTS, intent=INTENT_COMPARE
        )
        assert result["intent"] == INTENT_COMPARE
        assert "⚖️" in result["answer"]

    @patch("backend.core.generator.LLMService")
    def test_generate_attribute(self, mock_llm_cls):
        mock_llm = MagicMock()
        mock_llm.generate.return_value = "🔍 **关于续航的分析** 详细..."
        mock_llm.model = "TestModel"
        mock_llm_cls.return_value = mock_llm

        from backend.core.generator import AnswerGenerator
        generator = AnswerGenerator()
        result = generator.generate(
            "续航怎么样", SAMPLE_PRODUCTS, intent=INTENT_ATTRIBUTE
        )
        assert result["intent"] == INTENT_ATTRIBUTE

    @patch("backend.core.generator.LLMService")
    def test_generate_review(self, mock_llm_cls):
        mock_llm = MagicMock()
        mock_llm.generate.return_value = "🗣️ **口碑总结** 用户反馈..."
        mock_llm.model = "TestModel"
        mock_llm_cls.return_value = mock_llm

        from backend.core.generator import AnswerGenerator
        generator = AnswerGenerator()
        result = generator.generate(
            "口碑好吗", SAMPLE_PRODUCTS, intent=INTENT_REVIEW
        )
        assert result["intent"] == INTENT_REVIEW

    @patch("backend.core.generator.LLMService")
    def test_generate_with_history(self, mock_llm_cls):
        mock_llm = MagicMock()
        mock_llm.generate.return_value = "📸 回答..."
        mock_llm.model = "TestModel"
        mock_llm_cls.return_value = mock_llm

        from backend.core.generator import AnswerGenerator
        generator = AnswerGenerator()
        history = "用户: 推荐手机\n助手: 好的，请问预算？"
        result = generator.generate(
            "3000元左右", SAMPLE_PRODUCTS, history=history, intent=INTENT_RECOMMEND
        )
        assert result["answer"] == "📸 回答..."

    @patch("backend.core.generator.LLMService")
    def test_generate_auto_intent(self, mock_llm_cls):
        mock_llm = MagicMock()
        mock_llm.generate.return_value = "📸 回答..."
        mock_llm.model = "TestModel"
        mock_llm_cls.return_value = mock_llm

        from backend.core.generator import AnswerGenerator
        generator = AnswerGenerator()
        result = generator.generate("推荐一款拍照好的手机", SAMPLE_PRODUCTS)
        assert result["intent"] == INTENT_RECOMMEND
