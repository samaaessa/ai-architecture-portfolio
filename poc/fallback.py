"""Fallback Assistant: fixed flows on CPU with no language model, for GPU outages."""
import re

from systems import get_my_order

REFUND = r"(قدم|اعمل|ابعت|سجل)\S* .{0,12}(طلب|استرداد)|عا[يو]\S* .{0,4}[اأ]رجع|\b(submit|start|make|open)\b.{0,20}\b(refund|return|request)|\bi want (a refund|to return)"
STATUS = r"(حال[ةه]|فين|وصل|[اأ]خبار|حصل|اتوافق|وافق).{0,25}(استرداد|[اإ]رجاع|المرتجع)|\b(status|what happened|where|approved)\b.{0,30}\b(refund|return)|\brefund\b.{0,20}\b(status|approved)"


def reply(user, language, message, database, text):
    """Order status, or the best matching policy section word for word. Returns text, source, tool."""
    if re.search(STATUS, message, re.I):
        return text["my_status"], "", "get_my_refund_requests"
    if re.search(REFUND, message, re.I):
        return text["outage"], "", ""
    number = re.search(r"\b\d{4}\b", message)
    if number:
        order = get_my_order(user["id"], number.group())
        return (text["order"].format(**order) if order else text["no_order"]), "", "get_my_order"
    best = database.keyword_search(message, user["country"], language, top=1)[0]
    return (best["text"], best["title"], "") if best["score"] > 0.12 else (text["unknown"], "", "")
