# [负责人：周世航 | 启动入口（FastAPI 版）]
"""启动入口：``python run.py``（等价于 uvicorn app:create_app --factory）。

环境变量（.env 亦可）：HOST/PORT 监听地址、SECRET_KEY 会话密钥、
DATABASE_URL 数据库连接串；默认 http://127.0.0.1:8000。
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

if __name__ == "__main__":
    import uvicorn

    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000") or 8000)

    secret = os.environ.get("SECRET_KEY") or os.environ.get("ICH_SECRET_KEY")
    if not secret:
        print("[警告] 未设置 SECRET_KEY，正在使用开发兜底值；部署前必须在 .env 注入！")

    print(f"[启动] FastAPI · http://{host}:{port}  （接口文档 /api/docs，健康检查 /api/healthz）")
    uvicorn.run(
        "app:create_app",
        factory=True,
        host=host,
        port=port,
        log_level="info",
        access_log=True,
    )