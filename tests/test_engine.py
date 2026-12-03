import unittest
from engine import analyze

class EngineTests(unittest.TestCase):
    def test_normal(self):
        self.assertEqual(analyze("See you at lunch")["score"], 0)
    def test_high_risk(self):
        self.assertEqual(analyze("Urgent: bank officer says account blocked. Send OTP immediately.")["level"], "high")
    def test_duplicate_rule_not_counted_twice(self):
        self.assertEqual(analyze("urgent urgent urgent")["score"], 15)
    def test_score_capped(self):
        self.assertEqual(analyze("urgent OTP pay police arrest lottery anydesk keep this secret")["score"], 100)
    def test_url_checks(self):
        result = analyze("http://example.com@192.0.2.1/test")
        self.assertIn("192.0.2.1", result["hosts"])
        self.assertIn("url_userinfo", {f["id"] for f in result["findings"]})
    def test_upi(self):
        self.assertIn("upi_payload", {f["id"] for f in analyze("upi://pay?pa=demo@example")["findings"]})
    def test_hindi(self):
        self.assertGreater(analyze("तुरंत ओटीपी भेजें")["score"], 0)
    def test_invalid(self):
        for value in ("", None, "a"*12001):
            with self.subTest(value=type(value)), self.assertRaises(ValueError):
                analyze(value)
    def test_low_score_not_safety_guarantee(self):
        self.assertIn("not a probability", analyze("hello")["disclaimer"])

if __name__ == "__main__":
    unittest.main()
