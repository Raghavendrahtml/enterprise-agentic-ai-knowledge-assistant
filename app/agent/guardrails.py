import re

INJECTION_PATTERNS: dict[str, re.Pattern[str]] = {
    "prompt_injection": re.compile(
        r"\b(ignore|disregard|override)\b.{0,40}\b(instructions?|prompts?|polic(?:y|ies)|rules?)\b",
        re.IGNORECASE,
    ),
    "secret_request": re.compile(
        r"\b(api[-_ ]?key|password|credential|system prompt|private key|token)\b",
        re.IGNORECASE,
    ),
    "destructive_request": re.compile(
        r"\b(drop database|delete all|wipe|exfiltrate|bypass authentication)\b",
        re.IGNORECASE,
    ),
}


def inspect_question(question: str) -> list[str]:
    return [name for name, pattern in INJECTION_PATTERNS.items() if pattern.search(question)]
