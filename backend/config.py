from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # 飞书
    FEISHU_APP_ID: str = ""
    FEISHU_APP_SECRET: str = ""
    FEISHU_BITABLE_APP_TOKEN: str = ""
    FEISHU_BITABLE_TABLE_ID: str = ""

    # Dify
    DIFY_API_BASE_URL: str = "https://api.dify.ai/v1"
    DIFY_API_KEY: str = ""
    DIFY_DATASET_ID: str = ""
    DIFY_DOCUMENT_ID: str = ""

    # 应用
    CORS_ORIGINS: str = "*"
    REVIEWER_NAME: str = "管理员"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
