"""Loopback-only web interface; does not log or store submitted content."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from engine import analyze
from local_ai import explain

PAGE = Path(__file__).with_name("index.html")

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(5)
        super().setup()

    def trusted_host(self):
        # Reject unexpected Host headers, including DNS-rebinding hostnames.
        port = self.server.server_address[1]
        hosts = (f"127.0.0.1:{port}", f"localhost:{port}")
        values = self.headers.get_all("Host", [])
        return values[0] if len(values) == 1 and values[0] in hosts else None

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
        if not self.trusted_host():
            return self.reply({"error": "Host not allowed"}, 403)
        if self.path == "/":
            self.send_data(PAGE.read_bytes(), 200, "text/html; charset=utf-8")
        else:
            self.reply({"error": "Not found"}, 404)

    def do_POST(self):
        host = self.trusted_host()
        if not host:
            return self.reply({"error": "Host not allowed"}, 403)
        if self.path != "/api/analyze":
            return self.reply({"error": "Not found"}, 404)
        origins = self.headers.get_all("Origin", [])
        if origins and origins != ["http://" + host]:
            return self.reply({"error": "Origin not allowed"}, 403)
        if self.headers.get_all("Transfer-Encoding"):
            return self.reply({"error": "Transfer encoding not supported"}, 400)
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit():
            return self.reply({"error": "Expected a single valid Content-Length"}, 400)
        if self.headers.get_content_type() != "application/json":
            return self.reply({"error": "Expected JSON"}, 415)
        try:
            size = int(lengths[0])
            if not 0 < size <= 64000:
                return self.reply({"error": "Invalid request size"}, 413)
            try:
                raw = self.rfile.read(size)
            except TimeoutError:
                return self.reply({"error": "Request body timed out"}, 408)
            if len(raw) != size:
                return self.reply({"error": "Incomplete request body"}, 400)
            body = json.loads(raw)
            if not isinstance(body, dict):
                raise ValueError("Expected a JSON object.")
            result = analyze(body.get("text"))
            if body.get("local_ai") is True:
                try:
                    result["ai_explanation"] = explain(result)
                except (OSError, ValueError, TypeError):
                    result["ai_notice"] = "Local Ollama explanation unavailable; heuristic result is unchanged."
            self.reply(result)
        except (ValueError, UnicodeError, RecursionError):
            self.reply({"error": "Invalid JSON or message. Enter 1 to 12,000 characters of text."}, 400)

if __name__ == "__main__":
    print("KAVACH: http://127.0.0.1:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
