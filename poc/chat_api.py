"""Chat API: checks the login and the rate limit before anything else runs."""
import time
from collections import defaultdict, deque

import identity

MESSAGES_PER_MINUTE = 10


class ChatAPI:
    def __init__(self, assistant):
        self.assistant = assistant
        self.recent = defaultdict(deque)

    def send(self, token, chat_id, message):
        user = identity.verify(token, "customer")
        times, now = self.recent[user["id"]], time.time()
        while times and times[0] < now - 60:
            times.popleft()
        if len(times) >= MESSAGES_PER_MINUTE:
            return {"text": "Too many messages. Please wait a minute.", "source": "", "mode": "rate limit", "tool": "", "steps": [], "event_id": None}
        times.append(now)
        return self.assistant.reply(user, chat_id, message)
