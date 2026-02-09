from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class QuestionStatus(str, Enum):
    PENDING = "待审阅"
    ADOPTED = "已审阅已采纳"
    REJECTED = "已审阅未采纳"


class RejectReason(str, Enum):
    SIMILAR_EXISTS = "已有类似问答"
    MEANINGLESS = "问题无意义"
    OUT_OF_SCOPE = "非业务范围"
    OTHER = "其他"


class SourceChannel(str, Enum):
    FEISHU_BOT = "飞书机器人"
    WEB = "网页客服"
    WECHAT = "微信"
    OTHER = "其他"


class QuestionItem(BaseModel):
    record_id: str
    question: str = ""
    ask_time: Optional[str] = None
    ask_user: str = ""
    source_channel: str = ""
    status: str = QuestionStatus.PENDING
    answer: str = ""
    review_time: Optional[str] = None
    reviewer: str = ""
    reject_reason: str = ""
    remark: str = ""
    dify_doc_id: str = ""


class QuestionListResponse(BaseModel):
    items: list[QuestionItem] = []
    page_token: Optional[str] = None
    has_more: bool = False
    total: int = 0


class RejectRequest(BaseModel):
    reason: RejectReason
    remark: str = ""


class AdoptRequest(BaseModel):
    answer: str = Field(..., min_length=1, description="补充的答案")
    remark: str = ""


class StatsResponse(BaseModel):
    total: int = 0
    pending: int = 0
    adopted: int = 0
    rejected: int = 0
