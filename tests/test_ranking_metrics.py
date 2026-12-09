import unittest
from benchmark import evaluate, roc_auc

class RankingMetricTests(unittest.TestCase):
    def test_perfect_and_reversed_ranking(self):
        self.assertEqual(roc_auc([(10,0),(20,0),(30,1),(40,1)]),1.0)
        self.assertEqual(roc_auc([(10,1),(20,1),(30,0),(40,0)]),0.0)
    def test_ties_and_undefined_classes(self):
        self.assertEqual(roc_auc([(30,1),(30,0)]),0.5)
        self.assertEqual(roc_auc([(0,0),(10,1),(10,0),(20,1)]),0.875)
        for scored in ([],[(20,0)],[(20,1)]):
            self.assertIsNone(roc_auc(scored))
    def test_evaluate_auc_independent_of_threshold(self):
        cases=[{"id":str(i),"category":"fixture","label":label,"message":str(score)}
               for i,(score,label) in enumerate([(10,0),(20,1),(30,0),(40,1)])]
        def scorer(message):
            return {"score":int(message)}
        low=evaluate(cases,threshold=15,scorer=scorer)
        high=evaluate(cases,threshold=35,scorer=scorer)
        self.assertEqual(low["roc_auc"],0.75)
        self.assertEqual(high["roc_auc"],low["roc_auc"])
        self.assertNotEqual(low["fp"],high["fp"])
