"""Loopback-only web interface; does not log or store submitted content."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from engine import analyze
from local_ai import explain

PAGE = Path(__file__).with_name("index.html")

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_data(self, data, status, mime):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def reply(self, body, status=200):
        self.send_data(json.dumps(body, ensure_ascii=False).encode(), status, "application/json; charset=utf-8")

    def do_GET(self):
        if self.path == "/":
            self.send_data(PAGE.read_bytes(), 200, "text/html; charset=utf-8")
        else:
            self.reply({"error": "Not found"}, 404)

    def do_POST(self):
        if self.path != "/api/analyze":
            return self.reply({"error": "Not found"}, 404)
        if self.headers.get("Origin") not in (None, "http://127.0.0.1:8000"):
            return self.reply({"error": "Origin not allowed"}, 403)
        if self.headers.get_content_type() != "application/json":
            return self.reply({"error": "Expected JSON"}, 415)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 64000:
                return self.reply({"error": "Invalid request size"}, 413)
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict):
                raise ValueError("Expected a JSON object.")
            result = analyze(body.get("text"))
            if body.get("local_ai") is True:
                try:
                    result["ai_explanation"] = explain(result)
                except (OSError, ValueError, TypeError):
                    result["ai_notice"] = "Local Ollama explanation unavailable; heuristic result is unchanged."
            self.reply(result)
        except (ValueError, UnicodeError) as exc:
            self.reply({"error": str(exc)}, 400)

if __name__ == "__main__":
    print("KAVACH: http://127.0.0.1:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
