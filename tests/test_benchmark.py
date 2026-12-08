import json
import unittest
from benchmark import evaluate, compare, sweep, DATA
from engine import analyze

class BenchmarkTests(unittest.TestCase):
    def test_metrics(self):
        cases=[{"id":str(i),"category":"test","label":label,"message":str(score)}
               for i,(label,score) in enumerate([(1,90),(0,80),(1,0),(0,0)])]
        r=evaluate(cases,scorer=lambda x:{"score":int(x)})
        self.assertEqual((r["tp"],r["fp"],r["tn"],r["fn"]),(1,1,1,1))
        self.assertEqual(r["f1"],.5)
    def test_targeted_detection(self):
        for text, finding in [
            ("Please provide the verification code","credential_request"),
            ("Pay a fee to unlock your withdrawal","advance_withdrawal"),
            ("Please transfer the invoice to our new bank account","payment_redirection")]:
            with self.subTest(text=text):
                result=analyze(text)
                self.assertIn(finding,{x["id"] for x in result["findings"]})
                self.assertGreaterEqual(result["score"],30)
    def test_dataset_report(self):
        cases=json.loads(DATA.read_text(encoding="utf-8"))
        r=evaluate(cases)
        self.assertEqual(r["cases"],32)
        self.assertEqual(sum(r[k] for k in ("tp","tn","fp","fn")),32)
        self.assertTrue(0 <= r["f1"] <= 1)
    def test_comparison(self):
        cases=json.loads(DATA.read_text(encoding="utf-8"))
        report=compare(cases)
        self.assertEqual(report["previous_rules"]["cases"],32)
        self.assertEqual(report["updated_rules"]["cases"],32)
        self.assertGreater(report["updated_rules"]["recall"],report["previous_rules"]["recall"])
        self.assertEqual(report["updated_rules"]["fp"],report["previous_rules"]["fp"])
    def test_sweep_monotonic_alerts(self):
        cases=json.loads(DATA.read_text(encoding="utf-8"))
        rows=sweep(cases)
        alerts=[r["tp"]+r["fp"] for r in rows]
        self.assertEqual(alerts,sorted(alerts,reverse=True))
        self.assertEqual(rows[1]["threshold"],30)
        self.assertEqual(rows[1]["tp"],evaluate(cases)["tp"])
    def test_category_breakdown_and_generator_comparison(self):
        cases=json.loads(DATA.read_text(encoding="utf-8"))
        report=compare(iter(cases))
        self.assertEqual(report["updated_rules"]["cases"],32)
        groups=report["updated_rules"]["categories"]
        self.assertEqual(sum(g["cases"] for g in groups.values()),32)
        for key in ("tp","tn","fp","fn"):
            self.assertEqual(sum(g[key] for g in groups.values()),report["updated_rules"][key])

    def test_invalid_scores_and_labels_are_rejected(self):
        case={"id":"demo","category":"test","label":1,"message":"test"}
        for score in (float("nan"),float("inf"),-1,101,True,"30"):
            with self.subTest(score=score), self.assertRaises(ValueError):
                evaluate([case],scorer=lambda _:{"score":score})
        with self.assertRaises(ValueError):
            evaluate([dict(case,label=True)])
        with self.assertRaises(ValueError):
            evaluate([case],threshold=True)
