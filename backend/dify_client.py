from abc import ABC, abstractmethod
from typing import Optional
import httpx

from config import get_settings


class KnowledgeBaseClient(ABC):
    @abstractmethod
    async def add_qa_pair(self, question: str, answer: str) -> str:
        """写入问答对到知识库，返回文档 ID"""
        ...


class DifyClient(KnowledgeBaseClient):
    def __init__(self):
        self._http = httpx.AsyncClient(timeout=30)

    async def add_qa_pair(self, question: str, answer: str) -> str:
        settings = get_settings()
        url = (
            f"{settings.DIFY_API_BASE_URL}/datasets/{settings.DIFY_DATASET_ID}"
            f"/documents/{settings.DIFY_DOCUMENT_ID}/segments"
        )
        headers = {"Authorization": f"Bearer {settings.DIFY_API_KEY}"}
        payload = {
            "segments": [
                {
                    "content": f"问题：{question}\n\n答案：{answer}",
                    "keywords": [],
                }
            ]
        }
        try:
            resp = await self._http.post(url, headers=headers, json=payload)
        except httpx.HTTPError as e:
            raise RuntimeError(f"Dify 服务连接失败: {e}") from e
        if resp.status_code != 200:
            raise RuntimeError(
                f"Dify 写入失败 (HTTP {resp.status_code}): {resp.text}"
            )
        data = resp.json()
        segments = data.get("data", [])
        return segments[0]["id"] if segments else ""


class NoopClient(KnowledgeBaseClient):
    """占位客户端，Dify 未配置时使用"""

    async def add_qa_pair(self, question: str, answer: str) -> str:
        return "noop-placeholder"


def get_kb_client() -> KnowledgeBaseClient:
    settings = get_settings()
    if settings.DIFY_API_KEY and settings.DIFY_DATASET_ID and settings.DIFY_DOCUMENT_ID:
        return DifyClient()
    return NoopClient()
