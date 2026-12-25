# Section A – Framing, Governance and ADRs

Goals G1–G4 are defined in the [README](../README.md#business-goals). All targets are course assumptions.

## 1. Ranked quality requirements (NFRs)

When two requirements conflict, the higher one wins.

| Rank | Requirement | Target | Example of the ranking at work |
|---|---|---|---|
| 1 | Privacy | No customer data leaves its country; no customer sees another's data | We reject an external API as fallback, even though it would improve availability |
| 2 | Correct answers | At least 90% on the golden set; every policy answer cites its source | The assistant says "I don't know" and offers a person instead of guessing |
| 3 | Availability | 99.5% monthly, including the fallback | We pay for a second, CPU-based assistant |
| 4 | Speed | P95 of 2 s to the first words, 6 s to the full answer | We accept a reranking step because it improves answers |
| 5 | Cost | Inside the limit set for every request | We accept idle GPU time in return for control |

## 2. Architecture principles

### P1 – Success metrics are agreed before we build
- **Goal:** G1 Grow revenue
- **Why:** Sales change from year to year with financial, economic and even political circumstances, so comparing with last year can't show what the AI did.
- **Implication:** A small random holdout group gets no AI features, and we compare the two groups over the same period. Nothing launches without a holdout group and a passing eval score.

### P2 – The assistant prepares; people decide
- **Goal:** G2 Resolve questions faster, G3 Keep customer trust
- **Why:** A wrong refund decision costs money and trust, and is hard to reverse.
- **Implication:** The assistant can collect details and submit a request. It has no tool that approves a refund or changes an order. A support agent decides.

### P3 – We never move personal customer data out of the customer's country
- **Goal:** G3 Keep customer trust and comply in both countries
- **Why:** If customer data leaks, we lose customer trust and face fines, and even prison, under both countries' data protection laws.
- **Implication:** Model, databases and logs run in each country. The assistant sees only the logged-in customer's own order. A guardrail removes personal data the model doesn't need, and logs are masked.

### P4 – Every request has a limit
- **Goal:** G4 Keep AI cost predictable
- **Why:** Without a limit, one long chat or an abusive user can use up the GPU capacity everyone shares.
- **Implication:** The LLM gateway enforces a token and spending limit on every request, and a rate limit per customer. This holds for any model we choose.

## 3. Architecture decisions

| ADR | Decision | What we give up |
|---|---|---|
| [0001](../adr/0001-llm-hosting.md) | Self-host an open-source LLM in each country | Idle GPU cost; outages are ours to fix |
| [0002](../adr/0002-vector-database.md) | Separate vector database; chat history in PostgreSQL | Two systems to keep in sync |
| [0003](../adr/0003-gpu-outage-fallback.md) | Structured assistant on CPU when the GPUs are down | Fewer features during an outage |
| [0004](../adr/0004-refund-approval.md) | The assistant submits refund requests; a person approves | Slower than automatic refunds |

## 4. ARB and PDPL checklist

Nothing goes live while an item is open. Every tick needs its evidence.

| Area | Check | Evidence |
|---|---|---|
| Security | ☐ Tools take the customer ID from the login session, never from the chat | Test: asking for another customer's order fails |
| Security | ☐ Prompt injection in chats and documents is blocked | Red-team results |
| Privacy (PDPL) | ☐ Model, databases, logs and backups stay in the customer's country | Deployment map per country |
| Privacy (PDPL) | ☐ Personal data is masked in logs and never stored in the vector database | Masking test, index scan |
| Privacy (PDPL) | ☐ Lawful basis, retention period and deletion process are defined | Sign-off by the data protection officer |
| Evals | ☐ Golden set passes in Arabic and English before every release | Eval report |
| Cost | ☐ The gateway enforces the limit on every request | Load test |
| Human oversight | ☐ Only a support agent can approve a refund | Permission test |
| Availability | ☐ The fallback works with the GPUs switched off | Failover drill |
