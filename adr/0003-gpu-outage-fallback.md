# ADR-0003: Fall back to a structured assistant when the GPUs are down

**Status:** Accepted (25 December 2026) · **Principles:** P2, P3 · **Top NFR:** availability

## Context
We host the model ourselves (ADR-0001), so a GPU outage is our problem to solve. The fallback must not depend on the thing that failed.

## Options
| Option | For | Against |
|---|---|---|
| Smaller model on the same GPUs | Same chat experience | Fails together with the main model |
| External LLM API | Good answers | Sends customer data outside our control, which breaks P3 |
| **Structured assistant (Rasa-style) on CPU** | Independent of the GPUs, predictable, stays in country | Only covers the flows we build |

## Decision
When the LLM gateway detects a failure, it routes the chat to a structured assistant running on CPU. It handles the most common flows: refund policy, return window, order status and submitting a refund request. Anything else goes to a human agent.

## Consequences
- Customers can still get help during an outage, with fewer features.
- We have a second set of flows to maintain and test.
- Policy answers in these flows must come from the same approved documents, so both assistants give the same answer.

**Revisit if:** we add a second GPU site, which could take over first.
