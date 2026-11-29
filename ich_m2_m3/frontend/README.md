# 非遗数字化管理平台 · Vue3 前端

Vue 3 + Vite + Vue Router + Pinia + Element Plus + Axios。
**所有请求直连真实后端**（同仓库 `../app` 的 Flask JSON API，V2.0 契约）；
mock 数据、mock 路由与参考桩已整体移除。

## 运行

```bash
# 1. 先启动后端（仓库根目录）
python run.py            # http://127.0.0.1:8000

# 2. 再启动前端
cd frontend
npm install              # node_modules 已随仓库提供时可跳过
npm run dev              # http://127.0.0.1:5173
npm run build            # 输出 dist/（生产同源部署）
```

Vite 把 `/api` 与 `/media` 代理到 `http://127.0.0.1:8000`，同源会话 Cookie + CSRF，无 CORS。

演示账号：`sysadmin / admin01 / manager01 / user01`，密码 `123456`。

## 目录

```text
frontend/
├─ src/
│  ├─ api/                 # Axios 封装（统一信封/CSRF/401 事件）+ 按模块拆分的接口
│  ├─ components/          # 公共头尾、后台侧栏/顶栏、状态标签、分页等
│  ├─ layouts/             # Public / Auth / Admin 三套骨架
│  ├─ router/              # 路由 + 角色守卫 + 标题
│  ├─ stores/              # auth（Pinia）
│  ├─ styles/              # 设计令牌与基础样式
│  ├─ utils/               # 枚举、格式化、文本清洗、/media/ URL 约定
│  └─ views/
│     ├─ public/           # 首页、项目库、详情、AI、登录、注册、帮助、协议
│     ├─ admin/            # 工作台、项目、审核、归档、认证、用户、分类、AI、运维、个人
│     └─ error/            # 403 / 404
├─ docs/API-CONTRACT.md    # 前后端 JSON 契约（联调必看）
├─ public/                 # favicon.svg / robots.txt
├─ index.html
├─ vite.config.js          # /api、/media 代理
└─ .env.development / .env.production / .env.example
```

## 接口约定（V2.0）

- 所有 JSON 走 `/api`，统一信封 `{code:"OK",message,data}`；失败 HTTP 状态码承载语义；
- 写请求带 `X-CSRFToken`（先 `GET /api/csrf`）；401 派发 `feiyi:unauthorized` 由路由守卫跳登录；
- 列表统一 `{items,total,page,per_page}`，默认每页 12、上限 50；
- 时间 `YYYY-MM-DD HH:MM:SS`（东八区）；媒体 URL = `/media/` + 相对路径；
- AI 问答 15 次/天，`mode ∈ rag/retrieval/keyword/reject`，降级仍 200 仍扣次数；
- 完整契约见 `docs/API-CONTRACT.md` 与团队《系统接口清单.xlsx》V2.0（33 接口）。

## 已知限制 / 上线前还要做

1. **图片版权**：素材来自公开图集与 Wikimedia Commons，仅用于教学/原型演示；公网发布前必须取得授权或替换。
2. **Element Plus 全量引入**：首屏 JS 约 365KB gzip；可用 unplugin-vue-components 按需引入压缩。
3. **SEO**：SPA 详情页需服务端预渲染才能被搜索引擎稳定收录。
4. **合规**：用户协议/隐私说明是模板，上线前需补充 ICP/公安备案与数据处理条款。
