# Section B – End-to-End Architecture

The three views use the same component names. The editable sources are the `.drawio` files in [diagrams/](../diagrams/).

## C1 Context
![C1 Context](../diagrams/c1-context.png)

Three people use the system. The **Customer** asks and browses, the **Support Agent** decides on refund requests, and the **Policy Owner** approves every policy version before customers can see it.

## C2 Service Deployment
![C2 Service Deployment](../diagrams/c2-deployment.png)

- Each country runs its own full set of services, so customer data never crosses a border (P3).
- The Safety Guardrail sits between the Chat API and everything else, so no message skips it.
- The Fallback Assistant runs on CPU, so a GPU outage doesn't take it down ([ADR-0003](../adr/0003-gpu-outage-fallback.md)).

## C3 Dual Path
![C3 Dual Path](../diagrams/c3-dual-path.png)

**Offline: preparing policies.** A new document starts the Ingestion Pipeline. It writes a *candidate* index that customers can't reach. The Eval Pipeline tests it and reports the results. Only when the Policy Owner approves does the live index switch, and the old one is kept for rollback.

**Online: answering a customer.** The customer is already logged in through SSO.

> Customer: "Can I return a phone?" … "And what about shoes?"

Searching for the second message alone would find little. The Assistant Service first combines it with the chat history into a full question, "Can I return shoes?", and then searches. If the customer wants a refund, the assistant submits a pending request and a Support Agent decides.

## Day-1 over-engineering check

| Technology | Day 1? | Reason | Add it when |
|---|---|---|---|
| Fine-tuning | No | Policies change often, and search always uses the latest approved version | Evals show a tone or dialect gap that prompts can't fix |
| Multiple agents | No | One assistant with three tools covers policy, order and refund questions; more agents add delay and failure points | Round 2 adds separate jobs, such as campaign drafting |
| Kafka | No | A nightly job and direct calls are enough for this traffic | Several systems need the same live events |
| Feature store | No | One simple recommendation model reads one source | Several models share the same features |
| Kubernetes | Yes | We run the same services in two countries and the platform team already has the skills | – |
