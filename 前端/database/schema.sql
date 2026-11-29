-- 非遗数字化管理平台 · 数据库表设计 V1.1（严格 14 张表）
-- 依据：prototype-element/docs/数据库表设计.xlsx
-- 说明：不添加资源库、传承人、媒体许可、通知等 V1.1 之外的业务表。
-- SQLite 优先；MySQL 部署时把 INTEGER PRIMARY KEY AUTOINCREMENT 改为 BIGINT AUTO_INCREMENT PRIMARY KEY。

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS user (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  username      VARCHAR(50)  NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role          VARCHAR(20)  NOT NULL CHECK (role IN ('sysadmin','admin','manager','user')),
  real_name     VARCHAR(50),
  phone         VARCHAR(20),
  email         VARCHAR(100),
  status        VARCHAR(20)  NOT NULL DEFAULT 'active' CHECK (status IN ('active','disabled','deleted')),
  created_at    DATETIME     NOT NULL,
  updated_at    DATETIME     NOT NULL,
  deleted_at    DATETIME
);

CREATE TABLE IF NOT EXISTS region (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  name        VARCHAR(50) NOT NULL,
  parent_id   INTEGER REFERENCES region(id),
  level       VARCHAR(20) NOT NULL CHECK (level IN ('province','city','county')),
  code        VARCHAR(20),
  sort_order  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS category (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  name        VARCHAR(50) NOT NULL UNIQUE,
  code        VARCHAR(20),
  description TEXT,
  sort_order  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS tag (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  name        VARCHAR(30) NOT NULL UNIQUE,
  created_at  DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS project (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  title         VARCHAR(100) NOT NULL,
  summary       VARCHAR(300),
  cover_image   VARCHAR(255),
  region_id     INTEGER NOT NULL REFERENCES region(id),
  category_id   INTEGER NOT NULL REFERENCES category(id),
  level         VARCHAR(20) CHECK (level IN ('国家级','省级','市级','县级')),
  status        VARCHAR(20) NOT NULL DEFAULT 'draft'
                CHECK (status IN ('draft','pending','published','rejected','archived')),
  visibility    VARCHAR(10) NOT NULL DEFAULT 'public' CHECK (visibility IN ('public','internal')),
  owner_id      INTEGER NOT NULL REFERENCES user(id),
  views         INTEGER NOT NULL DEFAULT 0,
  created_at    DATETIME NOT NULL,
  updated_at    DATETIME NOT NULL,
  published_at  DATETIME,
  archived_at   DATETIME,
  is_deleted    BOOLEAN NOT NULL DEFAULT 0,
  deleted_at    DATETIME
);

CREATE TABLE IF NOT EXISTS project_detail (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  project_id  INTEGER NOT NULL UNIQUE REFERENCES project(id) ON DELETE CASCADE,
  content     TEXT,
  history     TEXT,
  inheritance TEXT,
  protection  TEXT,
  source_url  VARCHAR(500),
  updated_at  DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS project_tag (
  project_id INTEGER NOT NULL REFERENCES project(id) ON DELETE CASCADE,
  tag_id     INTEGER NOT NULL REFERENCES tag(id) ON DELETE CASCADE,
  PRIMARY KEY (project_id, tag_id)
);

CREATE TABLE IF NOT EXISTS media_asset (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  project_id  INTEGER NOT NULL REFERENCES project(id) ON DELETE CASCADE,
  type        VARCHAR(20) NOT NULL CHECK (type IN ('image','document')),
  path        VARCHAR(255) NOT NULL,
  mime        VARCHAR(50),
  size        INTEGER,
  is_cover    BOOLEAN NOT NULL DEFAULT 0,
  uploaded_by INTEGER REFERENCES user(id),
  created_at  DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS certification (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id     INTEGER NOT NULL REFERENCES user(id),
  project_id  INTEGER NOT NULL REFERENCES project(id),
  status      VARCHAR(20) NOT NULL DEFAULT 'pending'
              CHECK (status IN ('pending','approved','rejected','revoked')),
  applied_at  DATETIME NOT NULL,
  reviewed_by INTEGER REFERENCES user(id),
  reviewed_at DATETIME,
  comment     VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS review_record (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  project_id  INTEGER NOT NULL REFERENCES project(id),
  action      VARCHAR(20) NOT NULL,
  from_status VARCHAR(20),
  to_status   VARCHAR(20),
  reviewer_id INTEGER NOT NULL REFERENCES user(id),
  comment     VARCHAR(500),
  created_at  DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS edit_request (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  project_id   INTEGER NOT NULL REFERENCES project(id),
  requester_id INTEGER NOT NULL REFERENCES user(id),
  reason       VARCHAR(255) NOT NULL,
  status       VARCHAR(20) NOT NULL DEFAULT 'pending'
               CHECK (status IN ('pending','approved','rejected')),
  reviewed_by  INTEGER REFERENCES user(id),
  reviewed_at  DATETIME,
  comment      VARCHAR(255),
  created_at   DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS knowledge_chunk (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  project_id INTEGER NOT NULL REFERENCES project(id) ON DELETE CASCADE,
  chunk_no   INTEGER NOT NULL,
  content    TEXT NOT NULL,
  embedding  BLOB,
  model      VARCHAR(50),
  updated_at DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS chat_log (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id       INTEGER NOT NULL REFERENCES user(id),
  question      VARCHAR(500) NOT NULL,
  answer        TEXT,
  retrieved_ids VARCHAR(255),
  mode          VARCHAR(20),
  latency_ms    INTEGER,
  tokens        INTEGER,
  created_at    DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id     INTEGER REFERENCES user(id),
  action      VARCHAR(50) NOT NULL,
  target_type VARCHAR(30),
  target_id   INTEGER,
  detail      VARCHAR(500),
  ip          VARCHAR(45),
  created_at  DATETIME NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_project_public_sort ON project(status, visibility, updated_at);
CREATE INDEX IF NOT EXISTS ix_project_region ON project(region_id);
CREATE INDEX IF NOT EXISTS ix_project_category ON project(category_id);
CREATE INDEX IF NOT EXISTS ix_project_views ON project(views);
CREATE INDEX IF NOT EXISTS ix_project_archived ON project(archived_at);
CREATE INDEX IF NOT EXISTS ix_cert_user_project ON certification(user_id, project_id, status);
CREATE UNIQUE INDEX IF NOT EXISTS ux_cert_active ON certification(user_id, project_id)
  WHERE status IN ('pending','approved');
CREATE INDEX IF NOT EXISTS ix_chunk_project ON knowledge_chunk(project_id);
CREATE UNIQUE INDEX IF NOT EXISTS ux_chunk_project_no ON knowledge_chunk(project_id, chunk_no);
CREATE INDEX IF NOT EXISTS ix_chat_user_time ON chat_log(user_id, created_at);
CREATE INDEX IF NOT EXISTS ix_audit_time ON audit_log(created_at);
CREATE UNIQUE INDEX IF NOT EXISTS ux_edit_pending ON edit_request(project_id) WHERE status = 'pending';