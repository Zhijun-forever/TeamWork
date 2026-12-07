# legacy_flask —— 重构前的 Flask 实现（仅存档，不参与运行）

本目录保留 Flask 版的路由、入口与依赖清单，用于对照与回滚：

| 文件 | 说明 |
| --- | --- |
| `__init__.py` | Flask 应用工厂（`create_app`）、蓝图注册、CSRFProtect、flask-login |
| `auth.py` / `projects.py` / `admin.py` / `ai.py` / `main.py` | 五个 Flask 蓝图（API-01~33） |
| `run_flask.py` | Waitress 启动入口 |
| `requirements-flask.txt` | Flask 时期依赖清单（历史参考） |

**不要**把本目录加入 `app` 包：其中的模块依赖 Flask，当前运行链路（FastAPI）不会导入它们。
对应关系：`@login_required` → `Depends(require_login)`；`@role_required(...)` →
`Depends(require_roles(...))`；`@csrf.exempt/validate` → 路由 `dependencies=[Depends(csrf_guard)]`。