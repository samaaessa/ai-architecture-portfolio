"""Demo screens. Run: streamlit run app.py"""
import html
import threading
import uuid

import streamlit as st

import identity
from ingestion import docling_chunks
from platform_setup import Platform
from recommendations import PRODUCTS, recommend
from systems import ORDERS, get_profile

st.set_page_config(page_title="AI Shopping Assistant", layout="wide")


@st.cache_resource(show_spinner=False)  # a spinner here would reset the open tab on the first click
def load():
    platform = Platform()
    threading.Thread(target=docling_chunks, args=("warm-up.md", "# Title\n\nText"), daemon=True).start()  # so the first upload is quick
    return platform

STYLE = """<style>
.block-container {padding-top: 3.6rem; padding-bottom: 1rem; max-width: 1200px}
.top {display: flex; align-items: center; gap: 14px; margin-bottom: 4px}
.logo {width: 46px; height: 46px; border-radius: 14px; background: #0f766e; font-size: 24px; display: flex; align-items: center; justify-content: center}
.top b {font-size: 1.45rem; line-height: 1.2; display: block}
.top small {color: #5f6f73; font-size: .9rem}
.pill {margin-left: auto; padding: 5px 14px; border-radius: 99px; font-size: .85rem; font-weight: 600}
.ok {background: #dcf5ec; color: #0b5e4c} .warn {background: #fdefd0; color: #8a5200} .bad {background: #fde2e2; color: #9b1c1c}
[data-testid="stChatMessage"] {background: transparent; padding: 2px 0; gap: 10px}
[data-testid="stChatMessage"]:has(.me) {flex-direction: row-reverse}
.bubble {padding: 11px 16px; border-radius: 18px; font-size: 1rem; line-height: 1.55; width: fit-content; max-width: 88%; overflow-wrap: anywhere}
.bot {background: #f1f5f4; border-bottom-left-radius: 5px}
.me {background: #0f766e; color: #fff; border-bottom-right-radius: 5px; margin-left: auto}
.tags {margin: 6px 0 0 4px; display: flex; gap: 6px; flex-wrap: wrap}
.tag {padding: 2px 10px; border-radius: 99px; font-size: .78rem; font-weight: 600}
.card {display: flex; gap: 12px; align-items: center; border: 1px solid #e1e8e6; border-radius: 14px; padding: 10px 13px; margin-bottom: 8px}
.card span {font-size: 1.5rem} .card b {display: block; font-size: .95rem} .card small {color: #5f6f73}
.step {border-left: 3px solid #0f766e; padding: 1px 0 1px 10px; margin-bottom: 9px; font-size: .88rem; line-height: 1.4} .step small {color: #5f6f73}
</style>"""
ICONS = {"shoes": "👟", "clothing": "🧥", "electronics": "📱", "bags": "🎒", "sports": "🥤"}
TAGS = {"assistant": None, "fallback": ("warn", "Fallback Assistant, no AI model"), "guardrail": ("bad", "Stopped by the Safety Guardrail"), "rate limit": ("warn", "Rate limit")}


def show_message(who, text, tags=()):
    """All text is escaped, and Arabic is shown right to left."""
    safe = html.escape(text.replace("**", "")).replace("\n", "<br>")
    badges = "".join(f'<span class="tag {kind}">{html.escape(label)}</span>' for kind, label in tags)
    with st.chat_message(who, avatar="🙂" if who == "user" else "🛍️"):
        st.html(f'<div class="bubble {"me" if who == "user" else "bot"}" dir="auto">{safe}</div>' + (f'<div class="tags">{badges}</div>' if badges else ""))


def card(icon, title, detail):
    st.html(f'<div class="card"><span>{icon}</span><div><b>{html.escape(title)}</b><small>{html.escape(detail)}</small></div></div>')


def save_feedback(event_id, key):
    if st.session_state[key] is not None:
        p.monitoring.feedback(event_id, st.session_state[key] == 1)


st.html(STYLE)
top = st.empty()
p = load()
with st.sidebar:
    st.header("Demo controls")
    user = st.selectbox("Log in as (SSO)", ["mona", "faisal"], format_func=lambda u: f"{u.title()} ({identity.USERS[u]['country']})")
    p.gateway.forced_down = st.toggle("Switch off the model (GPU outage)")
    if st.button("New chat", use_container_width=True):
        st.session_state.pop(f"chat_{user}", None)
status = '<span class="pill warn">● Fallback mode</span>' if p.gateway.forced_down else '<span class="pill ok">● Online</span>'
top.html(f'<div class="top"><div class="logo">🛍️</div><div><b>AI Shopping Assistant</b><small>Returns, refunds and orders, in Arabic and English</small></div>{status}</div>')

customer_id = identity.USERS[user]["id"]
mine = {n: o for n, o in ORDERS.items() if o["customer_id"] == customer_id}
chat = st.session_state.setdefault(f"chat_{user}", {"id": str(uuid.uuid4()), "log": []})
shop, refunds, policies, monitoring = st.tabs(["Shop App", "Refund Review Console", "Policy Owner", "Monitoring"])

