# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

知识库审核系统 — 从飞书多维表格读取用户提问，通过审核界面决定采纳或拒绝，采纳后将问答对写入 Dify 知识库。

## Development Commands

```bash
# 安装后端依赖
pip install -r backend/requirements.txt

# 启动后端开发服务器 (端口 8000)
cd backend && uvicorn main:app --reload --port 8000

# 前端是纯静态 HTML，直接浏览器打开即可
open knowledge-review.html
```

无构建步骤、无测试、无 lint 配置。

## Architecture

**后端 (backend/)** — Python FastAPI，全异步。

- `main.py` — 应用入口，5 个 REST 端点均以 `/api/` 为前缀
- `feishu_client.py` — 飞书 Bitable API 封装，含 token 自动刷新、记录 CRUD、统计聚合
- `dify_client.py` — Dify 知识库写入，抽象基类 `KnowledgeBaseClient`，未配置 Dify 时降级为 `NoopClient`
- `models.py` — Pydantic 模型与枚举（`QuestionStatus`, `RejectReason`, `SourceChannel`）
- `config.py` — `pydantic-settings` 读取 `.env`，`@lru_cache` 缓存

**前端** — `knowledge-review.html` 单文件 SPA（原生 JS，无框架），API 基地址硬编码为 `http://localhost:8000`（约第 515 行）。

**数据流**: 飞书 Bitable → Backend API → 前端审核 → 采纳则写入 Dify 知识库，同时更新飞书记录状态。

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /api/questions | 分页列表，支持 status/search/page_size/page_token |
| GET | /api/questions/{record_id} | 单条详情 |
| PUT | /api/questions/{record_id}/adopt | 采纳（写入 Dify + 更新飞书） |
| PUT | /api/questions/{record_id}/reject | 拒绝（更新飞书状态） |
| GET | /api/stats | 统计数据 |

## Key Conventions

- 飞书 Bitable 字段全部使用中文名（`问题内容`、`提问时间`、`状态` 等），在 `feishu_client.py._parse_record` 中映射为英文 key
- 问题状态三态：`待审阅` / `已审阅已采纳` / `已审阅未采纳`
- 环境变量通过 `backend/.env` 管理，模板见 `backend/.env.example`
- 后端无认证，CORS 默认 `*`
