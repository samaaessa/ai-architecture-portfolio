# Section E – Agentic-Ready Extension Hooks

Day 1 has one assistant and three tools. These hooks let Round 2 add agents without redesigning the system.

## 1. Tool contracts and permissions (RBAC)

| Tool | Type | Input | Who can use it |
|---|---|---|---|
| `get_my_order` | Read-only | order ID | Assistant, for the logged-in customer only |
| `get_my_refund_requests` | Read-only | none | Assistant, for the logged-in customer only |
| `submit_refund_request` | Creates a `pending` request once the customer confirms, changes nothing else | order ID, reason | Assistant, for the logged-in customer only |
| `decide_refund_request` | Changes a request | request ID, decision | **Support Agent only.** The assistant doesn't have this tool. |

```json
{
  "name": "get_my_order",
  "access": "read_only",
  "allowed_roles": ["customer_assistant"],
  "input": {"order_id": "string"},
  "from_session": ["customer_id", "country"],
  "timeout_ms": 1000,
  "audit": true
}
```

`from_session` is the key field. The server fills it in, and the model can neither see nor change it.

## 2. LLM Gateway

The application asks for a *task*, such as `condense`, `answer` or `judge`, not for a model name. The gateway chooses the model, applies the limits and handles failures. Round 2 agents use the same gateway, each with its own limit, and we can change a model without changing the application.

## 3. State and human approval

Every action that changes something follows the same saved states:

`draft → pending → approved → executed`, or `pending → rejected / expired`

- A `draft` becomes `pending` only when the customer sees the exact order and says yes. Code checks this, not the model.
- The state is saved in PostgreSQL, so an action can wait hours for a person and survive a restart.
- Each request has a unique key, so a retry can't submit it twice.
- Every step records who did what, and when.

## 4. What Round 2 could plug in

| New agent | Uses | Human approval |
|---|---|---|
| Campaign drafting agent, from my Session 1 design | Policy search and product catalogue, read-only | A marketer approves every message |
| Order changes, such as a new address | A new tool with the same contract format | Support Agent |

An agent never gets more access than the person it works for.
