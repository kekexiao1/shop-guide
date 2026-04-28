import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from openai import OpenAI, APIError, APITimeoutError, AuthenticationError
from backend.config import settings


class LLMService:
    def __init__(self):
        kwargs = {"api_key": settings.llm_api_key, "base_url": settings.llm_base_url}
        self.client = OpenAI(**kwargs)
        self.model = settings.llm_model

    def generate(
        self,
        system: str,
        user: str,
        temperature: float = 0.3,
        max_tokens: int = 3000,
    ) -> str:
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return resp.choices[0].message.content
        except AuthenticationError:
            raise RuntimeError(
                "API Key 认证失败，请检查 .env 中 LLM_API_KEY 是否正确"
            )
        except APITimeoutError:
            raise RuntimeError("API 请求超时，请检查网络连接")
        except APIError as e:
            raise RuntimeError(f"API 调用失败: {e}")

    def generate_stream(
        self,
        system: str,
        user: str,
        temperature: float = 0.3,
        max_tokens: int = 3000,
    ):
        try:
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )
            for chunk in stream:
                content = chunk.choices[0].delta.content
                if content:
                    yield content
        except AuthenticationError:
            raise RuntimeError(
                "API Key 认证失败，请检查 .env 中 LLM_API_KEY 是否正确"
            )
        except APITimeoutError:
            raise RuntimeError("API 请求超时，请检查网络连接")
        except APIError as e:
            raise RuntimeError(f"API 调用失败: {e}")


