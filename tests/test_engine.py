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
    def test_embedded_upi(self):
        result = analyze("Please scan: upi://pay?pa=demo@example&am=15.50&cu=INR")
        ids = {f["id"] for f in result["findings"]}
        self.assertIn("upi_payload", ids)
        self.assertNotIn("upi_invalid", ids)
        self.assertNotIn("demo@example", str(result))
    def test_upi_optional_amount(self):
        result = analyze("upi://pay?pa=demo@example")
        self.assertNotIn("upi_invalid", {f["id"] for f in result["findings"]})
    def test_invalid_upi(self):
        for payload in (
            "upi://pay?am=10",
            "upi://pay?pa=demo@example&pa=other@example",
            "upi://pay?pa=demo@example&am=10&am=20",
            "upi://pay?pa=demo@example&am=-10",
            "upi://pay?pa=demo@example&am=0.00",
            "upi://pay?pa=demo@example&am=1e3",
            "upi://pay?pa=demo@example&cu=USD",
            "upi://unknown?pa=demo@example",
        ):
            with self.subTest(payload=payload):
                self.assertIn("upi_invalid", {f["id"] for f in analyze(payload)["findings"]})
    def test_payment_uri_encoding_and_fragment(self):
        for payload in ("upi://pay?pa=demo%ZZ@example",
                        "upi://pay?pa=demo%00@example",
                        "upi://pay?pa=demo%ff@example",
                        "upi://pay?pa=demo@example&am",
                        "upi://pay?pa=demo@example#am=20"):
            with self.subTest(payload=payload):
                self.assertIn("upi_invalid",{f["id"] for f in analyze(payload)["findings"]})
        self.assertNotIn("upi_invalid",{f["id"] for f in analyze("upi://pay?pa=demo%40example&am=1.50")["findings"]})

    def test_duplicate_upi_findings(self):
        result = analyze("upi://pay?am=10 upi://pay?am=20")
        ids = [f["id"] for f in result["findings"]]
        self.assertEqual(ids.count("upi_payload"), 1)
        self.assertEqual(ids.count("upi_invalid"), 1)
    def test_ipv6_and_unicode_hosts(self):
        result = analyze("https://[2001:db8::1]/ https://éxample.test")
        self.assertEqual(result["hosts"], ["2001:db8::1", "éxample.test"])
        self.assertTrue({"ip_host", "idn"} <= {f["id"] for f in result["findings"]})
    def test_malformed_web_url(self):
        for url in ("https:///path", "https://example.test:99999", "https://example.test:bad"):
            with self.subTest(url=url):
                result = analyze(url)
                self.assertIn("malformed_url", {f["id"] for f in result["findings"]})
                self.assertEqual(result["hosts"], [])
    def test_shortener_with_dns_root_dot(self):
        result = analyze("https://bit.ly./abc")
        self.assertIn("short_url", {f["id"] for f in result["findings"]})
    def test_empty_userinfo_is_flagged(self):
        result = analyze("https://@example.test/")
        self.assertIn("url_userinfo", {f["id"] for f in result["findings"]})
    def test_india_specific_scam_patterns(self):
        for message, finding in (
            ("You are under digital arrest", "digital_arrest"),
            ("डिजिटल अरेस्ट", "digital_arrest"),
            ("Update your KYC immediately", "kyc_pressure"),
            ("Join our prepaid task group", "task_scam"),
            ("Scan this QR code to receive a refund", "refund_trick"),
            ("Job offer requires a training fee", "job_fee"),
        ):
            with self.subTest(message=message):
                self.assertIn(finding, {f["id"] for f in analyze(message)["findings"]})

    def test_new_patterns_avoid_generic_mentions(self):
        for message in ("KYC documents are ready", "Job interview tomorrow",
                        "Refund received yesterday", "Telegram group for classmates"):
            with self.subTest(message=message):
                self.assertEqual(analyze(message)["score"], 0)

    def test_contextual_advice(self):
        cases = (
            ("Digital arrest", "End the call"),
            ("Install AnyDesk", "disconnect the session"),
            ("upi://pay?pa=demo@example", "collect request"),
            ("Update your KYC", "official app or website"),
            ("Prepaid task", "Do not pay upfront"),
            ("https://bit.ly/abc", "Avoid the supplied link"),
        )
        for message, expected in cases:
            with self.subTest(message=message):
                advice = analyze(message)["advice"]
                self.assertTrue(any(expected in item for item in advice))
                self.assertTrue(any("1930" in item for item in advice))

    def test_payment_redirection_and_withdrawal_advice(self):
        for message, finding, expected in (
            ("Please transfer the invoice amount to our new bank account",
             "payment_redirection", "previously known contact"),
            ("Pay a fee to unlock your withdrawal",
             "advance_withdrawal", "Do not pay upfront"),
        ):
            with self.subTest(message=message):
                result = analyze(message)
                self.assertIn(finding, {f["id"] for f in result["findings"]})
                self.assertTrue(any(expected in item for item in result["advice"]))

    def test_advice_deduplicated_and_generic_fallback(self):
        advice = analyze("digital arrest by police with legal action")["advice"]
        self.assertEqual(len(advice), len(set(advice)))
        self.assertEqual(sum("End the call" in item for item in advice), 1)
        self.assertEqual(len(analyze("See you at lunch")["advice"]), 4)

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
