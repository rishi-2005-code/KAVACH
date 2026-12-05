import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from app import Handler


class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def request(self, method="POST", path="/api/analyze", body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        try:
            conn.request(method, path, body, headers or {})
            response = conn.getresponse()
            return response.status, response.read(), dict(response.getheaders())
        finally:
            conn.close()

    def test_dashboard_and_security_headers(self):
        status, body, headers = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"KAVACH", body)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")

    def test_valid_same_origin_request(self):
        status, body, _ = self.request(body=json.dumps({"text": "Digital arrest"}),
            headers={"Content-Type": "application/json",
                     "Origin": f"http://127.0.0.1:{self.port}"})
        self.assertEqual(status, 200)
        self.assertIn("digital_arrest", {x["id"] for x in json.loads(body)["findings"]})

    def test_untrusted_host_on_get_and_post(self):
        for method, path in (("GET", "/"), ("POST", "/api/analyze")):
            with self.subTest(method=method):
                status, _, _ = self.request(method, path, headers={"Host": "untrusted.test"})
                self.assertEqual(status, 403)

    def test_cross_origin_rejected(self):
        status, _, _ = self.request(body="{}", headers={
            "Content-Type": "application/json", "Origin": "http://untrusted.test"})
        self.assertEqual(status, 403)

    def test_invalid_payloads(self):
        for body in ("{", "[]", '{"text": null}', '{"text": ""}', "[" * 2000):
            with self.subTest(body=body[:20]):
                status, result, _ = self.request(body=body, headers={"Content-Type": "application/json"})
                self.assertEqual(status, 400)
                self.assertIn("error", json.loads(result))

    def test_unsupported_transfer_encoding(self):
        status, _, _ = self.request(body="{}", headers={
            "Content-Type": "application/json", "Transfer-Encoding": "chunked"})
        self.assertEqual(status, 400)

    def test_oversized_body_rejected(self):
        status, _, _ = self.request(body="", headers={
            "Content-Type": "application/json", "Content-Length": "64001"})
        self.assertEqual(status, 413)

    def test_duplicate_content_length_rejected(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        try:
            conn.putrequest("POST", "/api/analyze")
            conn.putheader("Content-Type", "application/json")
            conn.putheader("Content-Length", "2")
            conn.putheader("Content-Length", "2")
            conn.endheaders(b"{}")
            response = conn.getresponse()
            self.assertEqual(response.status, 400)
            response.read()
        finally:
            conn.close()
