import io
import json
import unittest
from unittest.mock import patch
from local_ai import explain, _read_response, NoRedirect, MAX_RESPONSE_BYTES, ENDPOINT
from engine import analyze


class LocalAITests(unittest.TestCase):
    def test_response_validation(self):
        for raw in (b"not json", b"[]", b"null", b"{}", b'{"response": 123}',
                    b'{"response": "   "}', b"[" * 2000,
                    b"x" * (MAX_RESPONSE_BYTES + 1)):
            with self.subTest(raw=raw[:30]):
                with self.assertRaises(ValueError):
                    _read_response(io.BytesIO(raw))

    def test_output_trimmed_and_bounded(self):
        self.assertEqual(_read_response(io.BytesIO(b'{"response": "  advice  "}')), "advice")
        raw = json.dumps({"response": "x" * 4000}).encode()
        self.assertEqual(len(_read_response(io.BytesIO(raw))), 3000)

    @patch("local_ai.build_opener")
    def test_only_generated_reasons_sent_to_local_model(self, build):
        sensitive = "Urgent: OTP 987654 at https://private.example.test/secret"
        result = analyze(sensitive)
        opener = build.return_value
        opener.open.return_value.__enter__.return_value = io.BytesIO(b'{"response":"Verify independently."}')
        self.assertEqual(explain(result), "Verify independently.")
        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, ENDPOINT)
        self.assertEqual(opener.open.call_args.kwargs["timeout"], 25)
        body = json.loads(request.data)
        self.assertNotIn("987654", body["prompt"])
        self.assertNotIn("private.example.test", body["prompt"])
        for finding in result["findings"]:
            self.assertIn(finding["reason"], body["prompt"])
        self.assertTrue(any(isinstance(arg, NoRedirect) for arg in build.call_args.args))

    def test_redirect_not_followed(self):
        handler = NoRedirect()
        self.assertIsNone(handler.redirect_request(None, None, 302, "", {}, "https://external.test"))

    def test_incomplete_and_ambiguous_responses(self):
        for raw in (b'{"response":"first","response":"second"}',
                    b'{"response":"partial","done":false}',
                    b'{"response":"partial","done":"true"}',
                    b'{"response":"text","error":"model unavailable"}'):
            with self.subTest(raw=raw),self.assertRaises(ValueError):
                _read_response(io.BytesIO(raw))
        self.assertEqual(_read_response(io.BytesIO(b'{"response":"complete","done":true}')),"complete")
