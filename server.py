#!/usr/bin/env python3
"""시나브로 오렌지3 130차시 수업 자료 정적/다운로드 서버.
/learn/orange3/ 하위 경로와 맨 위 경로(/) 양쪽 모두 지원.
외부 의존성 없음(파이썬 표준 라이브러리 전용, CSP 준수).
"""
import os
import json
import mimetypes
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PUBLIC_DIR = os.path.join(BASE_DIR, "public")
PREFIX = "/learn/orange3"

mimetypes.add_type("application/xml", ".ows")
mimetypes.add_type("text/tab-separated-values; charset=utf-8", ".tab")
mimetypes.add_type("text/csv; charset=utf-8", ".csv")
mimetypes.add_type("application/json; charset=utf-8", ".json")
mimetypes.add_type("text/javascript; charset=utf-8", ".js")
mimetypes.add_type("text/css; charset=utf-8", ".css")


class OrangeLearnHandler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=PUBLIC_DIR, **kwargs)

    def version_string(self):
        return "orange3-learn"

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Strict-Transport-Security", "max-age=31536000")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' https: data:; "
            "script-src 'self'; "
            "connect-src 'self'; "
            "style-src 'self' 'unsafe-inline'; base-uri 'none'; object-src 'none'; form-action 'self'"
        )
        super().end_headers()

    def log_message(self, fmt, *args):
        pass

    def _normalize_path(self):
        parsed = urlparse(self.path)
        p = parsed.path
        # /learn/orange3 -> /learn/orange3/ 리다이렉트 (상대경로 에셋 정상 해석 보장)
        if p == PREFIX:
            q = ("?" + parsed.query) if parsed.query else ""
            self.send_response(301)
            self.send_header("Location", PREFIX + "/" + q)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        if p.startswith(PREFIX + "/"):
            stripped = p[len(PREFIX):]
            self.path = stripped + (("?" + parsed.query) if parsed.query else "")
            return stripped
        return p

    def do_HEAD(self):
        norm = self._normalize_path()
        if norm is None:
            return
        return super().do_HEAD()

    def do_GET(self):
        norm = self._normalize_path()
        if norm is None:
            return

        if norm == "/api/health":
            payload = json.dumps({
                "status": "ok",
                "service": "orange3-learn",
                "total_lessons": 130,
                "orange_version": "3.40.0"
            }, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)
            return

        if norm.startswith("/workflows/") and norm.endswith(".ows"):
            fpath = os.path.realpath(os.path.join(PUBLIC_DIR, norm.lstrip("/").replace("/", os.sep)))
            wf_root = os.path.realpath(os.path.join(PUBLIC_DIR, "workflows")) + os.sep
            if not fpath.startswith(wf_root):
                self.send_error(404)
                return
            if os.path.isfile(fpath):
                with open(fpath, "rb") as f:
                    data = f.read()
                fname = os.path.basename(fpath)
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "public, max-age=3600")
                self.end_headers()
                self.wfile.write(data)
                return

        return super().do_GET()


def main():
    port = int(os.environ.get("PORT", "8080"))
    host = os.environ.get("HOST", "127.0.0.1")
    server = ThreadingHTTPServer((host, port), OrangeLearnHandler)
    print(f"orange3-learn serving {PUBLIC_DIR} at http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
