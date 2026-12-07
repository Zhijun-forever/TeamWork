# -*- coding: utf-8 -*-
"""本地一体化预览服务（Windows 无 Nginx 时代替 nginx 的角色）。

作用与服务器上的 nginx 配置一致：
    /            → frontend/dist 静态文件（SPA 路由回退 index.html）
    /api/*       → 反向代理到 http://127.0.0.1:8000
    /media/*     → 反向代理到 http://127.0.0.1:8000

用法：
    1) 另开窗口先启动后端：python run.py
    2) 再运行：python serve_local.py          # 默认 http://127.0.0.1:8090
       python serve_local.py --port 8899      # 自定义端口（8080 在部分 Windows 上被 Hyper-V 保留）
"""
from __future__ import annotations

import argparse
import http.client
import mimetypes
import posixpath
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

DIST = Path(__file__).resolve().parent / "frontend" / "dist"
BACKEND = ("127.0.0.1", 8000)
PROXY_PREFIXES = ("/api/", "/media/")
HOP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
    "host",
    "content-length",
}


class Handler(SimpleHTTPRequestHandler):
    server_version = "ICHLocal/1.0"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DIST), **kwargs)

    # ---------------- 反向代理 ----------------
    def _proxy(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else None

        headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP_HEADERS}
        headers["Host"] = f"{BACKEND[0]}:{BACKEND[1]}"

        conn = http.client.HTTPConnection(*BACKEND, timeout=60)
        try:
            conn.request(self.command, self.path, body=body, headers=headers)
            response = conn.getresponse()
            payload = response.read()
        except OSError as exc:  # 后端未启动
            message = f"后端未启动或不可达（{BACKEND[0]}:{BACKEND[1]}）：{exc}".encode("utf-8")
            self.send_response(502)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(message)))
            self.end_headers()
            self.wfile.write(message)
            return
        finally:
            conn.close()

        self.send_response(response.status)
        for key, value in response.getheaders():
            if key.lower() not in HOP_HEADERS and key.lower() not in ("set-cookie", "transfer-encoding"):
                self.send_header(key, value)
        for cookie in response.headers.get_all("Set-Cookie") or []:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(payload)

    # ---------------- 静态文件 + SPA 回退 ----------------
    def _serve_static(self) -> None:
        path = unquote(urlsplit(self.path).path)
        if path == "/":
            path = "/index.html"
        candidate = (DIST / path.lstrip("/")).resolve()
        try:
            candidate.relative_to(DIST.resolve())
        except ValueError:
            self.send_error(403)
            return
        if not candidate.is_file():
            # 前端路由（/projects/12 之类）回退到 index.html
            index = DIST / "index.html"
            if index.is_file():
                self._send_file(index)
                return
            self.send_error(404)
            return
        self._send_file(candidate)

    def _send_file(self, file_path: Path) -> None:
        data = file_path.read_bytes()
        content_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type in (
            "application/javascript",
            "application/json",
            "image/svg+xml",
        ):
            content_type += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache" if file_path.name == "index.html" else "public, max-age=3600")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    # ---------------- 入口 ----------------
    def do_GET(self) -> None:  # noqa: N802
        if self.path.startswith(PROXY_PREFIXES):
            self._proxy()
        else:
            self._serve_static()

    def do_HEAD(self) -> None:  # noqa: N802
        self.do_GET()

    def do_POST(self) -> None:  # noqa: N802
        if self.path.startswith(PROXY_PREFIXES):
            self._proxy()
        else:
            self.send_error(405)

    do_PUT = do_POST
    do_PATCH = do_POST

    def do_DELETE(self) -> None:  # noqa: N802
        if self.path.startswith(PROXY_PREFIXES):
            self._proxy()
        else:
            self.send_error(405)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self.send_header("Allow", "GET,POST,PUT,PATCH,DELETE,OPTIONS")
        self.end_headers()

    def log_message(self, fmt: str, *args) -> None:  # 精简日志
        print(f"[local] {self.address_string()} {fmt % args}")


def main() -> None:
    parser = argparse.ArgumentParser(description="非遗平台本地一体化预览（静态 + /api 反代）")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8090)
    args = parser.parse_args()

    if not (DIST / "index.html").is_file():
        raise SystemExit(f"未找到 {DIST / 'index.html'}，请先在 frontend 目录执行 pnpm run build")

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"非遗平台本地预览：http://{args.host}:{args.port}")
    print(f"  静态目录 {DIST}")
    print(f"  /api /media → http://{BACKEND[0]}:{BACKEND[1]}（后端需先 python run.py）")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")


if __name__ == "__main__":
    main()