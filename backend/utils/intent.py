"""意图分类：推荐 / 对比 / 属性 / 口碑"""

import re

INTENT_RECOMMEND = "recommend"
INTENT_COMPARE = "compare"
INTENT_ATTRIBUTE = "attribute"
INTENT_REVIEW = "review"

_RECOMMEND_KW = [
    "推荐", "买什么", "哪款", "选", "推荐一款", "有什么", "求推荐",
    "性价比", "预算", "什么手机好", "入手", "选购", "挑",
]

_COMPARE_KW = [
    "对比", "vs", "哪个好", "区别", "不同", "与.*相比", "还是",
    "选哪个", "怎么选", "谁更好", "优劣", "优缺点.*对比",
    "哪.*更", "好还是", "还是.*好", "谁.*更好",
]

_ATTRIBUTE_KW = [
    "参数", "配置", "续航", "屏幕", "电池", "摄像头", "处理器",
    "内存", "存储", "尺寸", "重量", "支持.*吗", "有没有",
    "多少", "多大", "什么水平", "性能", "跑分",
]

_REVIEW_KW = [
    "口碑", "评价", "好用吗", "怎么样", "值得", "用户反馈",
    "体验", "优缺点", "好不好", "值得买", "质量", "感受",
    "测评", "使用感受",
]


def _match(query: str, keywords: list[str]) -> bool:
    q = query.lower()
    for kw in keywords:
        if re.search(kw, q):
            return True
    return False


def classify_intent(query: str) -> str:
    if _match(query, _COMPARE_KW):
        return INTENT_COMPARE
    if _match(query, _ATTRIBUTE_KW):
        return INTENT_ATTRIBUTE
    if _match(query, _REVIEW_KW):
        return INTENT_REVIEW
    if _match(query, _RECOMMEND_KW):
        return INTENT_RECOMMEND
    return INTENT_RECOMMEND
