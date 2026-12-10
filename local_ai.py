"""Optional local LLM explanations. The deterministic verdict is never overridden."""
import json
from urllib.request import HTTPRedirectHandler, Request, build_opener, ProxyHandler

ENDPOINT = "http://127.0.0.1:11434/api/generate"
MAX_RESPONSE_BYTES = 128000


class NoRedirect(HTTPRedirectHandler):
    """Never follow a redirect away from the configured local endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _unique_object(pairs):
    obj={}
    for key,value in pairs:
        if key in obj:
            raise ValueError("Duplicate response field")
        obj[key]=value
    return obj


def _read_response(response):
    raw = response.read(MAX_RESPONSE_BYTES + 1)
    if len(raw) > MAX_RESPONSE_BYTES:
        raise ValueError("Ollama response exceeds the size limit.")
    try:
        data = json.loads(raw, object_pairs_hook=_unique_object)
    except (ValueError, RecursionError) as exc:
        raise ValueError("Ollama returned invalid JSON.") from exc
    if not isinstance(data, dict):
        raise ValueError("Ollama returned an unexpected response.")
    if "done" in data and data["done"] is not True:
        raise ValueError("Ollama returned an incomplete explanation.")
    if data.get("error"):
        raise ValueError("Ollama reported an inference error.")
    output = data.get("response")
    if not isinstance(output, str) or not output.strip():
        raise ValueError("Ollama returned no explanation.")
    return output.strip()[:3000]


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
    with build_opener(ProxyHandler({}), NoRedirect()).open(request, timeout=25) as response:
        return _read_response(response)
