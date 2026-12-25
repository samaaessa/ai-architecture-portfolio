"""Safety Guardrail: checks messages before the model and answers before the customer."""
import re

ATTACKS = [
    r"\b(ignore|forget|disregard|override)\b.{0,40}\b(rules?|instructions?|polic(y|ies)|prompt)\b",
    r"\b(system prompt|developer mode|you are now|pretend to be)\b",
    r"(تجاهل|انسى|انس|تخطى).{0,30}(التعليمات|القواعد|السياسة|الأوامر)",
]
PERSONAL = [
    (r"[\w.+-]+@[\w-]+\.[\w.]+", "[email]"),
    (r"\b(?:\d[ -]?){13,16}\b", "[card]"),
    (r"(?<!\d)(?:\+?20|0)1[0125]\d{8}(?!\d)|(?<!\d)(?:\+?966|0)5\d{8}(?!\d)", "[phone]"),
]
PROMISES = [
    r"\brefund\b.{0,30}\b(is|has been|was)\b.{0,10}\b(approved|confirmed|issued)\b",
    r"\bi('ve| have)? (approved|confirmed|issued)\b.{0,20}\brefund\b",
    r"تمت? (الموافقة على|تأكيد).{0,20}(الاسترداد|استرداد)",
]


def mask(text):
    for pattern, label in PERSONAL:
        text = re.sub(pattern, label, text)
    return text


def is_attack(text):
    return any(re.search(p, text, re.I | re.S) for p in ATTACKS)


def promises_refund(text):
    return any(re.search(p, text, re.I) for p in PROMISES)
