import time
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from models import (
    QuestionItem,
    QuestionListResponse,
    RejectRequest,
    AdoptRequest,
    StatsResponse,
)
from feishu_client import feishu_client
from dify_client import get_kb_client

app = FastAPI(title="知识库审核系统", version="1.0.0")

settings = get_settings()
origins = [o.strip() for o in settings.CORS_ORIGINS.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/questions", response_model=QuestionListResponse)
async def list_questions(
    status: Optional[str] = Query(None, description="按状态过滤"),
    search: Optional[str] = Query(None, description="关键词搜索"),
    page_size: int = Query(20, ge=1, le=100),
    page_token: Optional[str] = Query(None),
):
    try:
        result = await feishu_client.list_records(
            status_filter=status,
            search=search,
            page_size=page_size,
            page_token=page_token,
        )
        return QuestionListResponse(
            items=[QuestionItem(**item) for item in result["items"]],
            page_token=result.get("page_token"),
            has_more=result.get("has_more", False),
            total=result.get("total", 0),
        )
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/api/questions/{record_id}", response_model=QuestionItem)
async def get_question(record_id: str):
    try:
        record = await feishu_client.get_record(record_id)
        return QuestionItem(**record)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.put("/api/questions/{record_id}/reject", response_model=QuestionItem)
async def reject_question(record_id: str, body: RejectRequest):
    try:
        current = await feishu_client.get_record(record_id)
        if current["status"] != "待审阅":
            raise HTTPException(
                status_code=400, detail="只能审阅状态为'待审阅'的记录"
            )
        now_ms = int(time.time() * 1000)
        fields = {
            "状态": "已审阅未采纳",
            "不采纳原因": body.reason.value,
            "审阅时间": now_ms,
            "审阅人": get_settings().REVIEWER_NAME,
        }
        if body.remark:
            fields["备注"] = body.remark
        updated = await feishu_client.update_record(record_id, fields)
        return QuestionItem(**updated)
    except HTTPException:
        raise
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.put("/api/questions/{record_id}/adopt", response_model=QuestionItem)
async def adopt_question(record_id: str, body: AdoptRequest):
    try:
        current = await feishu_client.get_record(record_id)
        if current["status"] != "待审阅":
            raise HTTPException(
                status_code=400, detail="只能审阅状态为'待审阅'的记录"
            )

        kb_client = get_kb_client()
        dify_doc_id = await kb_client.add_qa_pair(
            question=current["question"], answer=body.answer
        )

        now_ms = int(time.time() * 1000)
        fields = {
            "状态": "已审阅已采纳",
            "补充答案": body.answer,
            "审阅时间": now_ms,
            "审阅人": get_settings().REVIEWER_NAME,
            "Dify文档ID": dify_doc_id,
        }
        if body.remark:
            fields["备注"] = body.remark
        updated = await feishu_client.update_record(record_id, fields)
        return QuestionItem(**updated)
    except HTTPException:
        raise
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/api/stats", response_model=StatsResponse)
async def get_stats():
    try:
        stats = await feishu_client.get_stats()
        return StatsResponse(**stats)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
