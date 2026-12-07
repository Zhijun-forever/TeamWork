# -*- coding: utf-8 -*-
"""数据库兼容层（app/db.py）

对外暴露与 Flask-SQLAlchemy 同形的 ``db`` 门面，使既有 models.py / services
（共约 1,800 行）在 FastAPI 下无需改写：
- ``db.Model``           → SQLAlchemy declarative Base（挂 .query 描述符）
- ``db.Column/Integer…`` → 直接透传 SQLAlchemy 类型与函数
- ``db.session``         → 线程级 scoped_session（每请求由依赖统一 remove）
- ``Model.query``        → scoped_session.query(Model)，支持 Flask-SQLAlchemy 风格
                           的 ``.paginate(page=, per_page=, error_out=False)``
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Table,
    Text,
    UniqueConstraint,
    create_engine,
    distinct,
    event,
    func,
    or_,
    text,
)
from sqlalchemy.engine import Engine
from sqlalchemy.orm import (
    Query as _SAQuery,
    backref,
    declarative_base,
    relationship,
    scoped_session,
    sessionmaker,
)

from app.config import settings

DATABASE_URI: str = settings["SQLALCHEMY_DATABASE_URI"]
_IS_SQLITE = DATABASE_URI.startswith("sqlite")

engine = create_engine(
    DATABASE_URI,
    future=True,
    pool_pre_ping=not _IS_SQLITE,
    connect_args={"check_same_thread": False} if _IS_SQLITE else {},
)


@event.listens_for(Engine, "connect")
def _sqlite_pragmas(dbapi_connection, connection_record):  # noqa: ARG001
    """WAL + 外键 + 忙等待（与 Flask 版 models.py 中的 PRAGMA 策略一致）。"""
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()
    except Exception:  # 非 SQLite 驱动（如 MySQL）忽略
        pass


class Pagination:
    """仿 Flask-SQLAlchemy Pagination 的最小结构（items/total/page/per_page/pages）。"""

    def __init__(self, items, total: int, page: int, per_page: int, pages: int):
        self.items = items
        self.total = total
        self.page = page
        self.per_page = per_page
        self.pages = pages
        self.has_prev = page > 1
        self.has_next = page < pages
        self.prev_num = page - 1 if self.has_prev else None
        self.next_num = page + 1 if self.has_next else None

    def __iter__(self):
        return iter(self.items)


class Query(_SAQuery):
    """在 SQLAlchemy Query 上补齐 Flask-SQLAlchemy 的 paginate。"""

    def paginate(self, page: int = 1, per_page: int = 12, error_out: bool = False) -> Pagination:
        try:
            page = max(int(page or 1), 1)
            per_page = max(int(per_page or 12), 1)
        except (TypeError, ValueError):
            page, per_page = 1, 12
        total = self.order_by(None).count()
        items = self.limit(per_page).offset((page - 1) * per_page).all()
        pages = (total + per_page - 1) // per_page
        if error_out and page > max(pages, 1):
            raise LookupError("页码超出范围")
        return Pagination(items, total, page, per_page, pages)


SessionLocal = sessionmaker(
    bind=engine, autoflush=False, expire_on_commit=False, query_cls=Query, future=True
)
_scoped = scoped_session(SessionLocal)

Base = declarative_base()


def _table(name: str, *columns, **kwargs):
    """Flask-SQLAlchemy 风格 ``db.Table(name, *cols)``：自动绑定 Base.metadata。"""
    return Table(name, Base.metadata, *columns, **kwargs)


class _QueryProperty:
    """让 ``User.query`` 这类类属性访问可用（Flask-SQLAlchemy 的核心便利）。"""

    def __get__(self, obj: Any, cls: Any) -> Query:  # noqa: D105
        return _scoped.query(cls)


Base.query = _QueryProperty()  # type: ignore[attr-defined]


class _DB:
    """Flask-SQLAlchemy ``db`` 对象的兼容门面。"""

    Model = Base
    # --- 列类型/约束（models.py 直接使用）---
    Column = staticmethod(Column)
    Integer = Integer
    String = String
    Text = Text
    Boolean = Boolean
    DateTime = DateTime
    Float = Float
    LargeBinary = LargeBinary
    ForeignKey = staticmethod(ForeignKey)
    relationship = staticmethod(relationship)
    backref = staticmethod(backref)
    Table = staticmethod(_table)
    CheckConstraint = staticmethod(CheckConstraint)
    UniqueConstraint = staticmethod(UniqueConstraint)
    Index = staticmethod(Index)
    # --- 会话与 SQL 工具 ---
    session = _scoped
    func = func
    or_ = staticmethod(or_)          # 函数需静态包装，否则经实例访问会绑定 self
    text = staticmethod(text)
    distinct = staticmethod(distinct)
    metadata = Base.metadata
    engine = engine

    def create_all(self) -> None:
        Base.metadata.create_all(engine)

    def init_app(self, app=None) -> None:  # 兼容旧调用点
        return None

    def drop_all(self) -> None:
        Base.metadata.drop_all(engine)


db = _DB()


def session_scope():
    """请求级会话依赖：yield scoped session，收尾 remove 并回滚未提交事务。"""
    try:
        yield _scoped
    finally:
        _scoped.remove()