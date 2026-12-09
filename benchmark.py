"""Offline synthetic benchmark. Not a real-world accuracy claim."""
import argparse
import json
import math
from pathlib import Path
from engine import analyze

DATA = Path(__file__).with_name("benchmarks") / "synthetic.json"

def validate_cases(cases):
    seen_ids=set()
    labels={}
    for case in cases:
        if not isinstance(case,dict) or not {"id","category","label","message"} <= case.keys():
            raise ValueError("Invalid benchmark case schema")
        if (not isinstance(case["message"],str) or not case["message"].strip()
                or len(case["message"])>12000):
            raise ValueError("Invalid benchmark message")
        if (not isinstance(case["id"],str) or not case["id"].strip() or case["id"] in seen_ids
                or type(case["label"]) is not int or case["label"] not in (0,1)
                or not isinstance(case["category"],str) or not case["category"].strip()):
            raise ValueError("Invalid case ID or label")
        seen_ids.add(case["id"])
        if case["message"] in labels and labels[case["message"]]!=case["label"]:
            raise ValueError("Conflicting labels for identical message")
        labels[case["message"]]=case["label"]
        yield case

def roc_auc(scored):
    """Rank-based ROC AUC, with half credit for equal scores.

    Return None when either class is absent. This measures ranking, not
    calibration or the quality of any particular decision threshold.
    """
    ordered=sorted(scored,key=lambda pair:pair[0])
    positives=sum(label for _,label in ordered)
    negatives=len(ordered)-positives
    if not positives or not negatives:
        return None
    lower_negatives=0
    credit=0.0
    index=0
    while index<len(ordered):
        end=index+1
        while end<len(ordered) and ordered[end][0]==ordered[index][0]:
            end+=1
        tied_positives=sum(label for _,label in ordered[index:end])
        tied_negatives=end-index-tied_positives
        credit+=tied_positives*(lower_negatives+0.5*tied_negatives)
        lower_negatives+=tied_negatives
        index=end
    return credit/(positives*negatives)

def evaluate(cases, threshold=30, scorer=analyze):
    if type(threshold) is not int or not 1 <= threshold <= 100:
        raise ValueError("threshold must be 1–100")
    counts = dict(tp=0, fp=0, tn=0, fn=0)
    errors = []
    categories = {}
    scored = []
    seen = set()
    for case in validate_cases(cases):
        seen.add(case["id"])
        score = scorer(case["message"])["score"]
        if type(score) not in (int,float) or not 0 <= score <= 100 or not math.isfinite(score):
            raise ValueError("Invalid benchmark score")
        scored.append((score,case['label']))
        positive = score >= threshold
        expected = bool(case["label"])
        key = ("tp" if expected else "fp") if positive else ("fn" if expected else "tn")
        counts[key] += 1
        group = categories.setdefault(case['category'],dict(tp=0,fp=0,tn=0,fn=0))
        group[key] += 1
        if key in ("fp","fn"):
            errors.append({"id":case["id"],"category":case["category"],"error":key})
    tp,fp,tn,fn = (counts[k] for k in ("tp","fp","tn","fn"))
    def divide(a,b):
        return a/b if b else None
    specificity=divide(tn,tn+fp)
    recall=divide(tp,tp+fn)
    denominator=math.sqrt((tp+fp)*(tp+fn)*(tn+fp)*(tn+fn))
    return {"threshold":threshold,"cases":len(seen),**counts,
            "roc_auc":roc_auc(scored),
            "specificity":specificity,
            "balanced_accuracy":(specificity+recall)/2 if specificity is not None and recall is not None else None,
            "mcc":divide(tp*tn-fp*fn,denominator),
            "accuracy":divide(tp+tn,len(seen)),"precision":divide(tp,tp+fp),
            "recall":divide(tp,tp+fn),"f1":divide(2*tp,2*tp+fp+fn),
            "false_positive_rate":divide(fp,fp+tn),"errors":errors,
            "categories":{name:{**group,"cases":sum(group.values()),
                                "recall":divide(group["tp"],group["tp"]+group["fn"]),
                                "false_positive_rate":divide(group["fp"],group["fp"]+group["tn"])}
                          for name,group in sorted(categories.items())},
            "dataset":"synthetic regression examples; not independently sampled"}

NEW_INDICATORS = frozenset(("credential_request", "advance_withdrawal", "payment_redirection"))

def previous_rules_score(message):
    # Reconstruct the previous score from the unchanged original rule weights.
    result = analyze(message)
    return {"score": min(100, sum(f["weight"] for f in result["findings"]
                                 if f["id"] not in NEW_INDICATORS))}

def compare(cases, threshold=30):
    cases = list(cases)
    before = evaluate(cases, threshold, previous_rules_score)
    after = evaluate(cases, threshold)
    return {"previous_rules": before, "updated_rules": after,
            "delta": {metric: after[metric] - before[metric]
                      if before[metric] is not None and after[metric] is not None else None
                      for metric in ("accuracy", "precision", "recall", "f1", "false_positive_rate", "specificity", "balanced_accuracy", "mcc", "roc_auc")}}

def sweep(cases, thresholds=(20,30,40,50,65,80)):
    cases = list(validate_cases(cases))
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
