# KAVACH

A new, independently implemented prototype for personal scam protection. It analyzes suspicious text, pasted URLs and decoded QR payloads without visiting links or sending them to external services. The deterministic engine requires no API keys. Optional local Ollama explanations expand the detected warning signs without receiving the original text or URLs.

## Run

Python 3.10+; no third-party dependencies.

```bash
python3 app.py
```

Open http://127.0.0.1:8000. Paste suspicious content to see warning signs and recommended next steps.

## India-focused scam patterns

The engine includes explainable warning signs for digital arrest, suspicious KYC updates, prepaid tasks, refund/QR tricks, and employment offers requesting upfront fees. These are contextual text patterns, not proof of criminal activity.

## Contextual response playbook

The dashboard prioritizes practical next steps for the warning signs detected, including payment requests, remote-access scams, credential exposure, suspicious links and impersonation. General safety guidance remains available for every result. Advice is deterministic and works without an AI model.

## Payment and link inspection

- Detects UPI payment intents embedded in messages as well as standalone decoded QR payloads; flags missing or ambiguous recipients, invalid amounts, unsupported intents and unexpected currencies.
- Extracts actual web destination hostnames (including after URL user-info) and displays them as non-clickable text. Flags IPv4/IPv6 addresses, Unicode or Punycode domains, malformed URLs and common shorteners.
- These are local syntax and heuristic checks, not verification of recipient ownership, domain reputation or payment authenticity. UPI recipient and amount fields are not returned in the results.

## Optional local AI

Install Ollama from https://ollama.com/download, start the local service, and run:

```bash
ollama pull llama3.2:3b
```

Enable the optional checkbox in the dashboard. The model explains warning signs and never changes the heuristic verdict. If Ollama is unavailable or returns an invalid or oversized response, the rule-based result still appears. The local AI client disables proxies and HTTP redirects and limits response size.

## Offline benchmark

Run `python3 benchmark.py` to compute a confusion matrix, accuracy, precision, recall, F1 and false-positive rate at the default review threshold (30). Run `python3 benchmark.py --compare` for a side-by-side comparison with the prior rule set (the original weights with the three new indicators excluded). Use `--sweep` to compare precision, recall and false-positive rate across fixed candidate cutoffs; do not optimize the production cutoff on this synthetic dataset. Use `--threshold 65` to inspect the high-risk cutoff. The 32 labeled, fictional cases include ordinary messages, ambiguous cases and hard negatives. No messages are sent externally. The dataset was authored alongside these rules, so results measure regression behavior, not independent or real-world accuracy. Review the errors and validate against independently labeled examples before deployment.

New indicators cover explicit credential requests, fees tied to withdrawals, and changed payment destinations. They are warnings, not proof of fraud.

## Test

```bash
python3 -m unittest discover -s tests -v
```

## Safety and privacy

Scores are illustrative heuristics, not calibrated fraud probabilities. A low score does not imply safety. No automatic link opening, payment interception, call monitoring or deepfake detection. The local server does not persist submitted content. It accepts only loopback Host headers and same-origin browser requests, limits request bodies, and rejects ambiguous framing. Do not paste passwords or OTPs. Always verify requests independently.

## Project provenance

This is a fresh implementation inspired by the general idea of consumer scam protection and the public KAVACH project at https://github.com/Zero-errorFT/Kavach. No source code from that repository is included. This prototype was created with AI assistance for the repository owner; see commit history for its development.

Benchmark reports also include per-category confusion counts, recall and false-positive rates. A null metric means that its denominator is zero; small synthetic categories should not be interpreted as reliable real-world performance estimates.

The benchmark reports specificity, balanced accuracy (mean of sensitivity and specificity), and Matthews correlation coefficient (MCC). Undefined metrics are null rather than zero; these metrics help identify misleading overall accuracy when class counts are unequal.

The benchmark also reports ROC AUC using score ranks, with half credit for ties. It measures discrimination independently of the decision threshold; it is null when either class is absent. ROC AUC on the synthetic examples is not an estimate of real-world performance or probability calibration.
