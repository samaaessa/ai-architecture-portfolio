# ADR-0004: The assistant submits refund requests; a person approves them

**Status:** Accepted (25 December 2026) · **Principles:** P2 · **Top NFR:** correct answers

## Context
Customers will ask for refunds in chat. A refund moves money, and a wrong or manipulated approval is hard to reverse.

## Options
| Option | For | Against |
|---|---|---|
| Assistant approves refunds | Fastest for the customer | A wrong answer or prompt injection costs money |
| Assistant only explains the policy | Safest | The customer has to start again somewhere else |
| **Assistant collects the details and submits a request** | Saves time, and a person keeps the decision | Needs a review queue and staff |

## Decision
The assistant reads only the logged-in customer's own order, gathers the details and submits a request with status `pending`. A support agent approves or rejects it.

## Consequences
- The assistant has no tool that can approve a refund or change an order. The limit is in its permissions, not in its prompt.
- The customer ID comes from the login session, never from the chat text, so a customer cannot ask for someone else's order.
- Round 2 can add more actions through the same approval step.

**Revisit if:** the approval history shows a type of small refund that is always approved.
