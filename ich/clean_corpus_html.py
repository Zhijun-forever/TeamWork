# -*- coding: utf-8 -*-
"""语料 HTML 残留清洗：爬取来源的 <br /> 等标签转为换行/剥离，实体解码。

用法：python clean_corpus_html.py [db路径]
默认清洗 instance/app.db 的 project.summary/title 与 project_detail 四段。
前端详情页按 \\n 分段渲染，清洗后段落恢复正常；AI 切块语料同步受益。
"""
import html
import io
import os
import re
import sqlite3
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


def clean_text(text):
    """<br>→换行、</p>→换行、其余标签剥离、实体解码、空白规整（保留段落）。"""
    if not text:
        return text
    t = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    t = re.sub(r"</p\s*>", "\n", t, flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    t = html.unescape(t)
    t = t.replace("\u00a0", " ").replace("\u3000", " ")
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r" *\n *", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def clean_all(db_path):
    con = sqlite3.connect(db_path)
    changed = []
    # 爬取样板行："申报地区或单位：XXX" 是元数据，不应混入正文开头
    boiler = re.compile(r"^申报地区或单位：[^\n]*\n*")
    for pid, title, summary in con.execute("SELECT id, title, summary FROM project").fetchall():
        new_title = clean_text(title)
        new_summary = boiler.sub("", clean_text(summary) or "")
        if new_title != title or new_summary != summary:
            con.execute("UPDATE project SET title=?, summary=? WHERE id=?",
                        (new_title, new_summary, pid))
            changed.append(("project", pid, title))
    for pid, content, history, inheritance, protection in con.execute(
            "SELECT project_id, content, history, inheritance, protection FROM project_detail").fetchall():
        vals = [clean_text(x) for x in (content, history, inheritance, protection)]
        vals[0] = boiler.sub("", vals[0] or "")
        if vals != [content, history, inheritance, protection]:
            con.execute("UPDATE project_detail SET content=?, history=?, inheritance=?, protection=? WHERE project_id=?",
                        (*vals, pid))
            changed.append(("project_detail", pid, ""))
    # 地区名去父级前缀："四川省色达县"(parent=四川省) → "色达县"，
    # 避免 region_path 拼接出 "四川省四川省色达县"
    parents = dict(con.execute("SELECT id, name FROM region").fetchall())
    for rid, name, pid in con.execute("SELECT id, name, parent_id FROM region WHERE parent_id IS NOT NULL").fetchall():
        pname = parents.get(pid)
        if pname and name.startswith(pname) and len(name) > len(pname):
            con.execute("UPDATE region SET name=? WHERE id=?", (name[len(pname):], rid))
            changed.append(("region", rid, name))
    con.commit()
    # 复核：不允许再有任何标签残留
    left = con.execute("SELECT COUNT(*) FROM project_detail WHERE content LIKE '%<br%' OR history LIKE '%<br%' "
                       "OR inheritance LIKE '%<br%' OR protection LIKE '%<br%'").fetchone()[0]
    left += con.execute("SELECT COUNT(*) FROM project WHERE summary LIKE '%<br%'").fetchone()[0]
    con.close()
    return changed, left


if __name__ == "__main__":
    db = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "instance", "app.db")
    changed, left = clean_all(db)
    print(f"清洗 {len(changed)} 行：")
    for table, pid, title in changed:
        print(f"  {table} #{pid} {title}")
    print("残留标签行数:", left)
    sys.exit(0 if left == 0 else 1)
