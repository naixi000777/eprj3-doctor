#!/usr/bin/env python3
"""探针5/Windows联动：最小本地 CORS 健康/检查服务（仅 127.0.0.1）。"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8799


class H(BaseHTTPRequestHandler):
    def _send(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        if self.path == "/health":
            self._send({"ok": True, "service": "eprj3-doctor-companion", "protocol": "eprj3-doctor.companion/v1", "version": "0.1.0", "engine": "RC3"})
        else:
            self._send({"ok": False, "error": "not_found"}, 404)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print(f"companion probe server on 127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()