with shop:
    talk, side = st.columns([2.3, 1], gap="large")
    with talk:
        window = st.container(height=470, border=True)
        with window:
            show_message("assistant", f"Hi {get_profile(customer_id)['name']}! 👋 How can I help with your order, a return or a refund?")
            for i, (question, answer) in enumerate(chat["log"]):
                show_message("user", question)
                tag = TAGS[answer["mode"]]
                show_message("assistant", answer["text"], ([tag] if tag else []) + ([("ok", f"Source: {answer['source']}")] if answer["source"] else []))
                if answer["event_id"]:
                    _, left, right = st.columns([0.09, 0.2, 0.71], vertical_alignment="center")
                    key = f"feedback_{answer['event_id']}"
                    with left:
                        st.feedback("thumbs", key=key, on_change=save_feedback, args=(answer["event_id"], key))
                    with right, st.popover("Behind the scenes"):
                        st.html("".join(f'<div class="step"><b>{html.escape(x["step"])}</b> <small>{x["ms"] / 1000:.1f} s</small><div dir="auto">{html.escape(x["detail"])}</div></div>' for x in answer["steps"]))
        clicked, last = None, list(mine)[-1]
        if chat["log"] and chat["log"][-1][1]["tool"] == "draft_refund_request":  # one-click answer to the confirmation
            arabic = any("\u0600" <= c <= "\u06ff" for c in chat["log"][-1][0])
            for column, text in zip(st.columns(2), ["نعم", "لا"] if arabic else ["Yes", "No"]):
                if column.button(text, key=f"confirm_{user}_{text}", use_container_width=True):
                    clicked = text
        if not chat["log"]:
            for column, text in zip(st.columns(2) * 2, ["Can I return a phone?", f"Where is my order {last}?", "Who pays for the return pickup?", "ممكن أرجع الجزمة؟"]):
                if column.button(text, key=f"quick_{user}_{text}", use_container_width=True):
                    clicked = text
        message = st.chat_input("Write your message in Arabic or English", key=f"input_{user}") or clicked
        if message and message.strip():
            with window:
                show_message("user", message)
                with st.spinner("Typing..."):
                    chat["log"].append((message, p.chat_api.send(identity.login(user), chat["id"], message)))
            st.rerun()
    with side:
        st.markdown("**My orders**")
        for number, order in mine.items():
            card(ICONS[PRODUCTS[order["item"]]], f"{order['item']} · {number}", f"{order['status']} · {order['price']}")
        st.markdown("**Recommended for you**")
        viewed = st.multiselect("Products I just viewed", list(PRODUCTS), key=f"viewed_{user}")
        for product in recommend([o["item"] for o in mine.values()], viewed):
            card(ICONS[PRODUCTS[product]], product, PRODUCTS[product].title())

with refunds:
    st.caption("Logged in as Sara, Support Agent")
    requests = p.store.all_requests()
    if not requests:
        st.info("No refund requests yet.")
    for r in requests:
        profile = get_profile(r["customer_id"])
        st.write(f"**Request #{r['id']}** | {profile['name']}, customer since {profile['customer_since']} (CRM) | order {r['order_id']} | {r['reason']} | status: **{r['status']}**")
        if r["status"] == "pending":
            yes, no, _ = st.columns([1, 1, 8])
            for column, label, decision in ((yes, "Approve", "approved"), (no, "Reject", "rejected")):
                if column.button(label, key=f"{decision}{r['id']}"):
                    p.store.decide_refund_request(identity.login("sara"), r["id"], decision)
                    st.rerun()

with policies:
    st.caption("Logged in as Omar, Policy Owner")
    st.dataframe(p.store.rows("SELECT * FROM documents ORDER BY version DESC"), hide_index=True)
    name = st.selectbox("Policy", list(p.ingestion.files), index=list(p.ingestion.files).index("eg_en.md"))
    with st.form("policy"):
        text = st.text_area("Edit the policy", p.ingestion.files[name], height=220, key=f"edit_{name}_{p.database.live}")
        create = st.form_submit_button("Create and test a new version")
    if create:
        with st.spinner("Docling, embeddings, then evals..."):
            st.session_state["report"] = p.ingestion.create_candidate({name: text})
        st.rerun()
    if "report" in st.session_state:
        version, report = st.session_state["report"]
        line = f"Version {version}: right section found for {report['found']:.0%} of the golden questions."
        (st.success if report["passed"] else st.error)(line + ("" if report["passed"] else f" Release blocked. Missed: {report['missed']}. Harmful text in: {report['harmful']}"))
    ready = [d["version"] for d in p.store.rows("SELECT * FROM documents WHERE status<>'live' AND eval_result='passed' ORDER BY version DESC")]
    if ready:
        choice = st.selectbox("Version to publish (choose an older one to roll back)", ready)
        if st.button("Approve and publish"):
            p.ingestion.publish(identity.login("omar"), choice)
            st.session_state.pop("report", None)
            st.rerun()

with monitoring:
    s = p.monitoring.summary()
    for column, (label, value) in zip(st.columns(5), (("Messages", s["messages"]), ("P95 answer time", f"{s['p95_seconds']} s"), ("Fallback", f"{s['fallback']}%"),
                                                     ("No source found (drift)", f"{s['no_source']}%"), ("Tokens used", f"{s['tokens']:,}"))):
        column.metric(label, value)
    if st.button("Run the LLM judge on a 10% sample (at least one)"):
        with st.spinner("Judging..."):
            try:
                st.write(f"Judged {p.monitoring.judge_sample()} answer(s).")
            except Exception as error:
                st.error(f"The judge is unavailable: {error}")
    st.dataframe(p.store.rows("SELECT id, question, mode, ms, feedback, judge_score, judge_reason FROM events ORDER BY id DESC"), hide_index=True)
    st.subheader("Cases for a person to review")
    st.dataframe(p.monitoring.for_review(), hide_index=True)
