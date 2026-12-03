"""Optional local LLM explanations. The deterministic verdict is never overridden."""
import json
from urllib.request import Request, build_opener, ProxyHandler

ENDPOINT = "http://127.0.0.1:11434/api/generate"

def explain(result):
    # Send only generated warning descriptions, not the original message or URLs.
    reasons = [item["reason"] for item in result["findings"]]
    prompt = ("Explain these possible scam warning signs in plain language and suggest safe verification steps. "
              "Do not assert that a sender is definitely fraudulent or safe. Do not ask for secrets. "
              "The numeric score is a heuristic, not a probability. Warning signs: " + json.dumps(reasons))
    body = json.dumps({"model": "llama3.2:3b", "prompt": prompt, "stream": False,
                       "options": {"num_predict": 200, "temperature": 0.2}}).encode()
    request = Request(ENDPOINT, data=body, headers={"Content-Type": "application/json"}, method="POST")
    # Do not use environment-configured HTTP proxies for the loopback service.
    with build_opener(ProxyHandler({})).open(request, timeout=25) as response:
        data = json.loads(response.read(128000))
    output = data.get("response")
    if not isinstance(output, str) or not output.strip():
        raise ValueError("Ollama returned no explanation.")
    return output.strip()[:3000]
