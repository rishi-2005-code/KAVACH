import unittest
from benchmark import evaluate, sweep

class DatasetTests(unittest.TestCase):
    def test_bad_schema(self):
        for case in (None,{},{"id":"a","label":1,"category":"x","message":""}):
            with self.assertRaises(ValueError): evaluate([case])
    def test_contradictory_labels(self):
        a={"id":"a","category":"test","label":1,"message":"same"}
        b=dict(a,id="b",label=0)
        for fn in (evaluate,sweep):
            with self.assertRaisesRegex(ValueError,"Conflicting"): fn([a,b])
