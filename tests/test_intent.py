"""意图分类器单元测试"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.utils.intent import (
    classify_intent,
    INTENT_RECOMMEND,
    INTENT_COMPARE,
    INTENT_ATTRIBUTE,
    INTENT_REVIEW,
)


class TestIntentClassifier:

    def test_recommend(self):
        queries = [
            "推荐一款拍照好的手机",
            "3000元左右的手机推荐",
            "有什么性价比高的笔记本电脑",
            "帮我推荐一款平板",
            "1000元以下耳机推荐",
            "买什么手机好",
            "新年换什么手机划算",
        ]
        for q in queries:
            assert classify_intent(q) == INTENT_RECOMMEND, f"'{q}' 应识别为 recommend"

    def test_compare(self):
        queries = [
            "iPhone 15 和小米 14 拍照哪个好",
            "vivo X100 对比 iQOO Z9",
            "这两款有什么区别",
            "选哪个比较好",
            "谁拍照更好",
            "选A还是选B",
        ]
        for q in queries:
            assert classify_intent(q) == INTENT_COMPARE, f"'{q}' 应识别为 compare"

    def test_attribute(self):
        queries = [
            "小米14的续航怎么样",
            "iPhone 15屏幕多大",
            "这个配置是什么水平",
            "有没有512GB的版本",
            "支持5G吗",
        ]
        for q in queries:
            assert classify_intent(q) == INTENT_ATTRIBUTE, f"'{q}' 应识别为 attribute"

    def test_review(self):
        queries = [
            "这款手机口碑好吗",
            "用户评价怎么样",
            "值得买吗",
            "使用感受如何",
            "质量好不好",
        ]
        for q in queries:
            assert classify_intent(q) == INTENT_REVIEW, f"'{q}' 应识别为 review"

    def test_default_recommend(self):
        assert classify_intent("在吗") == INTENT_RECOMMEND
        assert classify_intent("你好") == INTENT_RECOMMEND
        assert classify_intent("") == INTENT_RECOMMEND

    def test_priority_compare_over_attribute(self):
        assert classify_intent("iPhone 15 和小米 14 拍照哪个好") == INTENT_COMPARE

    def test_priority_attribute_over_review(self):
        assert classify_intent("小米14的续航怎么样") == INTENT_ATTRIBUTE

    def test_all_intents(self):
        tests = {
            "推荐一款手机": INTENT_RECOMMEND,
            "iPhone 15 和 小米14 哪个更好": INTENT_COMPARE,
            "这个电池多少毫安": INTENT_ATTRIBUTE,
            "用户口碑怎么样": INTENT_REVIEW,
        }
        for query, expected in tests.items():
            assert classify_intent(query) == expected, f"'{query}'"
