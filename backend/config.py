import os
from pydantic_settings import BaseSettings

_ENV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")


class Settings(BaseSettings):
    model_config = {"env_file": _ENV_PATH, "env_file_encoding": "utf-8"}

    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = "123456"
    mysql_db: str = "shopguide"

    qdrant_host: str = "localhost"
    qdrant_port: int = 6333

    redis_host: str = "localhost"
    redis_port: int = 6379

    llm_api_key: str = "sk-xxx"
    llm_model: str = "MiniMax-M2.7"
    llm_base_url: str = "https://api.minimaxi.com/v1"

    embedding_model_path: str = "D:\\my_models\\embeddings\\bge-large-zh-v1.5"


settings = Settings()

if __name__ == "__main__":
    for key, value in settings.model_dump().items():
        print(f"{key} = {value}")
