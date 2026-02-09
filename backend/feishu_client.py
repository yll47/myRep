import time
from typing import Optional
import httpx

from config import get_settings

FEISHU_BASE_URL = "https://open.feishu.cn/open-apis"


class FeishuClient:
    def __init__(self):
        self._tenant_token: str = ""
        self._token_expires_at: float = 0
        self._http = httpx.AsyncClient(timeout=30)

    async def _ensure_token(self):
        if self._tenant_token and time.time() < self._token_expires_at:
            return
        settings = get_settings()
        resp = await self._http.post(
            f"{FEISHU_BASE_URL}/auth/v3/tenant_access_token/internal",
            json={
                "app_id": settings.FEISHU_APP_ID,
                "app_secret": settings.FEISHU_APP_SECRET,
            },
        )
        data = resp.json()
        if data.get("code") != 0:
            raise RuntimeError(f"获取飞书 token 失败: {data}")
        self._tenant_token = data["tenant_access_token"]
        self._token_expires_at = time.time() + data.get("expire", 7200) - 300

    @property
    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self._tenant_token}"}

    def _table_url(self, suffix: str = "") -> str:
        s = get_settings()
        base = f"{FEISHU_BASE_URL}/bitable/v1/apps/{s.FEISHU_BITABLE_APP_TOKEN}/tables/{s.FEISHU_BITABLE_TABLE_ID}/records"
        return f"{base}{suffix}"

    def _parse_record(self, record: dict) -> dict:
        fields = record.get("fields", {})
        return {
            "record_id": record["record_id"],
            "question": self._text_val(fields.get("问题内容")),
            "ask_time": self._date_val(fields.get("提问时间")),
            "ask_user": self._text_val(fields.get("提问用户")),
            "source_channel": self._select_val(fields.get("来源渠道")),
            "status": self._select_val(fields.get("状态")) or "待审阅",
            "answer": self._text_val(fields.get("补充答案")),
            "review_time": self._date_val(fields.get("审阅时间")),
            "reviewer": self._text_val(fields.get("审阅人")),
            "reject_reason": self._select_val(fields.get("不采纳原因")),
            "remark": self._text_val(fields.get("备注")),
            "dify_doc_id": self._text_val(fields.get("Dify文档ID")),
        }

    @staticmethod
    def _text_val(v) -> str:
        if v is None:
            return ""
        if isinstance(v, list):
            return "".join(seg.get("text", "") for seg in v if isinstance(seg, dict))
        return str(v)

    @staticmethod
    def _select_val(v) -> str:
        if v is None:
            return ""
        if isinstance(v, dict):
            return v.get("value", "") or v.get("text", "")
        return str(v)

    @staticmethod
    def _date_val(v) -> Optional[str]:
        if v is None:
            return None
        if isinstance(v, (int, float)):
            return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(v / 1000))
        return str(v)

    async def list_records(
        self,
        status_filter: Optional[str] = None,
        search: Optional[str] = None,
        page_size: int = 20,
        page_token: Optional[str] = None,
    ) -> dict:
        await self._ensure_token()
        params: dict = {"page_size": min(page_size, 100)}
        if page_token:
            params["page_token"] = page_token

        filter_conditions = []
        if status_filter:
            if status_filter == "待审阅":
                filter_conditions.append(
                    'OR(CurrentValue.[状态] = "待审阅", CurrentValue.[状态] = "")'
                )
            else:
                filter_conditions.append(
                    f'CurrentValue.[状态] = "{status_filter}"'
                )
        if search:
            filter_conditions.append(
                f'CurrentValue.[问题内容].contains("{search}")'
            )
        if filter_conditions:
            params["filter"] = " AND ".join(filter_conditions)

        resp = await self._http.get(
            self._table_url(), headers=self._headers, params=params
        )
        data = resp.json()
        if data.get("code") != 0:
            raise RuntimeError(f"飞书列表查询失败: {data}")

        result_data = data.get("data", {})
        items = [self._parse_record(r) for r in result_data.get("items", [])]
        return {
            "items": items,
            "page_token": result_data.get("page_token"),
            "has_more": result_data.get("has_more", False),
            "total": result_data.get("total", len(items)),
        }

    async def get_record(self, record_id: str) -> dict:
        await self._ensure_token()
        resp = await self._http.get(
            self._table_url(f"/{record_id}"), headers=self._headers
        )
        data = resp.json()
        if data.get("code") != 0:
            raise RuntimeError(f"飞书记录查询失败: {data}")
        return self._parse_record(data["data"]["record"])

    async def update_record(self, record_id: str, fields: dict) -> dict:
        await self._ensure_token()
        resp = await self._http.put(
            self._table_url(f"/{record_id}"),
            headers=self._headers,
            json={"fields": fields},
        )
        data = resp.json()
        if data.get("code") != 0:
            raise RuntimeError(f"飞书记录更新失败: {data}")
        return self._parse_record(data["data"]["record"])

    async def get_stats(self) -> dict:
        stats = {"total": 0, "pending": 0, "adopted": 0, "rejected": 0}
        page_token = None
        while True:
            await self._ensure_token()
            params: dict = {"page_size": 100}
            if page_token:
                params["page_token"] = page_token
            resp = await self._http.get(
                self._table_url(), headers=self._headers, params=params
            )
            data = resp.json()
            if data.get("code") != 0:
                raise RuntimeError(f"飞书统计查询失败: {data}")
            result_data = data.get("data", {})
            for record in result_data.get("items", []):
                stats["total"] += 1
                status = self._select_val(record.get("fields", {}).get("状态"))
                if status == "已审阅已采纳":
                    stats["adopted"] += 1
                elif status == "已审阅未采纳":
                    stats["rejected"] += 1
                else:
                    stats["pending"] += 1
            if not result_data.get("has_more"):
                break
            page_token = result_data.get("page_token")
        return stats


feishu_client = FeishuClient()
