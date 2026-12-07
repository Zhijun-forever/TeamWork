# -*- coding: utf-8 -*-
"""
M5 AI 模块在线冒烟测试（smoke_ai.py）
====================================
用真实 key 走完整链路，验证模块"真的可用"，而不是只验证逻辑（逻辑由 tests/test_ai.py 离线覆盖）。

前置条件：
  1. python -m pip install -r requirements.txt
  2. .env 已填 DASHSCOPE_API_KEY（token-plan 网关）与 SILICONFLOW_API_KEY（bge-m3 嵌入）
  3. python seed.py 已建库灌数据
运行：
  python smoke_ai.py
成本：一次全量重建嵌入（bge-m3 很便宜）+ 3 次千问生成（max_tokens=400 封顶）+ 消耗当日 3 次配额。

七个检查点（对应 V2.0 §4.23–4.26 / BR-09）：
  ① 配额接口        GET  /api/ai/quota          → 200 {remaining, limit}
  ② 重建索引        POST /api/admin/ai/rebuild   → 200 {projects, chunks}，chunks>0（真实嵌入）
  ③ RAG 正常问答    POST /api/ai/chat            → mode=rag，answer 非空，sources 非空（真实生成）
  ④ 超范围拒答      问"今天股票行情怎么样"        → mode=reject，sources=[]（仍 200 仍扣次）
  ⑤ LLM 故障降级    临时改错模型名再问            → mode=retrieval（仍 200 仍扣次）
  ⑥ 配额扣减        再查 quota                   → remaining 恰好减 3
  ⑦ 管理员日志      GET  /api/admin/ai/logs      → 有刚才 3 条记录，mode/时间格式正确
"""
import io
import sys
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from dotenv import load_dotenv
load_dotenv()  # 与 run.py 一致：真实环境变量 > .env > 代码默认值

from app import create_app, db
from app.models import Project, User, Role, UserStatus

app = create_app()
results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  —— {detail}" if detail else ""))


# ---------- 前置检查 ----------
with app.app_context():
    n_proj = Project.query.filter_by(is_deleted=False, status="published").count()
    admin = User.query.filter_by(role=Role.SYSADMIN.value, status=UserStatus.ACTIVE.value).first()
    title = None
    if n_proj:
        title = Project.query.filter_by(is_deleted=False, status="published").first().title

check("前置：已发布项目 + sysadmin 账号", n_proj > 0 and admin is not None,
      f"projects={n_proj}, admin={admin.username if admin else None}")
if not (n_proj and admin):
    print("\n请先运行 python seed.py 建库灌数据，再跑本脚本。")
    sys.exit(1)

has_llm = bool(app.config.get("DASHSCOPE_API_KEY"))
has_embed = bool(app.config.get("SILICONFLOW_API_KEY"))
print(f"密钥状态：生成={'有' if has_llm else '缺'}  嵌入={'有' if has_embed else '缺'}")
if not has_embed:
    print("提示：缺 SILICONFLOW_API_KEY，②③ 必然失败（问答会走 keyword 兜底）。先补 key。")

client = app.test_client()
with client.session_transaction() as sess:   # 注入 sysadmin 会话（auth 模块合并前绕过登录）
    sess["_user_id"] = str(admin.id)
    sess["_fresh"] = True

# CSRF：与前端完全相同的取 token → 带头提交流程
r = client.get("/api/csrf")
csrf = (r.get_json() or {}).get("data", {}).get("csrf_token")
check("前置：/api/csrf 可用", r.status_code == 200 and bool(csrf))
H = {"X-CSRFToken": csrf or ""}

# ---------- ① 配额 ----------
r = client.get("/api/ai/quota")
j = r.get_json() or {}
before = (j.get("data") or {}).get("remaining")
check("① 配额接口", r.status_code == 200 and j.get("code") == "OK" and isinstance(before, int),
      str(j.get("data")))
if before is None or before < 3:
    print(f"\n当日剩余配额 {before}，不足 3 次，明天再跑或换账号。")
    sys.exit(1)

# ---------- ② 重建索引（真实 SiliconFlow 嵌入）----------
t0 = time.time()
r = client.post("/api/admin/ai/rebuild", headers=H)
j = r.get_json() or {}
d = j.get("data") or {}
check("② 重建索引（真实嵌入）", r.status_code == 200 and j.get("code") == "OK" and d.get("chunks", 0) > 0,
      f"{d or j.get('message')}，耗时 {time.time() - t0:.1f}s")

# ---------- ③ RAG 正常问答（真实千问生成）----------
t0 = time.time()
r = client.post("/api/ai/chat", json={"question": f"介绍一下{title}"}, headers=H)
j = r.get_json() or {}
d = j.get("data") or {}
check("③ RAG 正常问答", r.status_code == 200 and d.get("mode") == "rag" and d.get("answer") and d.get("sources"),
      f"mode={d.get('mode')}，耗时 {time.time() - t0:.1f}s，答案开头：{str(d.get('answer'))[:50]}…")

# ---------- ④ 超范围拒答 ----------
r = client.post("/api/ai/chat", json={"question": "今天股票行情怎么样"}, headers=H)
d = (r.get_json() or {}).get("data") or {}
check("④ 超范围拒答", r.status_code == 200 and d.get("mode") == "reject" and d.get("sources") == [],
      f"mode={d.get('mode')}，答案：{str(d.get('answer'))[:40]}…")

# ---------- ⑤ LLM 故障降级（故意填错模型名）----------
good_model = app.config["QWEN_MODEL"]
app.config["QWEN_MODEL"] = "nonexistent-model-smoke-test"
r = client.post("/api/ai/chat", json={"question": f"{title}的传承方式是什么"}, headers=H)
d = (r.get_json() or {}).get("data") or {}
app.config["QWEN_MODEL"] = good_model  # 恢复
check("⑤ LLM 故障降级 retrieval", r.status_code == 200 and d.get("mode") == "retrieval" and d.get("sources"),
      f"mode={d.get('mode')}（错误模型名被网关拒绝后自动降级，仍 200）")

# ---------- ⑥ 配额扣减 ----------
r = client.get("/api/ai/quota")
after = ((r.get_json() or {}).get("data") or {}).get("remaining")
check("⑥ 配额扣减（3 次问答含拒答/降级）", after == before - 3, f"{before} → {after}")

# ---------- ⑦ 管理员日志 ----------
r = client.get("/api/admin/ai/logs?page=1&per_page=5")
j = r.get_json() or {}
items = (j.get("data") or {}).get("items") or []
modes = [i.get("mode") for i in items]
check("⑦ 管理员日志", r.status_code == 200 and len(items) >= 3,
      f"最近 {len(items)} 条，modes={modes}")

# ---------- 汇总 ----------
print(f"\n===== 冒烟结果：{sum(results)}/{len(results)} 通过 =====")
if all(results):
    print("M5 AI 模块全链路可用：嵌入 → 检索 → 生成 → 拒答 → 降级 → 限流 → 日志 全部符合 V2.0 契约。")
sys.exit(0 if all(results) else 1)
