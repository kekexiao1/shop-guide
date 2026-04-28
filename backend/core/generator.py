import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.models.llm import LLMService
from backend.utils.prompt import get_system_prompt, build_user_prompt
from backend.utils.intent import classify_intent, INTENT_RECOMMEND


def extract_citations(text: str) -> list[str]:
    return list(set(re.findall(r"\[\d+\]", text)))


def strip_thinking(text: str) -> str:
    for marker in ("📸", "⚖️", "🔍", "🗣️", "🔍", "🤔"):
        idx = text.find(marker)
        if idx != -1:
            return text[idx:]
    return text


class AnswerGenerator:
    def __init__(self):
        self.llm = LLMService()

    def generate(
        self,
        query: str,
        products: list,
        history: str = "",
        intent: str = None,
    ) -> dict:
        intent = intent or classify_intent(query)
        system_prompt = get_system_prompt(intent)
        user_prompt = build_user_prompt(query, products, history)
        answer = self.llm.generate(
            system=system_prompt,
            user=user_prompt,
        )
        answer = strip_thinking(answer)
        citations = extract_citations(answer)
        return {
            "answer": answer,
            "citations": citations,
            "model": self.llm.model,
            "intent": intent,
        }

    def generate_stream(
        self,
        query: str,
        products: list,
        history: str = "",
        intent: str = None,
    ):
        intent = intent or classify_intent(query)
        system_prompt = get_system_prompt(intent)
        user_prompt = build_user_prompt(query, products, history)
        buffer = ""
        found_start = False
        for token in self.llm.generate_stream(
            system=system_prompt,
            user=user_prompt,
        ):
            if found_start:
                yield token
            else:
                buffer += token
                for marker in ("📸", "⚖️", "🔍", "🗣️"):
                    if marker in buffer:
                        found_start = True
                        stripped = strip_thinking(buffer)
                        if stripped:
                            yield stripped
                        break
