"""PostgreSQL stand-in (SQLite): chat history, refund requests, document registry and monitoring events."""
import sqlite3

import identity
from systems import get_my_order


class Store:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS conversations(id TEXT PRIMARY KEY, customer_id TEXT, summary TEXT DEFAULT '', summary_upto INT DEFAULT 0);
            CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, conversation_id TEXT, role TEXT, content_masked TEXT);
            CREATE TABLE IF NOT EXISTS refund_requests(id INTEGER PRIMARY KEY, customer_id TEXT, order_id TEXT, reason TEXT,
                status TEXT DEFAULT 'draft', decided_by TEXT, conversation_id TEXT, UNIQUE(customer_id, order_id));
            CREATE TABLE IF NOT EXISTS documents(version INTEGER PRIMARY KEY, status TEXT, chunks INT, embedding_model TEXT, eval_result TEXT, approved_by TEXT);
            CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, question TEXT, facts TEXT, answer TEXT, mode TEXT, ms INT,
                no_source INT, blocked INT, feedback INT, judge_score INT, judge_reason TEXT);""")

    def rows(self, sql, *values):
        return [dict(r) for r in self.db.execute(sql, values).fetchall()]

    def run(self, sql, *values):
        cursor = self.db.execute(sql, values)
        self.db.commit()
        return cursor.lastrowid

    # Chat history
    def history(self, chat_id, customer_id):
        self.run("INSERT OR IGNORE INTO conversations(id, customer_id) VALUES(?,?)", chat_id, customer_id)
        found = self.rows("SELECT * FROM conversations WHERE id=? AND customer_id=?", chat_id, customer_id)
        if not found:
            raise PermissionError("This conversation belongs to another customer")
        turns = self.rows("SELECT * FROM messages WHERE conversation_id=? AND id>? ORDER BY id", chat_id, found[0]["summary_upto"])
        return found[0]["summary"], turns

    def add_turn(self, chat_id, question, answer):
        for role, text in (("customer", question), ("assistant", answer)):
            self.run("INSERT INTO messages(conversation_id, role, content_masked) VALUES(?,?,?)", chat_id, role, text)

    def save_summary(self, chat_id, summary, upto):
        self.run("UPDATE conversations SET summary=?, summary_upto=? WHERE id=?", summary, upto, chat_id)

    # A refund request starts as a draft. Only the customer's own "yes" turns it into a pending request.
    def draft_refund_request(self, chat_id, customer_id, order_id, reason):
        if not get_my_order(customer_id, order_id):
            return None
        self.drop_draft(chat_id, customer_id)
        self.run("DELETE FROM refund_requests WHERE customer_id=? AND order_id=? AND status='draft'", customer_id, order_id)
        self.run("INSERT OR IGNORE INTO refund_requests(conversation_id, customer_id, order_id, reason) VALUES(?,?,?,?)", chat_id, customer_id, order_id, reason)
        return self.rows("SELECT * FROM refund_requests WHERE customer_id=? AND order_id=?", customer_id, order_id)[0]

    def get_draft(self, chat_id, customer_id):
        return next(iter(self.rows("SELECT * FROM refund_requests WHERE conversation_id=? AND customer_id=? AND status='draft'", chat_id, customer_id)), None)

    def drop_draft(self, chat_id, customer_id):
        self.run("DELETE FROM refund_requests WHERE conversation_id=? AND customer_id=? AND status='draft'", chat_id, customer_id)

    # Tool: draft -> pending, and nothing else
    def submit_refund_request(self, draft):
        self.run("UPDATE refund_requests SET status='pending' WHERE id=? AND status='draft'", draft["id"])
        return self.rows("SELECT * FROM refund_requests WHERE id=?", draft["id"])[0]

    # Read-only tool: the logged-in customer's own requests
    def get_my_refund_requests(self, customer_id):
        return self.rows("SELECT * FROM refund_requests WHERE customer_id=? AND status<>'draft' ORDER BY id", customer_id)

    def all_requests(self):
        return self.rows("SELECT * FROM refund_requests WHERE status<>'draft' ORDER BY id DESC")

    # Refund Review Console: needs a Support Agent's login, so the assistant can't call it
    def decide_refund_request(self, token, request_id, decision):
        agent = identity.verify(token, "support_agent")
        self.run("UPDATE refund_requests SET status=?, decided_by=? WHERE id=? AND status='pending'", decision, agent["id"], request_id)
