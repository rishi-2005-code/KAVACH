"""Local, explainable scam triage. No external requests."""
import re
import unicodedata
from urllib.parse import urlsplit

RULES = (
    ("urgency", r"\b(?:urgent|immediately|act now|within \d+ (?:minutes|hours)|last chance)\b|तुरंत|अभी", 15, "Pressure to act quickly."),
    ("credentials", r"\b(?:otp|one.time password|password|upi pin|cvv|verification code)\b|ओटीपी|पिन", 30, "Sensitive credentials or verification codes are mentioned."),
    ("payment", r"\b(?:pay|transfer|deposit|send money|processing fee|advance fee|registration fee)\b|भुगतान|पैसे भेज", 20, "A payment or money transfer is requested."),
    ("impersonation", r"\b(?:police|customs|bank officer|income tax|courier|customer support|cbi)\b|पुलिस", 15, "An authority or service identity is invoked."),
    ("threat", r"\b(?:blocked|suspended|arrest|legal action|disconnected|seized)\b|गिरफ्तार|बंद", 20, "Threats or account restrictions are mentioned."),
    ("reward", r"\b(?:lottery|guaranteed returns|prize|free gift|won a reward|double your money)\b", 20, "An unsolicited reward or unusually attractive return is mentioned."),
    ("remote_access", r"\b(?:anydesk|teamviewer|screen sharing|remote access)\b", 25, "Remote access or screen sharing is mentioned."),
    ("secrecy", r"\b(?:do not tell|keep this secret|don't tell anyone)\b", 20, "A request for secrecy is present."),
)
URL = re.compile(r"(?:https?://|www\.)[^\s<>\"']+", re.I)

def analyze(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Enter a message, URL, or decoded QR payload.")
    if len(text) > 12000:
        raise ValueError("Input must be at most 12,000 characters.")
    normalized = unicodedata.normalize("NFKC", text).casefold()
    findings = {}
    def add(key, weight, reason):
        findings.setdefault(key, {"id": key, "weight": weight, "reason": reason})
    for key, pattern, weight, reason in RULES:
        if re.search(pattern, normalized, re.I):
            add(key, weight, reason)
    links = []
    for raw in URL.findall(normalized)[:20]:
        raw = raw.rstrip(".,;!?)")
        try:
            parsed = urlsplit(raw if not raw.startswith("www.") else "https://" + raw)
            host = parsed.hostname or ""
        except ValueError:
            add("malformed_url", 15, "A URL could not be parsed.")
            continue
        links.append(host)
        if parsed.username or parsed.password:
            add("url_userinfo", 25, "A URL contains user-info before the actual host.")
        if parsed.scheme == "http":
            add("unencrypted", 10, "A link uses unencrypted HTTP.")
        if host.startswith("xn--") or ".xn--" in host:
            add("idn", 10, "An internationalized domain needs independent verification.")
        if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host):
            add("ip_host", 15, "A link uses a numeric IP address.")
        if host in {"bit.ly", "tinyurl.com", "t.co", "cutt.ly", "is.gd"}:
            add("short_url", 10, "A shortened URL hides its destination.")
    if normalized.strip().startswith("upi://"):
        add("upi_payload", 15, "UPI payment payload: verify the recipient and amount in your payment app.")
    score = min(100, sum(f["weight"] for f in findings.values()))
    level = "high" if score >= 65 else "review" if score >= 30 else "limited signals"
    return {
        "score": score, "level": level, "findings": list(findings.values()),
        "hosts": list(dict.fromkeys(links)),
        "advice": [
            "Do not share OTPs, passwords, or UPI PINs.",
            "Verify the sender or recipient through an independently obtained official channel.",
            "Do not open links or approve payments solely because of this result.",
            "If money was lost in India, contact your bank and report promptly via 1930 or cybercrime.gov.in."
        ],
        "disclaimer": "Heuristic triage only; the score is not a probability or a safety guarantee."
    }
