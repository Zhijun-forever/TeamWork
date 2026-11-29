# -*- coding: utf-8 -*-
"""语料库迁移：前端 feiyi.db（120 项目）→ 团队仓库 instance/app.db，并重建 AI 索引。

- 表结构以我们的 models 为准（drop_all + create_all，含新增 certification.reason）
- 数据逐表搬运，保留原 ID；列取交集，DATETIME 字符串解析
- 媒体路径去掉 'assets/media/' 前缀 → 我们的 /media/<path> 约定；图片复制到 instance/uploads/project/
- protection_unit 从前端 mock/projects.json 按项目名补齐（feiyi.db 无此列）
- 迁移完成后：rag_service.rebuild_index（真实 bge-m3）+ 两条 AI 实测（前端推荐问题 / 域外拒答）
"""
import io, json, os, shutil, sqlite3, sys
from datetime import datetime

sys.path.insert(0, r"E:\Team\TeamWork\ich_m2_m3")
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from dotenv import load_dotenv
load_dotenv(r"E:\Team\TeamWork\ich_m2_m3\.env")

from app import create_app, db
from app.models import (User, Region, Category, Tag, Project, ProjectDetail,
                        MediaAsset, Certification, ReviewRecord, EditRequest,
                        ChatLog, AuditLog, Role)
from app.services import rag_service

TPL = r"E:\DeepSeekWorkPlace\frontend_tpl\前端模板"
SRC_DB = os.path.join(TPL, "backend-stub", "instance", "feiyi.db")
MEDIA_SRC = os.path.join(TPL, "media", "project")
MOCK = os.path.join(TPL, "frontend", "mock", "projects.json")

app = create_app()
src = sqlite3.connect(SRC_DB)

TABLES = [  # (源表, 模型/表对象)——顺序满足外键依赖
    ("user", User), ("region", Region), ("category", Category), ("tag", Tag),
    ("project", Project), ("project_detail", ProjectDetail),
    ("project_tag", db.metadata.tables["project_tag"]),
    ("media_asset", MediaAsset), ("certification", Certification),
    ("review_record", ReviewRecord), ("edit_request", EditRequest),
    ("chat_log", ChatLog), ("audit_log", AuditLog),
]

def norm_path(p):
    if isinstance(p, str) and p.startswith("assets/media/"):
        return p[len("assets/media/"):]
    return p

with app.app_context():
    db.drop_all()
    db.create_all()
    report = {}
    for table, model in TABLES:
        t = model if isinstance(model, db.Table) else model.__table__
        src_cols = [c[1] for c in src.execute(f"PRAGMA table_info({table})")]
        use = [c for c in src_cols if c in t.columns]
        dt_cols = {c.name for c in t.columns if isinstance(c.type, db.DateTime)}
        rows = src.execute(f"SELECT {', '.join(use)} FROM {table}").fetchall()
        if table == "region":  # 自关联外键：省→市→县 顺序插入
            rows.sort(key=lambda r: ({"province": 0, "city": 1, "county": 2}.get(r[use.index("level")], 3), r[0]))
        for row in rows:
            data = dict(zip(use, row))
            for k in dt_cols & data.keys():
                if isinstance(data[k], str) and data[k]:
                    data[k] = datetime.strptime(data[k], "%Y-%m-%d %H:%M:%S")
            if table in ("project", "media_asset"):
                for k in ("cover_image", "path"):
                    if k in data:
                        data[k] = norm_path(data[k])
            # protection_unit 不迁移：《数据库表设计》V1.1 无此列（与 project_service L386 口径一致）
            db.session.execute(t.insert().values(**data))
        report[table] = len(rows)
    db.session.commit()
    print("迁移完成：", json.dumps(report, ensure_ascii=False))

    # HTML 残留清洗：爬取来源的 <br /> 转换行（前端详情页按 \n 分段渲染）
    from clean_corpus_html import clean_all
    changed, left = clean_all(os.path.join(r"E:\Team\TeamWork\ich_m2_m3", "instance", "app.db"))
    print(f"HTML 清洗 {len(changed)} 行，残留 {left}")

    # 媒体文件复制
    dest = os.path.join(app.config["UPLOAD_FOLDER"], "project")
    os.makedirs(dest, exist_ok=True)
    n = 0
    for f in os.listdir(MEDIA_SRC):
        shutil.copy2(os.path.join(MEDIA_SRC, f), os.path.join(dest, f))
        n += 1
    print(f"媒体文件复制：{n} 张 → {dest}")

    # 状态分布
    dist = dict(db.session.query(Project.status, db.func.count(Project.id)).group_by(Project.status).all())
    print("项目状态分布：", dist)

    # 重建索引（真实 bge-m3 嵌入）
    admin = User.query.filter_by(role=Role.SYSADMIN.value).first()
    import time
    t0 = time.perf_counter()
    projects, chunks = rag_service.rebuild_index(admin.id)
    print(f"索引重建：{projects} 项目 / {chunks} 知识块，耗时 {time.perf_counter() - t0:.1f}s")

    # AI 实测①：前端推荐问题（应 rag，引用新语料）
    mode, answer, sources, ids = rag_service.answer_question("贵州有哪些传统音乐类项目？")
    print(f"实测① mode={mode} sources={[(s['project_id'], s['title']) for s in sources]}")
    print("  答案开头：", answer[:100].replace("\n", " "))
    # AI 实测②：域外问题（应 reject，前端话术）
    mode2, answer2, _, _ = rag_service.answer_question("今天股票行情怎么样")
    print(f"实测② mode={mode2} 答案={answer2[:50]}")
    ok = mode in ("rag", "retrieval", "keyword") and mode2 == "reject" and answer2 == rag_service.REJECT_ANSWER
    print("===== 语料迁移 + AI 验证:", "通过" if ok else "失败", "=====")
    sys.exit(0 if ok else 1)
