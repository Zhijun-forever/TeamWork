# tests_legacy_flask —— 重构前的 Flask 测试（仅存档）

- `test_m2_m3_projects.py`：M2/M3 项目 CRUD、权限、媒体校验（Flask test_client）
- `test_ai.py`：RAG 降级阶梯与配额
- `test_ops.py`：运维与备份
- `smoke_ai.py(.bak)`：AI 冒烟脚本

这些用例依赖 `app.create_app({...})`、`app.test_client()` 与 `app_context()`，FastAPI 版
已不兼容，因此整体归档，不再纳入回归。

现行回归：`tests/test_api_fastapi.py`（pytest + FastAPI TestClient，13 项，临时库）。
若需要恢复旧用例，可安装 Flask 依赖后从备份 `ich_flask_20261130_122556.tar.gz` 还原仓库运行。