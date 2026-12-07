"""Offline synthetic benchmark. Not a real-world accuracy claim."""
import argparse
import json
from pathlib import Path
from engine import analyze

DATA = Path(__file__).with_name("benchmarks") / "synthetic.json"

def evaluate(cases, threshold=30, scorer=analyze):
    if not isinstance(threshold,int) or not 1 <= threshold <= 100:
        raise ValueError("threshold must be 1–100")
    counts = dict(tp=0, fp=0, tn=0, fn=0)
    errors = []
    seen = set()
    for case in cases:
        if case["id"] in seen or case["label"] not in (0,1):
            raise ValueError("Invalid case ID or label")
        seen.add(case["id"])
        positive = scorer(case["message"])["score"] >= threshold
        expected = bool(case["label"])
        key = ("tp" if expected else "fp") if positive else ("fn" if expected else "tn")
        counts[key] += 1
        if key in ("fp","fn"):
            errors.append({"id":case["id"],"category":case["category"],"error":key})
    tp,fp,tn,fn = (counts[k] for k in ("tp","fp","tn","fn"))
    def divide(a,b):
        return a/b if b else None
    return {"threshold":threshold,"cases":len(seen),**counts,
            "accuracy":divide(tp+tn,len(seen)),"precision":divide(tp,tp+fp),
            "recall":divide(tp,tp+fn),"f1":divide(2*tp,2*tp+fp+fn),
            "false_positive_rate":divide(fp,fp+tn),"errors":errors,
            "dataset":"synthetic regression examples; not independently sampled"}

NEW_INDICATORS = frozenset(("credential_request", "advance_withdrawal", "payment_redirection"))

def previous_rules_score(message):
    # Reconstruct the previous score from the unchanged original rule weights.
    result = analyze(message)
    return {"score": min(100, sum(f["weight"] for f in result["findings"]
                                 if f["id"] not in NEW_INDICATORS))}

def compare(cases, threshold=30):
    before = evaluate(cases, threshold, previous_rules_score)
    after = evaluate(cases, threshold)
    return {"previous_rules": before, "updated_rules": after,
            "delta": {metric: after[metric] - before[metric]
                      if before[metric] is not None and after[metric] is not None else None
                      for metric in ("accuracy", "precision", "recall", "f1", "false_positive_rate")}}

def sweep(cases, thresholds=(20,30,40,50,65,80)):
    cases = list(cases)
    scores = {case["message"]: analyze(case["message"]) for case in cases}
    return [{k:v for k,v in evaluate(cases,t,scores.__getitem__).items()
             if k != "errors"} for t in thresholds]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threshold",type=int,default=30)
    parser.add_argument("--dataset",type=Path,default=DATA)
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument("--compare",action="store_true")
    modes.add_argument("--sweep",action="store_true")
    args=parser.parse_args()
    cases=json.loads(args.dataset.read_text(encoding="utf-8"))
    result = sweep(cases) if args.sweep else compare(cases,args.threshold) if args.compare else evaluate(cases,args.threshold)
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    main()
