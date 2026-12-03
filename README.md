# KAVACH

A new, independently implemented prototype for personal scam protection. It analyzes suspicious text, pasted URLs and decoded QR payloads without visiting links or sending them to external services. Optional local Ollama explanations are planned separately; this initial release is deterministic and requires no API keys.

## Run

Python 3.10+; no third-party dependencies.

```bash
python3 app.py
```

Open http://127.0.0.1:8000. Paste suspicious content to see warning signs and recommended next steps.

## Test

```bash
python3 -m unittest discover -s tests -v
```

## Safety and privacy

Scores are illustrative heuristics, not calibrated fraud probabilities. A low score does not imply safety. No automatic link opening, payment interception, call monitoring or deepfake detection. The local server does not persist submitted content. Do not paste passwords or OTPs. Always verify requests independently.

## Project provenance

This is a fresh implementation inspired by the general idea of consumer scam protection and the public KAVACH project at https://github.com/Zero-errorFT/Kavach. No source code from that repository is included. See commit history for this implementation's development.
