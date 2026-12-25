"""Monitoring: speed, fallbacks, feedback, LLM judge samples and cases for a person to review."""
import random

from eval_pipeline import judge

SAMPLE = 0.10


class Monitoring:
    def __init__(self, store, gateway):
        self.store, self.gateway = store, gateway

    def record(self, question, facts, answer, mode, ms, no_source, blocked):
        return self.store.run("INSERT INTO events(question, facts, answer, mode, ms, no_source, blocked) VALUES(?,?,?,?,?,?,?)",
                              question, facts, answer, mode, ms, int(no_source), int(blocked))

    def feedback(self, event_id, good):
        self.store.run("UPDATE events SET feedback=? WHERE id=?", 1 if good else -1, event_id)

    def judge_sample(self):
        """Runs apart from the chat, so customers never wait for it."""
        waiting = self.store.rows("SELECT * FROM events WHERE mode='assistant' AND facts<>'' AND judge_score IS NULL")
        chosen = random.sample(waiting, max(1, round(len(waiting) * SAMPLE))) if waiting else []
        for e in chosen:
            score, reason = judge(self.gateway, e["question"], e["facts"], e["answer"])
            self.store.run("UPDATE events SET judge_score=?, judge_reason=? WHERE id=?", score, reason, e["id"])
        return len(chosen)

    def summary(self):
        events = self.store.rows("SELECT * FROM events")
        times, n = sorted(e["ms"] for e in events if e["mode"] == "assistant"), len(events) or 1
        return {"messages": len(events), "p95_seconds": round(times[int(0.95 * (len(times) - 1))] / 1000, 1) if times else 0,
                "fallback": round(100 * sum(e["mode"] == "fallback" for e in events) / n),
                "no_source": round(100 * sum(e["no_source"] for e in events) / n), "tokens": self.gateway.tokens}

    def for_review(self):
        return self.store.rows("SELECT * FROM events WHERE blocked=1 OR feedback=-1 OR judge_score<=3 ORDER BY id DESC")
